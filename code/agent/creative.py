"""Creative inspection: copy, image and video, with a vision model.

Videos are sampled into timestamped frames with ffmpeg (timestamps measured from
the start of the original file, matching video_segment_metrics). Frames plus the
ad copy go to a Claude vision call that answers the agent's question and must cite
timestamps or visual details. Results are cached on disk by (file, question,
window) so a full 500-case run does not pay twice for the same creative.

Without API credentials the tool still returns media metadata and the frame list,
flagged ``vlm_used: false``, so the pipeline can be tested offline.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

VISION_MODEL = os.environ.get("CREATIVE_VISION_MODEL", "claude-opus-5-5")
CACHE_DIR = Path(os.environ.get("CREATIVE_CACHE_DIR", Path(__file__).resolve().parents[1] / ".cache" / "creative"))
MAX_FRAMES = int(os.environ.get("CREATIVE_MAX_FRAMES", "12"))

VLM_SYSTEM = (
    "You review ad creatives for a marketing agency. Describe only what is visible or audible "
    "in the frames and copy you are given. Cite each claim with a timestamp (mm:ss, measured "
    "from the start of the original video) or a precise image detail or exact copy line. "
    "If the frames cannot answer the question, say so rather than guessing."
)


def _fmt_ts(sec: float) -> str:
    return f"{int(sec // 60):02d}:{sec % 60:05.2f}"


def probe(path: Path) -> dict[str, Any]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", str(path)], capture_output=True, text=True, check=True)
    info = json.loads(out.stdout)
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {
        "duration_s": float(info.get("format", {}).get("duration", 0) or 0),
        "width": v.get("width"), "height": v.get("height"),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
    }


def sample_frames(path: Path, start_s: float, end_s: float, n: int) -> list[tuple[float, bytes]]:
    """Grab n evenly spaced JPEG frames between start_s and end_s."""
    n = max(1, n)
    step = (end_s - start_s) / n
    frames = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            t = start_s + step * (i + 0.5)
            dst = Path(td) / f"f{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1",
                            "-vf", "scale=360:-2", "-q:v", "4", str(dst)], check=True)
            if dst.exists():
                frames.append((t, dst.read_bytes()))
    return frames


def _client():
    try:
        import anthropic
    except ImportError:
        return None
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return None
    return anthropic.Anthropic()


def inspect(media_root: Path, ad: dict[str, Any], question: str,
            start_s: float | None = None, end_s: float | None = None,
            usage_sink: list | None = None) -> dict[str, Any]:
    rel = ad.get("media_path") or ""
    path = (media_root / rel).resolve()
    result: dict[str, Any] = {
        "ad_id": ad["ad_id"], "brand": ad.get("brand"), "ad_source": ad.get("ad_source"),
        "media_path": rel, "ad_copy": ad.get("ad_copy"), "cta": ad.get("cta"),
    }
    if not rel or not path.exists() or media_root.resolve() not in path.parents:
        result.update(media_type=None, note="No local media file; only copy and CTA are available.")
        return result

    is_video = path.suffix.lower() in {".mp4", ".mov", ".webm"}
    result["media_type"] = "video" if is_video else "image"
    content: list[dict[str, Any]] = []
    if is_video:
        meta = probe(path)
        result.update(meta)
        s = max(0.0, start_s or 0.0)
        e = min(meta["duration_s"], end_s if end_s is not None else meta["duration_s"])
        if e <= s:
            e = meta["duration_s"]
        # denser sampling for short windows: roughly 2 fps, capped
        n = min(MAX_FRAMES, max(3, int((e - s) * 2)))
        frames = sample_frames(path, s, e, n)
        result["window"] = {"start": _fmt_ts(s), "end": _fmt_ts(e)}
        result["frames_sampled"] = [_fmt_ts(t) for t, _ in frames]
        for t, data in frames:
            content.append({"type": "text", "text": f"Frame at {_fmt_ts(t)}"})
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                        "data": base64.standard_b64encode(data).decode()}})
        if meta["has_audio"]:
            result["audio_note"] = "Audio track present but not transcribed; frames only."
    else:
        mt = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
        content.append({"type": "image", "source": {"type": "base64", "media_type": mt,
                                                    "data": base64.standard_b64encode(path.read_bytes()).decode()}})

    content.append({"type": "text", "text": (
        f"Ad copy: {ad.get('ad_copy')!r}\nCTA label: {ad.get('cta')!r}\n\nQuestion: {question}\n"
        "Answer in under 150 words, then list the key details as 'reference: detail' lines.")})

    key = hashlib.sha256(json.dumps([rel, question, result.get("window"), VISION_MODEL, os.environ.get("AGENT_PROVIDER") or bool(os.environ.get("GEMINI_API_KEY"))]).encode()).hexdigest()[:24]
    cache = CACHE_DIR / f"{key}.json"
    if cache.exists():
        result.update(json.loads(cache.read_text()), cached=True)
        return result

    from .llm import provider
    if provider() == "gemini" or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        try:
            answer, stop, model, u_in, u_out = _gemini_vision(path, is_video, content, start_s, end_s)
        except Exception as e:  # vision is advisory; never fail the case on it
            result.update(vlm_used=False, note=f"Gemini vision call failed: {type(e).__name__}: {e}")
            return result
        if usage_sink is not None:
            usage_sink.append({"model": model, "purpose": "inspect_creative", "input_tokens": u_in, "output_tokens": u_out})
        msg = None
    else:
        client = _client()
        if client is None:
            result.update(vlm_used=False, note="No model credentials; returned metadata only.")
            return result
        msg = client.messages.create(
            model=VISION_MODEL, max_tokens=2000, system=VLM_SYSTEM,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": content}],
        )
        answer, stop, model = "".join(b.text for b in msg.content if b.type == "text"), msg.stop_reason, VISION_MODEL
        if usage_sink is not None:
            usage_sink.append({"model": model, "purpose": "inspect_creative",
                               "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens})
    payload = {"vlm_used": True, "model": model, "answer": answer, "stop_reason": stop}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(payload))
    result.update(payload)
    return result


def _gemini_vision(path: Path, is_video: bool, content: list[dict[str, Any]],
                   start_s: float | None, end_s: float | None):
    """Gemini reads the whole video natively (frames and audio), clipped to the window; images go inline."""
    from google.genai import types
    from .llm import get_vision_backend
    be = get_vision_backend()

    def parts_for(model: str) -> list[Any]:
        # Gemma takes images but not audio/video: it gets the sampled frames; Gemini gets the video itself.
        return [types.Content(role="user", parts=_vision_parts(types, path, is_video and not model.startswith("gemma"),
                                                               content, start_s, end_s))]
    cfg = types.GenerateContentConfig(system_instruction=VLM_SYSTEM, max_output_tokens=4096,
                                      thinking_config=types.ThinkingConfig(thinking_budget=1024))

    class _U:  # usage is recorded by the caller from usage_metadata
        def add(self, *a, **k): pass
    resp, model = be.generate(parts_for, cfg, _U(), est_tokens=4000)
    u = resp.usage_metadata
    return (resp.text or "", str(resp.candidates[0].finish_reason) if resp.candidates else None, model,
            getattr(u, "prompt_token_count", 0) or 0,
            (getattr(u, "candidates_token_count", 0) or 0) + (getattr(u, "thoughts_token_count", 0) or 0))


def _vision_parts(types: Any, path: Path, send_video: bool, content: list[dict[str, Any]],
                  start_s: float | None, end_s: float | None) -> list[Any]:
    parts: list[Any] = []
    if send_video and path.stat().st_size < 18_000_000:
        vm = None
        if start_s is not None or end_s is not None:
            vm = types.VideoMetadata(start_offset=f"{max(0.0, start_s or 0.0):.2f}s",
                                     end_offset=f"{end_s:.2f}s" if end_s is not None else None)
        parts.append(types.Part(inline_data=types.Blob(data=path.read_bytes(), mime_type="video/mp4"), video_metadata=vm))
        parts.append(types.Part.from_text(text="Timestamps are measured from the start of the original video. "
                                               "Use the audio track too, quoting spoken lines with timestamps."))
        content = [c for c in content if c["type"] == "text" and not c["text"].startswith("Frame at")]
    for c in content:
        if c["type"] == "image":
            parts.append(types.Part.from_bytes(data=base64.b64decode(c["source"]["data"]), mime_type=c["source"]["media_type"]))
        else:
            parts.append(types.Part.from_text(text=c["text"]))
    return parts


def ffmpeg_available() -> bool:
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
