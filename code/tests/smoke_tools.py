"""Smoke test: run every tool on worked sample case_01 and check the numbers that the
published sample plan reports. Run from the repo root: python3 code/tests/smoke_tools.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.data import DataStore
from agent.tools import CaseTools

t = CaseTools(DataStore(), "case_01")
assert t.get_request()["as_of"] == "2026-06-05"
assert "Starbucks" in t.get_campaign_brief()["brief_markdown"]
scopes = {s["scope_id"]: s for s in t.list_case_scopes()["scopes"]}
assert scopes["scope_29"]["max_spend_usd"] == 110
perf = t.query_performance()
assert perf["hidden_after_cutoff"]["reports"] >= 1          # secondary-report_05 (Jun 8) must be hidden
d4 = next(d for d in perf["deliveries"] if d["delivery_id"] == "delivery_04")
assert [s["status"] for s in d4["secondary_snapshots"]] == ["pending"]
ab = t.get_ab_tests()["comparisons"]
assert ab and ab[0]["comparison_id"] == "ab-test_01"
lim = t.get_ad_limits()["limits"]
assert any(l["limit_id"] == "ad-limit_01" and l["in_effect_at_cutoff"] for l in lim)
m = {r["label"]: r for r in t.compute_metrics([
    {"label": "boston_video", "delivery_ids": ["delivery_01"], "outcome_report_ids": ["outcome-report_02"], "secondary_report_ids": ["secondary-report_01"]},
    {"label": "boston_text", "delivery_ids": ["delivery_02"], "outcome_report_ids": ["outcome-report_04"], "secondary_report_ids": ["secondary-report_02"]},
    {"label": "seattle_video", "delivery_ids": ["delivery_03"], "outcome_report_ids": ["outcome-report_06"], "secondary_report_ids": ["secondary-report_03"]},
    {"label": "seattle_text", "delivery_ids": ["delivery_04"], "outcome_report_ids": ["outcome-report_08"], "secondary_report_ids": ["secondary-report_04"]},
    {"label": "leak", "delivery_ids": ["delivery_04"], "outcome_report_ids": [], "secondary_report_ids": ["secondary-report_05"]},
])["results"]}
# expected values from dataset/sample_output.csv, case_01
assert m["boston_video"]["primary"]["cost_per_outcome_usd"] == 6.0 and m["boston_video"]["secondary"]["value_pct"] == 12.0
assert m["boston_video"]["secondary"]["meets_limit"] is False
assert m["boston_text"]["primary"]["cost_per_outcome_usd"] == 9.0 and m["boston_text"]["secondary"]["value_pct"] == 4.0
assert m["seattle_video"]["secondary"]["value_pct"] == 3.33
assert m["seattle_text"]["primary"]["cost_per_outcome_usd"] == 10.0 and m["seattle_text"]["secondary"]["status"] == "pending"
assert m["leak"]["warnings"], "a post-cutoff report must raise a warning"
chk = t.check_allocation([{"ad_id": "ad_12", "scope_id": "scope_110", "allocation_usd": 55},
                          {"ad_id": "ad_13", "scope_id": "scope_29", "allocation_usd": 110}])
assert chk["ok"] and chk["unallocated_budget_usd"] == 15, chk
bad = t.check_allocation([{"ad_id": "ad_12", "scope_id": "scope_110", "allocation_usd": 70}])
assert not bad["ok"]
seg = t.get_video_segments("delivery_03")["segments"]
assert any(s["segment_report_id"] == "video-segment_02" and s["start"] == "00:03.00" for s in seg)
ci = t.inspect_creative("ad_13", "What happens on screen between 3s and 4s?", 3, 4)
assert ci["media_type"] == "video" and ci["frames_sampled"], ci
print("vlm_used:", ci.get("vlm_used"), "| frames:", ci["frames_sampled"])
print("trace calls:", len(t.trace), "| ids retrieved:", len({i for c in t.trace for i in c["result_ids"]}))
print("ALL SMOKE CHECKS PASSED")
