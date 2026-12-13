"""Run the campaign-planning agent over a requests CSV and write output.csv.

  python code/main.py                                   # all 500 scored requests -> output.csv at the repo root
  python code/main.py --requests dataset/sample_marketing_requests.csv --out runs/sample_output.csv
  python code/main.py --cases case_01,case_02 --workers 2
  python code/main.py --dry-run --limit 3               # plumbing check, no model calls

Model (agent/llm.py): Cerebras, DeepSeek or OpenRouter when CEREBRAS_/DEEPSEEK_/OPENROUTER_API_KEY is set;
else Google Gemini/Gemma when GEMINI_API_KEY is set (GEMINI_MODELS, GEMINI_TPM; see gemma_free.env);
else Claude (ANTHROPIC_API_KEY). AGENT_PROVIDER and AGENT_MODEL override the choice.
Per-case traces go to --traces (default code/traces); the usage report to code/evaluation/usage_report.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent import llm, runner  # noqa: E402
from agent.llm import ToolCall  # noqa: E402
from agent.data import DataStore  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# USD per million tokens (input, output, cache read, cache write 5m). Update if pricing changes.
# Gemini API free tier (Gemma 4 and Gemini flash models) bills $0; DeepSeek peak list prices
# (off-peak is half); Claude list prices for the Anthropic path. Unlisted models count as $0.
PRICES = {"qwen-3.8-27b": (0, 0, 0, 0),  # Cerebras free trial
          "mistral-medium-latest": (0, 0, 0, 0), "mistral-large-latest": (0, 0, 0, 0),  # Mistral free Experiment plan
          "deepseek-flash": (0.30, 1.20, 0.006, 0), "deepseek-v4-pro": (1.32, 3.96, 0.044, 0),
          "gemma-4-31b-it": (0, 0, 0, 0), "gemma-4-26b-a4b-it": (0, 0, 0, 0), "gemini-3.8-flash": (0, 0, 0, 0),
          "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0), "claude-sonnet-5-5": (2.0, 10.0, 0.10, 2.5),
          "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125)}


class FakeBackend:
    """Stands in for the model in --dry-run: checks the allocation once, then submits an empty plan."""
    name = "dry-run"

    class _Chat:
        model_used = "dry-run"

        def __init__(self): self.n = 0
        def add_user(self, text): pass
        def add_results(self, results): pass

        def step(self, usage):
            self.n += 1
            if self.n == 1:
                return [ToolCall("t1", "check_allocation", {"allocations": []})]
            return [ToolCall("t2", "submit_plan", {"allocations": [], "decision_metrics": [], "creative_recommendations": [],
                                                   "comparisons": [], "evidence_refs": [], "rationale": "dry run"})]

    def new_chat(self, system, tools):
        return self._Chat()


def provider_label(model: str) -> str:
    for prefix, label in (("gemini", "Google"), ("gemma", "Google"), ("gpt", "OpenAI"), ("o3", "OpenAI"),
                          ("o4", "OpenAI"), ("grok", "xAI"), ("deepseek", "DeepSeek"), ("mistral", "Mistral"),
                          ("magistral", "Mistral"),
                          ("qwen", "Cerebras"), ("claude", "Anthropic")):
        if model.startswith(prefix):
            return label
    return "other"


def write_usage_report(path: Path, usage: runner.Usage, vision: list[dict], n_requests: int, wall_s: float,
                       attempts: int = 0) -> None:
    rows, tot = [], {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "cost": 0.0}
    by = {m: dict(v) for m, v in usage.by_model.items()}
    for v in vision:  # vision calls made inside inspect_creative
        m = by.setdefault(v.get("model", "vision"), {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0})
        m["calls"] += 1; m["input"] += v.get("input_tokens", 0); m["output"] += v.get("output_tokens", 0)
    for model, m in sorted(by.items()):
        pi, po, pr, pw = PRICES.get(model, (0, 0, 0, 0))
        cost = (m["input"] * pi + m["output"] * po + m["cache_read"] * pr + m["cache_write"] * pw) / 1e6
        rows.append(f"| {provider_label(model)} | {model} | {m['calls']} | {m['input']:,} | {m['cache_read']:,} | {m['cache_write']:,} | {m['output']:,} | ${cost:,.2f} |")
        for k in ("calls", "input", "output", "cache_read", "cache_write"):
            tot[k] += m[k]
        tot["cost"] += cost
    all_tok = tot["input"] + tot["output"] + tot["cache_read"] + tot["cache_write"]
    n = max(n_requests, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""# Token usage and cost

Final run: {n_requests} requests{f", {attempts} attempts (an attempt replaced by a rerun still counts)" if attempts > n_requests else ""}, model time {wall_s/60:.1f} min (summed per case when rebuilt from traces). Prices are list USD per million tokens
(input / output / cache read / cache write): {", ".join(f"{k} {PRICES.get(k, (0, 0, 0, 0))[0]}/{PRICES.get(k, (0, 0, 0, 0))[1]}/{PRICES.get(k, (0, 0, 0, 0))[2]}/{PRICES.get(k, (0, 0, 0, 0))[3]}" for k in sorted(by))}.{" Every model above ran on a free tier, so nothing was billed." if tot["cost"] == 0 else ""}

| Provider | Model | Calls | Input tokens (uncached) | Cache read | Cache write | Output tokens | Est. cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
{chr(10).join(rows)}
| **Total** | | {tot['calls']} | {tot['input']:,} | {tot['cache_read']:,} | {tot['cache_write']:,} | {tot['output']:,} | ${tot['cost']:,.2f} |

- Total tokens: {all_tok:,}; average per request: {all_tok / n:,.0f}
- Model calls per request: {tot['calls'] / n:.1f}
- Estimated cost per request: ${tot['cost'] / n:.4f}
- Model calls inside `inspect_creative` (vision) are included in their model's row.
- Attempts stopped by a restart of the run wrote no trace and are not counted; they ran on the same free tier.
{_judge_usage_note(path.parent / "judge_usage.json")}""", encoding="utf-8")


