"""Model backends for the agent loop: Mistral, OpenAI, DeepSeek, Cerebras, xAI Grok, OpenRouter or Groq
(OpenAI-compatible Chat Completions; picked by whichever *_API_KEY is set),
Google Gemini/Gemma (when GEMINI_API_KEY is set) and Anthropic Claude. AGENT_PROVIDER overrides the choice.

Both expose the same small interface used by runner.run_case:
    chat = backend.new_chat(system, tool_specs)
    chat.add_user(text)
    calls = chat.step(usage)          # -> list[ToolCall]; [] means the model answered in text
    chat.add_results([(call, content_str, is_error), ...])

Gemini free tier has low per-minute and per-day request limits, so GeminiBackend shares one
throttle across worker threads, retries 429/5xx with the server's retry delay, and moves to the
next model in GEMINI_MODELS when a model's daily quota is used up.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict[str, Any]


def provider() -> str:
    p = os.environ.get("AGENT_PROVIDER")
    if p:
        return p
    for name in ("mistral", "openai", "deepseek", "cerebras", "xai", "openrouter", "groq"):  # first key found wins
        if os.environ.get(f"{name.upper()}_API_KEY"):
            return name
    return "gemini" if (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")) else "anthropic"


# --------------------------------------------------------------------------- Gemini
class _Throttle:
    """Spaces requests so all threads together stay under `rpm` requests per minute."""
    def __init__(self, rpm: float) -> None:
        self.gap = 60.0 / rpm if rpm > 0 else 0.0
        self.next = 0.0
        self.lock = threading.Lock()

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        if t > now:
            time.sleep(t - now)


class _TokenWindow:
    """Per-model input-token budget over a rolling minute (free-tier TPM limits, e.g. Gemma 16k/min).

    reserve() blocks until the estimated prompt fits, then books it; settle() replaces the estimate
    with the real prompt size once the response arrives."""
    def __init__(self, tpm: int) -> None:
        self.tpm = tpm
        self.events: list[list[float]] = []   # [time, tokens]
        self.cv = threading.Condition()

    def _used(self, now: float) -> float:
        self.events = [e for e in self.events if now - e[0] < 60]
        return sum(e[1] for e in self.events)

    def wait_time(self, est: int) -> float:
        with self.cv:
            now = time.monotonic()
            used = self._used(now)
            if used + est <= self.tpm or not self.events:
                return 0.0
            # time until enough old events expire
            need, t = used + est - self.tpm, 0.0
            for ts, tok in sorted(self.events):
                need -= tok
                t = ts + 60 - now
                if need <= 0:
                    break
            return max(t, 0.5)

    def reserve(self, est: int) -> list[float]:
        while True:
            w = self.wait_time(est)
            if w <= 0:
                with self.cv:
                    if self._used(time.monotonic()) + est <= self.tpm or not self.events:
                        ev = [time.monotonic(), float(est)]
                        self.events.append(ev)
                        return ev
                continue
            time.sleep(min(w, 5))

    def settle(self, ev: list[float], real: int) -> None:
        with self.cv:
            ev[1] = float(real)


_SHARED_WINDOWS: dict[str, _TokenWindow] = {}
_SHARED_LOCK = threading.Lock()


def _shared_window(model: str, tpm: int) -> _TokenWindow:
    """One token budget per model for the whole process (planner and vision share Google's quota)."""
    with _SHARED_LOCK:
        if model not in _SHARED_WINDOWS:
            _SHARED_WINDOWS[model] = _TokenWindow(tpm)
        return _SHARED_WINDOWS[model]


# Tried in order; a model that is unknown (404) or out of daily quota is skipped.
DEFAULT_GEMINI_MODELS = ("gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,"
                         "gemini-3-flash-preview,gemini-3.5-flash-lite,gemini-3.1-flash-lite")


class QuotaExhausted(RuntimeError):
    pass


def _next_daily_reset(now: float | None = None) -> float:
    """Gemini free-tier daily quotas reset at midnight Pacific time; one minute of slack."""
    import datetime as dt
    try:
        from zoneinfo import ZoneInfo
        tz: Any = ZoneInfo("America/Los_Angeles")
    except Exception:
        tz = dt.timezone(dt.timedelta(hours=-8))
    d = dt.datetime.fromtimestamp(now or time.time(), tz)
    return (d + dt.timedelta(days=1)).replace(hour=0, minute=1, second=0, microsecond=0).timestamp()


def _limit_for(model: str, var: str) -> int:
    """Per-minute limit for a model: GEMINI_<var> for Gemma models, GEMINI_FLASH_<var> (falling back to
    GEMINI_<var>) for Gemini models, whose free tier is sized differently. 0 means no pacing."""
    if model.startswith("gemma"):
        return int(os.environ.get(f"GEMINI_{var}", "0") or 0)
    return int(os.environ.get(f"GEMINI_FLASH_{var}") or os.environ.get(f"GEMINI_{var}", "0") or 0)


class GeminiBackend:
    def __init__(self, models: list[str] | None = None) -> None:
        from google import genai
        from google.genai import types
        self.types = types
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
        # First model is preferred; later ones take over when a daily quota runs out.
        self.models = models or [m.strip() for m in os.environ.get("GEMINI_MODELS", DEFAULT_GEMINI_MODELS).split(",") if m.strip()]
        self.dead: set[str] = set()
        self.revive_at: dict[str, float] = {}  # models out of daily quota come back after the midnight-PT reset
        self.throttle = _Throttle(float(os.environ.get("GEMINI_RPM", "8")))
        self.lock = threading.Lock()
        # Input tokens per minute per model (GEMINI_TPM for Gemma, GEMINI_FLASH_TPM for Gemini models; 0 disables).
        # Gemma free tier allows 16,000. Requests per minute per model likewise (GEMINI_MODEL_RPM, GEMINI_FLASH_MODEL_RPM).
        self.windows = {m: _shared_window(m, _limit_for(m, "TPM")) for m in self.models if _limit_for(m, "TPM")}
        self.req_windows = {m: _shared_window("rpm:" + m, _limit_for(m, "MODEL_RPM"))
                            for m in self.models if _limit_for(m, "MODEL_RPM")}
        # Per-model cool-down after 503 (overloaded) or 429 (per-minute cap): other models are tried meanwhile.
        self.blocked_until: dict[str, float] = {}
        self.backoff: dict[str, float] = {}

    @property
    def name(self) -> str:
        return "gemini"

    def pick_model(self, est: int, skip: set[str] = frozenset()) -> tuple[str, float]:
        """The live model that can take this prompt soonest, and how long to wait for it
        (cool-down after errors plus the per-minute token budget)."""
        with self.lock:
            self._revive()
            live = [m for m in self.models if m not in self.dead and m not in skip] or \
                   [m for m in self.models if m not in self.dead]
        if not live:
            raise QuotaExhausted(f"all of {','.join(self.models)} are out of daily quota; rerun later with --resume")
        now = time.monotonic()
        def wait(m: str) -> float:
            w = max(self.blocked_until.get(m, 0.0) - now, 0.0)
            if m in self.req_windows:
                w = max(w, self.req_windows[m].wait_time(1))
            return w + (self.windows[m].wait_time(est) if m in self.windows else 0.0)
        best = min(live, key=lambda m: (wait(m), live.index(m)))
        return best, wait(best)

    def cool_down(self, model: str, seconds: float | None = None) -> None:
        with self.lock:
            b = self.backoff.get(model, 10.0)
            sec = seconds if seconds is not None else b
            self.backoff[model] = min(b * 1.5, float(os.environ.get("GEMINI_503_BACKOFF_MAX", "90")))
            self.blocked_until[model] = max(self.blocked_until.get(model, 0.0), time.monotonic() + sec)

    def _revive(self) -> None:
        """Call with self.lock held: bring back models whose daily quota has reset."""
        now = time.time()
        for m, t in list(self.revive_at.items()):
            if now >= t:
                self.dead.discard(m)
                del self.revive_at[m]

    def quota_wait(self) -> float:
        """Seconds until some model can be called again: 0 if one is live, inf if none will come back."""
        with self.lock:
            self._revive()
            if any(m not in self.dead for m in self.models):
                return 0.0
            return max(min(self.revive_at.values()) - time.time(), 1.0) if self.revive_at else float("inf")

    def current_model(self) -> str:
        with self.lock:
            self._revive()
            for m in self.models:
                if m not in self.dead:
                    return m
        raise QuotaExhausted(f"all of {','.join(self.models)} are out of daily quota; rerun later with --resume")

    def generate(self, contents: Any, config: Any, usage: Any, est_tokens: int = 0) -> Any:
        from google.genai import errors
        delay = 5.0
        skip: set[str] = set()
        tries, deadline = 0, time.monotonic() + float(os.environ.get("GEMINI_CALL_DEADLINE_S", "2400"))
        while tries < int(os.environ.get("GEMINI_MAX_ATTEMPTS", "80")) and time.monotonic() < deadline:
            model, w = self.pick_model(est_tokens, skip)
            if w > 0:  # waiting for a cool-down or token budget is not a failed attempt
                time.sleep(min(w, 10))
                continue
            tries += 1
            ev = self.windows[model].reserve(est_tokens) if model in self.windows else None
            if model in self.req_windows:
                self.req_windows[model].reserve(1)
            t_call = time.monotonic()
            self.throttle.wait()
            try:
                cfg = config
                if model.startswith("gemma") and getattr(config, "thinking_config", None) is not None:
                    # Gemma models think by default but reject a thinking budget. GEMMA_THINKING=minimal turns
                    # thinking off (calls take seconds instead of minutes); unset keeps the model's default.
                    level = os.environ.get("GEMMA_THINKING")
                    cfg = config.model_copy(update={"thinking_config": self.types.ThinkingConfig(thinking_level=level)
                                                    if level else None})
                body = contents(model) if callable(contents) else contents  # e.g. vision: video vs frames
                resp = self.client.models.generate_content(model=model, contents=body, config=cfg)
                u = resp.usage_metadata
                if os.environ.get("GEMINI_LOG_ERRORS"):
                    import sys
                    print(f"[gemini] {time.strftime('%H:%M:%S')} {model} ok in={getattr(u, 'prompt_token_count', 0)} est={est_tokens} "
                          f"out={(getattr(u, 'candidates_token_count', 0) or 0) + (getattr(u, 'thoughts_token_count', 0) or 0)} "
                          f"secs={time.monotonic() - t_call:.0f}",
                          file=sys.stderr, flush=True)
                if ev is not None:
                    self.windows[model].settle(ev, getattr(u, "prompt_token_count", 0) or est_tokens)
                with self.lock:
                    self.backoff[model] = 10.0
                usage.add(model, type("U", (), {
                    "input_tokens": (getattr(u, "prompt_token_count", 0) or 0) - (getattr(u, "cached_content_token_count", 0) or 0),
                    "output_tokens": (getattr(u, "candidates_token_count", 0) or 0) + (getattr(u, "thoughts_token_count", 0) or 0),
                    "cache_read_input_tokens": getattr(u, "cached_content_token_count", 0) or 0,
                    "cache_creation_input_tokens": 0})())
                return resp, model
            except errors.APIError as e:
                code = getattr(e, "code", None)
                keep = (429, 503) if os.environ.get("GEMINI_503_KEEPS_TOKENS", "1") == "1" else (429,)
                if ev is not None and code not in keep:
                    # Over-cap (429) requests count against the per-minute budget. Whether overloaded (503)
                    # ones do is unclear; GEMINI_503_KEEPS_TOKENS=0 gives their tokens back.
                    self.windows[model].settle(ev, 0)
                msg = str(e)
                if os.environ.get("GEMINI_LOG_ERRORS"):
                    import sys
                    print(f"[gemini] {time.strftime('%H:%M:%S')} {model} {code} {re.findall(r"quotaId': '([^']+)'.*?quotaValue': '([^']+)'", msg) or msg[:160]}", file=sys.stderr, flush=True)
                if code == 400 and re.search(r"modality is not enabled", msg, re.I):
                    skip.add(model)  # this model cannot take this request; another one may
                    continue
                if code == 404 or (code == 400 and re.search(r"not found|not supported|not available", msg, re.I)):
                    with self.lock:
                        self.dead.add(model)
                    continue
                if code == 429 and re.search(r"PerDay|per day|daily", msg, re.I):
                    # Out of daily quota. The free tier sometimes lets a few more requests through later in
                    # the day, so probe again every GEMINI_DAILY_RETRY_MIN minutes until the midnight-PT reset.
                    retry = float(os.environ.get("GEMINI_DAILY_RETRY_MIN", "20")) * 60
                    with self.lock:
                        self.dead.add(model)
                        self.revive_at[model] = min(_next_daily_reset(), time.time() + retry) if retry > 0 \
                            else _next_daily_reset()
                    continue
                if code == 503:
                    self.cool_down(model)  # overloaded: rest this model, try the other meanwhile
                    continue
                if code == 429:
                    m = re.search(r"retry(?:Delay| in)[\"': ]*([\d.]+)s", msg)
                    self.cool_down(model, float(m.group(1)) + 1 if m else 30.0)
                    continue
                if code in (500, 502, 504):
                    time.sleep(delay)
                    delay = min(delay * 2, 90)
                    continue
                raise
            except Exception as e:  # dropped connections, timeouts: transient, retry
                if ev is not None:
                    self.windows[model].settle(ev, 0)
                if type(e).__name__ not in ("RemoteProtocolError", "ReadTimeout", "ConnectError", "ConnectTimeout",
                                            "ReadError", "WriteError", "PoolTimeout", "ServerDisconnectedError"):
                    raise
                if os.environ.get("GEMINI_LOG_ERRORS"):
                    import sys
                    print(f"[gemini] {time.strftime('%H:%M:%S')} {model} {type(e).__name__}", file=sys.stderr, flush=True)
                time.sleep(min(delay, 20))
                delay = min(delay * 1.5, 60)
        raise RuntimeError("Gemini request failed after retries")

    def new_chat(self, system: str, tool_specs: list[dict[str, Any]]) -> "GeminiChat":
        return GeminiChat(self, system, tool_specs)


class GeminiChat:
    def __init__(self, be: GeminiBackend, system: str, tool_specs: list[dict[str, Any]]) -> None:
        t = be.types
        self.be, self.t = be, t
        decls = [t.FunctionDeclaration(name=s["name"], description=s["description"],
                                       parameters_json_schema=s["input_schema"]) for s in tool_specs]
        self.config = t.GenerateContentConfig(
            system_instruction=system,
            tools=[t.Tool(function_declarations=decls)],
            automatic_function_calling=t.AutomaticFunctionCallingConfig(disable=True),
            tool_config=t.ToolConfig(function_calling_config=t.FunctionCallingConfig(mode="AUTO")),
            thinking_config=t.ThinkingConfig(thinking_budget=int(os.environ.get("GEMINI_THINKING_BUDGET", "8192"))),
            max_output_tokens=32768,
        )
        self.contents: list[Any] = []
        self.model_used = ""
        # For the token budget: prompt tokens ~= chars * ratio, recalibrated after each response.
        self._last_real = 0
        self._new_chars = len(system) + len(json.dumps(tool_specs))
        self._n = 0

    def add_user(self, text: str) -> None:
        self._new_chars += len(text)
        self.contents.append(self.t.Content(role="user", parts=[self.t.Part.from_text(text=text)]))

    def step(self, usage: Any) -> list[ToolCall]:
        # Estimate = last real prompt size + new text since then (about 0.35 tokens per char).
        est = self._last_real + int(self._new_chars * 0.35) + 300
        resp, self.model_used = self.be.generate(self.contents, self.config, usage, est)
        self._last_real = (getattr(resp.usage_metadata, "prompt_token_count", 0) or est) + \
            (getattr(resp.usage_metadata, "candidates_token_count", 0) or 0)
        self._new_chars = 0
        cand = (resp.candidates or [None])[0]
        if cand is None or cand.content is None:
            self.add_user("Your last reply was empty. Continue: call the tools you need, then submit_plan.")
            return []
        # Keep the model turn as returned so thought signatures carry over. Gemma has no signatures,
        # so its thought text is dropped from the history to save input tokens on the next call.
        content = cand.content
        if self.model_used.startswith("gemma") and content.parts:
            kept = [p for p in content.parts if not getattr(p, "thought", False)]
            content = self.t.Content(role=content.role, parts=kept or content.parts)
        self.contents.append(content)
        calls = []
        for p in cand.content.parts or []:
            if p.function_call:
                self._n += 1
                calls.append(ToolCall(p.function_call.id or f"call_{self._n}", p.function_call.name,
                                      dict(p.function_call.args or {})))
        return calls

    def add_results(self, results: list[tuple[ToolCall, str, bool]]) -> None:
        parts = []
        for call, content, is_error in results:
            try:
                payload = json.loads(content)
                if not isinstance(payload, dict):
                    payload = {"result": payload}
            except (ValueError, TypeError):
                payload = {"result": content}
            if is_error:
                payload = {"error": payload}
            self._new_chars += len(content)
            parts.append(self.t.Part.from_function_response(name=call.name, response=payload,
                                                             id=call.id if not call.id.startswith("call_") else None))
        self.contents.append(self.t.Content(role="user", parts=parts))


# --------------------------------------------------------------------------- Anthropic
class AnthropicBackend:
    def __init__(self) -> None:
        import anthropic
        self.client = anthropic.Anthropic(max_retries=6)
        self.model = os.environ.get("AGENT_MODEL", "claude-opus-5-5")
        self.effort = os.environ.get("AGENT_EFFORT", "high")

    @property
    def name(self) -> str:
        return "anthropic"

    def new_chat(self, system: str, tool_specs: list[dict[str, Any]]) -> "AnthropicChat":
        return AnthropicChat(self, system, tool_specs)


class AnthropicChat:
    def __init__(self, be: AnthropicBackend, system: str, tool_specs: list[dict[str, Any]]) -> None:
        self.be = be
        self.system = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        self.tools = [*tool_specs[:-1], {**tool_specs[-1], "cache_control": {"type": "ephemeral"}}]
        self.messages: list[dict[str, Any]] = []
        self.model_used = be.model

    def add_user(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})

    def step(self, usage: Any) -> list[ToolCall]:
        with self.be.client.beta.messages.stream(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", model=self.be.model,
                max_tokens=32000, system=self.system, tools=self.tools, messages=self.messages,
                thinking={"type": "adaptive"}, output_config={"effort": self.be.effort}) as s:
            resp = s.get_final_message()
        usage.add(self.be.model, resp.usage)
        self.messages.append({"role": "assistant", "content": resp.content})
        return [ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if getattr(b, "type", None) == "tool_use"]

    def add_results(self, results: list[tuple[ToolCall, str, bool]]) -> None:
        self.messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": c.id, "content": content, **({"is_error": True} if err else {})}
            for c, content, err in results]})


# --------------------------------------------------------------------------- OpenAI-compatible APIs
# provider -> (base URL, API key variable, default model)
OPENAI_COMPAT_PROVIDERS = {
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY", "mistral-medium-latest"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "gpt-5-mini"),
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY", "grok-4-fast"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "qwen-3.8-27b"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY", "deepseek-flash"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "deepseek/deepseek-flash"),
}
class OpenAICompatBackend:
    """Chat Completions API with tool calls; defaults to DeepSeek (DEEPSEEK_API_KEY).

    DeepSeek has no per-minute token cap (only a concurrency limit), so this is the fast path when a
    key with balance is available. Models are text-only here; creative inspection stays on Gemini."""
    def __init__(self, provider_name: str | None = None) -> None:
        import requests
        self.http = requests.Session()
        p = provider_name or provider()
        base, key_var, model = OPENAI_COMPAT_PROVIDERS.get(p, OPENAI_COMPAT_PROVIDERS["deepseek"])
        self.provider = p if p in OPENAI_COMPAT_PROVIDERS else "openai_compat"
        self.base = os.environ.get("OPENAI_COMPAT_BASE_URL", base).rstrip("/")
        self.key = os.environ.get(key_var) or os.environ.get("OPENAI_COMPAT_API_KEY", "")
        self.model = os.environ.get("AGENT_MODEL", model)
        self.extra = json.loads(os.environ.get("OPENAI_COMPAT_EXTRA", "{}"))  # e.g. {"thinking": {"type": "enabled"}}
        # Requests per minute across all threads (Mistral's free plan allows 1 request per second).
        default_rpm = {"mistral": "55"}.get(self.provider, "0")
        self.throttle = _Throttle(float(os.environ.get(f"{self.provider.upper()}_RPM", default_rpm)))

    @property
    def name(self) -> str:
        return self.provider

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        delay = 5.0
        # 402 (no plan/credits yet) is waited out for a while, so a lane can start before billing is switched on.
        wait_402 = time.monotonic() + 60 * float(os.environ.get("PROVIDER_402_WAIT_MIN", "45"))
        attempt = 0
        while attempt < 12:
            attempt += 1
            self.throttle.wait()
            try:
                r = self.http.post(f"{self.base}/chat/completions", json=body, timeout=600,
                                   headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            except Exception as e:  # dropped connection or timeout: retry
                if os.environ.get("GEMINI_LOG_ERRORS"):
                    import sys
                    print(f"[llm] {time.strftime('%H:%M:%S')} {self.model} {type(e).__name__}", file=sys.stderr, flush=True)
                time.sleep(delay); delay = min(delay * 2, 90)
                continue
            if r.status_code == 200:
                return r.json()
            if os.environ.get("GEMINI_LOG_ERRORS"):
                import sys
                print(f"[llm] {time.strftime('%H:%M:%S')} {self.model} {r.status_code} {r.text[:200]}", file=sys.stderr, flush=True)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(delay); delay = min(delay * 2, 90)
                continue
            if r.status_code == 402 and time.monotonic() < wait_402:
                attempt -= 1  # not a failed attempt: the account is not active yet
                time.sleep(60)
                continue
            raise RuntimeError(f"{self.name} API error {r.status_code}: {r.text[:500]}")
        raise RuntimeError(f"{self.name} request failed after retries")

    def new_chat(self, system: str, tool_specs: list[dict[str, Any]]) -> "OpenAICompatChat":
        return OpenAICompatChat(self, system, tool_specs)


class OpenAICompatChat:
    def __init__(self, be: OpenAICompatBackend, system: str, tool_specs: list[dict[str, Any]]) -> None:
        self.be = be
        self.tools = [{"type": "function", "function": {"name": s["name"], "description": s["description"],
                                                        "parameters": s["input_schema"]}} for s in tool_specs]
        self.messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
        self.model_used = be.model

    def add_user(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})

    def step(self, usage: Any) -> list[ToolCall]:
        # OpenAI's current models take max_completion_tokens; the other APIs take max_tokens.
        limit_key = "max_completion_tokens" if self.be.provider == "openai" else "max_tokens"
        data = self.be.post({"model": self.be.model, "messages": self.messages, "tools": self.tools,
                             limit_key: int(os.environ.get("AGENT_MAX_OUTPUT", "16000")), **self.be.extra})
        self.model_used = data.get("model", self.be.model)
        u = data.get("usage") or {}
        hit = u.get("prompt_cache_hit_tokens") or (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        usage.add(self.be.model, type("U", (), {
            "input_tokens": (u.get("prompt_tokens", 0) or 0) - hit, "output_tokens": u.get("completion_tokens", 0) or 0,
            "cache_read_input_tokens": hit, "cache_creation_input_tokens": 0})())
        msg = (data.get("choices") or [{}])[0].get("message") or {}
        keep = {"role": "assistant", "content": msg.get("content") or ""}
        if msg.get("reasoning_content"):  # thinking mode with tools needs it passed back within the turn
            keep["reasoning_content"] = msg["reasoning_content"]
        if msg.get("tool_calls"):
            keep["tool_calls"] = msg["tool_calls"]
        self.messages.append(keep)
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except ValueError:
                args = {"_unparsed_arguments": fn.get("arguments")}
            calls.append(ToolCall(tc.get("id") or f"call_{len(calls)}", fn.get("name", ""), args if isinstance(args, dict) else {}))
        return calls

    def add_results(self, results: list[tuple[ToolCall, str, bool]]) -> None:
        for c, content, err in results:
            msg = {"role": "tool", "tool_call_id": c.id, "content": ("ERROR: " if err else "") + content}
            if self.be.provider == "mistral":
                msg["name"] = c.name  # Mistral's tool messages carry the function name
            self.messages.append(msg)


_backend = None
_backend_lock = threading.Lock()


_vision_backend = None
DEFAULT_VISION_MODELS = "gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3-flash-preview,gemini-3.5-flash-lite,gemini-3.1-flash-lite"


def get_vision_backend():
    """Gemini models that read video with audio come first (small free daily quota each); when they are
    used up, the planner's models (e.g. Gemma) take over and get sampled frames instead of the video."""
    global _vision_backend
    with _backend_lock:
        if _vision_backend is None:
            main = [m.strip() for m in os.environ.get("GEMINI_MODELS", DEFAULT_GEMINI_MODELS).split(",") if m.strip()]
            vis = [m.strip() for m in os.environ.get("GEMINI_VISION_MODELS", DEFAULT_VISION_MODELS).split(",") if m.strip()]
            _vision_backend = GeminiBackend(models=list(dict.fromkeys(vis + main)))
        return _vision_backend


def make_backend(provider_name: str):
    """A new backend for one provider (used by main.py --lanes to run several providers side by side).
    "geminiflash" is a Gemini lane limited to GEMINI_FLASH_MODELS (free tier: about 20 requests a day each)."""
    if provider_name == "gemini":
        return GeminiBackend()
    if provider_name == "geminiflash":
        flash = os.environ.get("GEMINI_FLASH_MODELS", DEFAULT_VISION_MODELS)
        return GeminiBackend(models=[m.strip() for m in flash.split(",") if m.strip()])
    if provider_name in (*OPENAI_COMPAT_PROVIDERS, "openai_compat"):
        return OpenAICompatBackend(provider_name)
    if provider_name == "anthropic":
        return AnthropicBackend()
    raise ValueError(f"unknown provider {provider_name!r}")


def get_backend():
    global _backend
    with _backend_lock:
        if _backend is None:
            p = provider()
            _backend = GeminiBackend() if p == "gemini" else OpenAICompatBackend() if p in (*OPENAI_COMPAT_PROVIDERS, "openai_compat") \
                else AnthropicBackend()
        return _backend
