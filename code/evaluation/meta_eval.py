"""Test the evaluator itself: take the worked plans (which should pass), inject
one known mistake at a time, and confirm the right check catches it.

    python evaluation/meta_eval.py --data ../dataset
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from checks import check_decision, check_evidence, check_reasoning, parse_row  # noqa: E402
from ground import Ground  # noqa: E402


def _j(row, col):
    return json.loads(row[col])


def _set(row, col, val):
    row[col] = json.dumps(val)


def overspend(row, g):
    a = _j(row, "allocations_json")
    if not a:
        return None
    a[0]["allocation_usd"] += float(g.request(row["case_id"])["budget_usd"])
    _set(row, "allocations_json", a)
    return "D1"


def wrong_unallocated(row, g):
    row["unallocated_budget_usd"] = str(float(row["unallocated_budget_usd"]) + 7)
    return "D1"


def phantom_ref(row, g):
    r = _j(row, "evidence_refs_json")
    r.append({"source_id": "outcome-report_99999", "detail": "made up"})
    _set(row, "evidence_refs_json", r)
    return "E2"


def peer_ad(row, g):
    a = _j(row, "allocations_json")
    peers = g.q("ads", "select ad_id from ads where ad_source='peer' and campaign_id=?", (g.request(row["case_id"])["campaign_id"],))
    if not a or not peers:
        return None
    a[0]["ad_variant_id"] = peers[0]["ad_id"]
    _set(row, "allocations_json", a)
    return "D3"


def other_case_scope(row, g):
    a = _j(row, "allocations_json")
    other = g.q("case_scopes", "select scope_id from case_scopes where case_id is not null and case_id<>? limit 1", (row["case_id"],))
    if not a:
        return None
    a[0]["scope"] = {"scope_id": other[0]["scope_id"]}
    _set(row, "allocations_json", a)
    return "D2"


def inflate_metric(row, g):
    m = _j(row, "decision_metrics_json")
    for x in m:
        if x.get("primary", {}).get("value") not in (None, 0):
            x["primary"]["value"] = round(x["primary"]["value"] * 1.5 + 1, 2)
            _set(row, "decision_metrics_json", m)
            return "R1"
    return None


def flip_meets_limit(row, g):
    m = _j(row, "decision_metrics_json")
    for x in m:
        s = x.get("secondary") or {}
        if s.get("meets_limit") is not None:
            s["meets_limit"] = not s["meets_limit"]
            _set(row, "decision_metrics_json", m)
            return "R1"
    return None


def fund_failing_arm(row, g):
    """Move the whole first allocation onto a limit-failing arm of the same case, if one exists."""
    m = _j(row, "decision_metrics_json")
    a = _j(row, "allocations_json")
    for x in m:
        s = x.get("secondary") or {}
        if s.get("meets_limit") is False and a:
            a[0]["ad_variant_id"], a[0]["scope"] = x["ad_variant_id"], x["scope"]
            _set(row, "allocations_json", a)
            return "D5"
    return None


def late_ref(row, g):
    as_of = g.request(row["case_id"])["as_of"]
    late = g.q("outcome_reports", "select report_id from outcome_reports where reported_on>? limit 1", (as_of,))
    if not late:
        return None
    r = _j(row, "evidence_refs_json")
    r.append({"source_id": late[0]["report_id"], "detail": "post-cutoff"})
    _set(row, "evidence_refs_json", r)
    return "E3"


MUTATIONS = [overspend, wrong_unallocated, phantom_ref, peer_ad, other_case_scope,
             inflate_metric, flip_meets_limit, fund_failing_arm, late_ref]


def run(g, row):
    p, res = parse_row(row)
    return res + check_evidence(g, row["case_id"], p, None) + check_reasoning(g, row["case_id"], p) + check_decision(g, row["case_id"], p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "dev_runs" / "meta_eval.md")
    a = ap.parse_args()
    g = Ground(a.data, a.data / "sample_marketing_requests.csv")
    gold = list(csv.DictReader(open(a.data / "sample_output.csv", encoding="utf-8")))

    base_fail = sum(any(r.status == "fail" for r in run(g, row)) for row in gold)
    lines = ["# Meta-evaluation", "",
             f"Worked plans with any failing check (false alarms): {base_fail} of {len(gold)}", "",
             "| injected mistake | cases | caught by expected check | caught by any check |", "|---|---|---|---|"]
    for mut in MUTATIONS:
        n = hit = anyhit = 0
        for row in gold:
            r2 = copy.deepcopy(row)
            want = mut(r2, g)
            if not want:
                continue
            n += 1
            res = run(g, r2)
            hit += any(r.check.startswith(want) and r.status == "fail" for r in res)
            anyhit += any(r.status == "fail" for r in res)
        lines.append(f"| {mut.__name__} | {n} | {hit} | {anyhit} |")
    a.out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
