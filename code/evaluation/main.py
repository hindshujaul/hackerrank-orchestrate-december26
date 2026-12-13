"""Evaluate an output.csv run, one verdict per case.

    # scored run (writes evaluation/evaluation.md)
    python evaluation/main.py --output ../output.csv --requests ../dataset/marketing_requests.csv \
        --data ../dataset --traces ../traces

    # development: grade the worked plans, then grade our agent against them
    python evaluation/main.py --output ../dataset/sample_output.csv \
        --requests ../dataset/sample_marketing_requests.csv --data ../dataset --no-llm
    python evaluation/main.py --output ../sample_run.csv --requests ../dataset/sample_marketing_requests.csv \
        --data ../dataset --gold ../dataset/sample_output.csv --traces ../traces

Traces: one JSON file per case (<case_id>.json) holding the CaseTools trace list,
or an object with a "trace" key.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from checks import (JSON_COLS, R, check_decision, check_evidence, check_gold,  # noqa: E402
                    check_reasoning, parse_row)
from ground import Ground  # noqa: E402

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]
FAMILY = {"E": "evidence", "R": "reasoning", "D": "decision", "J": "judge", "X": "gold"}


def load_trace(traces: Path | None, case_id: str):
    if not traces:
        return None
    f = traces / f"{case_id}.json"
    if not f.exists():
        return []          # a missing trace is itself evidence of nothing retrieved
    t = json.loads(f.read_text())
    return t["trace"] if isinstance(t, dict) else t


def evaluate_case(g, row, trace, gold) -> list[R]:
    cid = row["case_id"]
    p, res = parse_row(row)
    steps = [("evidence", lambda: check_evidence(g, cid, p, trace)),
             ("reasoning", lambda: check_reasoning(g, cid, p)),
             ("decision", lambda: check_decision(g, cid, p))]
    if gold:
        steps.append(("gold", lambda: check_gold(p, gold)))
    for name, run in steps:
        try:
            res += run()
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            # A field of the wrong type (a list where a number belongs, say) is the plan's fault, not a
            # reason to stop grading the other rows.
            res.append(R(f"E0_malformed_{name}", "fail", f"{name} checks could not read the plan: {type(e).__name__}: {e}"))
    return res


def pick_for_judge(results: dict[str, list[R]], n: int) -> list[str]:
    """Spend scarce judge calls where they matter: flagged cases first, then an even spread."""
    if n < 0:
        return list(results)
    flagged = [c for c, res in results.items() if verdict(res)[0] in ("FAIL", "REVIEW")]
    rest = [c for c in results if c not in flagged]
    step = max(1, len(rest) // max(1, n - len(flagged))) if n > len(flagged) else len(rest) + 1
    return (flagged + rest[::step])[:n]


def verdict(res: list[R]) -> tuple[str, str]:
    hard = [r for r in res if r.hard]
    fails = [r for r in res if r.status == "fail" and not r.hard]
    warns = [r for r in res if r.status == "warn"]
    if hard:
        return "FAIL", "; ".join(f"{r.check}: {r.detail}" for r in hard[:3])
    if fails:
        return "REVIEW", "; ".join(f"{r.check}: {r.detail}" for r in fails[:3])
    if warns:
        return "PASS (warnings)", "; ".join(f"{r.check}: {r.detail}" for r in warns[:2])
    return "PASS", "all checks passed"


def family_scores(res: list[R]) -> dict[str, float | str]:
    fam = defaultdict(list)
    for r in res:
        if r.score is not None:
            fam[FAMILY.get(r.check[0], "other")].append(r.score)
    return {n: (round(sum(fam[n]) / len(fam[n]), 3) if fam[n] else "") for n in FAMILY.values()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--requests", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--traces", type=Path)
    ap.add_argument("--gold", type=Path, help="worked plans to compare against (sample cases only)")
    ap.add_argument("--out", type=Path, default=Path(__file__).parent)
    ap.add_argument("--no-llm", action="store_true", help="code checks only (same as --judge-sample 0)")
    ap.add_argument("--judge-sample", type=int, default=0,
                    help="run the LLM judge on N cases: every FAIL/REVIEW case first, then a spread of the rest. -1 = all")
    a = ap.parse_args(argv)

    g = Ground(a.data, a.requests)
    with open(a.output, encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = list(reader)
    gold = {r["case_id"]: r for r in csv.DictReader(open(a.gold, encoding="utf-8"))} if a.gold else {}

    # Run-level contract checks.
    ids = [r["case_id"] for r in rows]
    contract = {
        "header_exact": header == HEADER,
        "missing_cases": sorted(set(g.requests) - set(ids)),
        "unknown_cases": sorted(set(ids) - set(g.requests)),
        "duplicate_cases": sorted(k for k, v in Counter(ids).items() if v > 1),
    }

    a.out.mkdir(parents=True, exist_ok=True)
    parsed = {}
    for row in rows:
        cid = row["case_id"]
        if cid in g.requests:
            parsed[cid] = (row, evaluate_case(g, row, load_trace(a.traces, cid), gold.get(cid)))
    n_judge = 0 if a.no_llm else a.judge_sample
    judged = pick_for_judge({c: r for c, (_, r) in parsed.items()}, n_judge) if n_judge else []
    if judged:
        from judge import judge, to_results
        for cid in judged:
            row, res = parsed[cid]
            try:
                res += to_results(judge(g, cid, row, parse_row(row)[0], res))
            except Exception as e:
                res.append(R("J0_judge", "skip", f"judge failed: {e}"))

    summary, check_tally = [], defaultdict(Counter)
    with open(a.out / "results.jsonl", "w", encoding="utf-8") as fh:
        for cid, (row, res) in parsed.items():
            v, why = verdict(res)
            for r in res:
                fh.write(json.dumps({"case_id": cid, "check": r.check, "status": r.status, "detail": r.detail, "data": r.data}, default=str) + "\n")
                parts = r.check.split("_")
                check_tally["_".join(parts[:2])][r.status] += 1
            summary.append({"case_id": cid, "verdict": v, **family_scores(res), "reason": why})

    with open(a.out / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["case_id", "verdict", *FAMILY.values(), "reason"])
        w.writeheader()
        w.writerows(summary)

    vc = Counter(s["verdict"] for s in summary)
    md = [f"# Evaluation of `{a.output.name}`", "",
          f"{len(summary)} cases graded; LLM judge on {len(judged)} of them. "
          + ", ".join(f"{k}: {n}" for k, n in sorted(vc.items())), "",
          "## Output contract", "",
          f"- Header matches the published columns: {contract['header_exact']}",
          f"- Missing cases: {len(contract['missing_cases'])} {contract['missing_cases'][:10]}",
          f"- Unknown cases: {contract['unknown_cases'][:10]}; duplicates: {contract['duplicate_cases'][:10]}", "",
          "## Checks", "", "| check | pass | warn | fail | skip |", "|---|---|---|---|---|"]
    for k in sorted(check_tally):
        t = check_tally[k]
        md.append(f"| {k} | {t['pass']} | {t['warn']} | {t['fail']} | {t['skip']} |")
    md += ["", "## Verdict per case", "", "| case_id | verdict | evidence | reasoning | decision | judge | reason |",
           "|---|---|---|---|---|---|---|"]
    for s in summary:
        md.append(f"| {s['case_id']} | {s['verdict']} | {s['evidence']} | {s['reasoning']} | {s['decision']} | "
                  f"{s['judge']} | {s['reason'].replace('|', '/')[:220]} |")
    (a.out / "evaluation.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    if judged:
        from judge import USAGE
        (a.out / "judge_usage.json").write_text(json.dumps({"cases_judged": len(judged), "by_model": USAGE.by_model}, indent=2))
    print("\n".join(md[:12 + len(check_tally)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