def _judge_usage_note(judge_file: Path) -> str:
    """The evaluator's LLM judge (evaluation/main.py --judge-sample) writes its own token counts."""
    if not judge_file.exists():
        return ""
    try:
        j = json.loads(judge_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    models = j.get("by_model", j) if isinstance(j, dict) else {}
    parts = [f"{m}: {v.get('calls', 0)} calls, {v.get('input', 0):,} input / {v.get('output', 0):,} output tokens"
             for m, v in models.items() if isinstance(v, dict)]
    return ("- Evaluator LLM judge (not part of the agent run): " + "; ".join(parts) + "\n") if parts else ""


def usage_from_traces(trace_dir: Path, case_ids: list[str]):
    """Rebuild run totals from per-case traces, so the report covers the whole output.csv
    even when it was produced over several --resume runs. None if any trace lacks token counts."""
    usage, vision, wall = runner.Usage(), [], 0.0
    # Attempts replaced by a --redo run still cost calls, so they count too.
    superseded = sorted((trace_dir / "superseded").glob("*.json")) if (trace_dir / "superseded").is_dir() else []
    for tr in [trace_dir / f"{cid}.json" for cid in case_ids] + superseded:
        if not tr.exists():
            return None
        d = json.loads(tr.read_text(encoding="utf-8"))
        if "usage" not in d:
            return None
        for model, m in d["usage"].items():
            u = usage.by_model.setdefault(model, {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0})
            for k in u:
                u[k] += m.get(k, 0)
            usage.calls += m.get("calls", 0)
        vision += d.get("vision_usage", [])
        wall += d.get("wall_s", 0.0)
    return usage, vision, len(case_ids), wall, len(case_ids) + len(superseded)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    ap.add_argument("--requests", type=Path, default=None, help="defaults to <dataset>/marketing_requests.csv")
    ap.add_argument("--out", type=Path, default=None, help="defaults to <repo root>/output.csv")
    ap.add_argument("--traces", type=Path, default=Path(__file__).resolve().parent / "traces",
                    help="per-case agent traces (scored traces ship inside code.zip)")
    ap.add_argument("--usage-report", type=Path, default=Path(__file__).resolve().parent / "evaluation" / "usage_report.md")
    ap.add_argument("--cases", default="", help="comma-separated case_ids")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--lanes", default="", help="run several providers side by side, e.g. 'xai:8,gemini:6' "
                    "(provider:workers). Cases are split evenly; a lane that empties its share takes cases from the "
                    "others, and a failed case is retried (LANE_TRIES attempts per lane, default 2).")
    ap.add_argument("--resume", action="store_true", help="skip cases already in --out")
    ap.add_argument("--redo", default="", help="with --resume: case_ids to run again with the current code "
                    "(comma-separated, or @file with one per line); a case's row and trace are replaced only "
                    "when its new run completes")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--usage-only", action="store_true", help="rebuild --usage-report from the traces of the rows "
                    "in --out (superseded attempts included) and exit; calls no model")
    a = ap.parse_args()

    requests = a.requests or a.dataset / "marketing_requests.csv"
    out = a.out or ROOT / "output.csv"  # the submission's output.csv lives at the repository root
    with requests.open(newline="", encoding="utf-8") as f:
        case_ids = [r["case_id"] for r in csv.DictReader(f)]
    if a.cases:
        want = set(a.cases.split(","))
        case_ids = [c for c in case_ids if c in want]
    if a.limit:
        case_ids = case_ids[: a.limit]

    done: dict[str, dict] = {}
    if a.resume and out.exists():
        with out.open(newline="", encoding="utf-8") as f:
            done = {r["case_id"]: r for r in csv.DictReader(f)}

    if a.usage_only:
        with out.open(newline="", encoding="utf-8") as f:
            have = {r["case_id"] for r in csv.DictReader(f)}
        agg = usage_from_traces(a.traces, [c for c in case_ids if c in have])
        if agg is None:
            sys.exit("usage report not rebuilt: a row's trace is missing or has no token counts")
        write_usage_report(a.usage_report, *agg)
        print(f"wrote {a.usage_report} from {agg[4]} traces")
        return

    system = runner.build_system_prompt(a.dataset)
    usage, vision, rows, failed = runner.Usage(), [], dict(done), []
    t0 = time.time()
    redo_list: list[str] = []
    if a.redo:
        src = Path(a.redo[1:]).read_text().split() if a.redo.startswith("@") else a.redo.split(",")
        redo_list = [c.strip() for c in src if c.strip()]
    redo = set(redo_list)
    # New cases first, then reruns in the order given (e.g. oldest first), so a quota stop hurts least.
    todo = [c for c in case_ids if c not in done] + [c for c in dict.fromkeys(redo_list) if c in done and c in set(case_ids)]
    runner.REDO_KEEP_OLD_TRACE = redo  # see runner.run_case: the replaced attempt's trace is kept for the usage report

    if a.lanes and not a.dry_run:
        run_lanes(a, case_ids, todo, system, usage, rows, failed, t0, out)
        return finish(a, case_ids, todo, usage, vision, rows, failed, t0, out)

    backend = FakeBackend() if a.dry_run else llm.get_backend()
    local = threading.local()  # sqlite connections are per thread

    def one(cid: str):
        if not hasattr(local, "store"):
            local.store = DataStore(a.dataset)
        return cid, runner.run_case(backend, local.store, cid, system, usage, a.traces)

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        futs = {ex.submit(one, c): c for c in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            cid = futs[fut]
            try:
                _, row = fut.result()
                rows[cid] = row
                tr = a.traces / f"{cid}.json"
                if tr.exists():
                    vision += json.loads(tr.read_text()).get("vision_usage", [])
            except Exception as e:  # keep going; the case is retried with --resume
                failed.append(cid)
                print(f"[fail] {cid}: {type(e).__name__}: {e}", file=sys.stderr)
            print(f"[{i}/{len(todo)}] {cid} {time.time() - t0:.0f}s", file=sys.stderr)
            # checkpoint every case so a crash loses nothing
            _write(out, case_ids, rows)

    finish(a, case_ids, todo, usage, vision, rows, failed, t0, out)


def run_lanes(a, case_ids, todo, system, usage, rows, failed, t0, out) -> None:
    """Several providers at once. Each lane owns an even share of the cases (interleaved, so every lane
    sees every campaign); when its share is empty it takes from the lane with the most left. A failed case
    is retried, preferably in a lane that has quota now, up to LANE_TRIES times per lane before it counts
    as failed. A lane out of daily quota hands its case on without using up an attempt."""
    from collections import deque
    lanes = []
    for spec in a.lanes.split(","):
        name, _, n = spec.strip().partition(":")
        lanes.append((name, max(1, int(n or 1)), llm.make_backend(name)))
    queues = {name: deque(todo[i::len(lanes)]) for i, (name, _, _) in enumerate(lanes)}
    tries: dict[str, dict[str, int]] = {}      # case -> lane -> attempts that ended in an error
    lane_tries = int(os.environ.get("LANE_TRIES", "2"))
    backends = {name: be for name, _, be in lanes}
    alive = {name: n for name, n, _ in lanes}   # workers still serving each lane

    def can(lane: str, c: str) -> bool:
        return tries.get(c, {}).get(lane, 0) < lane_tries

    def ready(lane: str) -> bool:  # has workers and, if it tracks daily quota, a model it can call now
        be = backends[lane]
        return alive[lane] > 0 and not (hasattr(be, "quota_wait") and be.quota_wait() > 0)
    lock = threading.Lock()
    done_n = [0]

    redo = runner.REDO_KEEP_OLD_TRACE  # reruns (main.py --redo) wait until no new case is left anywhere

    def pick(q, lane: str, want_redo: bool) -> str | None:
        for i, c in enumerate(q):
            if (c in redo) == want_redo and can(lane, c):
                del q[i]
                return c
        return None

    def take(lane: str) -> str | None:
        with lock:
            for want_redo in (False, True):
                c = pick(queues[lane], lane, want_redo)
                if c:
                    return c
                for k in sorted(queues, key=lambda k: len(queues[k]), reverse=True):  # busiest lane first
                    c = pick(queues[k], lane, want_redo) if k != lane else None
                    if c:
                        return c
            return None

    def worker(lane: str, backend) -> None:
        try:
            serve(lane, backend)
        finally:
            with lock:
                alive[lane] -= 1

    def serve(lane: str, backend) -> None:
        store = DataStore(a.dataset)
        while True:
            # A lane whose models are all out of daily quota sleeps until the reset instead of taking cases.
            qw = backend.quota_wait() if hasattr(backend, "quota_wait") else 0.0
            if qw > 0:
                with lock:
                    left = sum(len(q) for q in queues.values())
                if not left or qw == float("inf"):
                    return
                time.sleep(min(qw, 300))
                continue
            cid = take(lane)
            if cid is None:
                return
            t_case = time.time()
            quota = False
            try:
                row = runner.run_case(backend, store, cid, system, usage, a.traces)
                ok, err = True, ""
            except llm.QuotaExhausted as e:
                ok, err, quota = False, f"QuotaExhausted: {e}", True
            except Exception as e:
                ok, err = False, f"{type(e).__name__}: {e}"
            with lock:
                if ok:
                    rows[cid] = row
                    done_n[0] += 1
                    print(f"[{done_n[0]}/{len(todo)}] {cid} lane={lane} {time.time() - t_case:.0f}s "
                          f"total={time.time() - t0:.0f}s", file=sys.stderr, flush=True)
                    _write(out, case_ids, rows)
                elif quota:
                    # The lane ran dry, not the case: hand it on without counting this attempt.
                    others = [k for k in queues if k != lane and ready(k) and can(k, cid)]
                    target = max(others, key=lambda k: len(queues[k])) if others else lane
                    queues[target].appendleft(cid)
                    print(f"[quota] {cid} lane={lane} -> {target}: {err[:160]}", file=sys.stderr, flush=True)
                else:
                    t = tries.setdefault(cid, {})
                    t[lane] = t.get(lane, 0) + 1
                    # Prefer a lane that can call a model now and has tried this case least; another lane first.
                    retry = sorted((k for k in queues if alive[k] > 0 and can(k, cid)),
                                   key=lambda k: (not ready(k), t.get(k, 0), k == lane))
                    if retry:
                        queues[retry[0]].appendleft(cid)
                        print(f"[retry] {cid} lane={lane} -> {retry[0]}: {err[:200]}", file=sys.stderr, flush=True)
                    else:
                        failed.append(cid)
                        print(f"[fail] {cid}: {err[:300]}", file=sys.stderr, flush=True)

    threads = [threading.Thread(target=worker, args=(name, be), daemon=True)
               for name, n, be in lanes for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def finish(a, case_ids, todo, usage, vision, rows, failed, t0, out) -> None:
    _write(out, case_ids, rows)
    if not a.dry_run and todo:
        agg = usage_from_traces(a.traces, [c for c in case_ids if c in rows])
        if agg is not None:  # every case in the output has a trace with its own token counts
            write_usage_report(a.usage_report, *agg)
        else:
            write_usage_report(a.usage_report, usage, vision, len(todo), time.time() - t0)
    print(f"wrote {sum(c in rows for c in case_ids)}/{len(case_ids)} rows to {out}; failed: {failed or 'none'}")


def _write(out: Path, order: list[str], rows: dict[str, dict]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        # SUBMISSION.md: UTF-8, LF line endings (csv's default is CRLF), compact single-line JSON cells.
        w = csv.DictWriter(f, fieldnames=runner.OUTPUT_COLS, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writeheader()
        for c in order:
            if c in rows:
                w.writerow({k: rows[c].get(k, "") for k in runner.OUTPUT_COLS})
    tmp.replace(out)


if __name__ == "__main__":
    main()
