"""Code checks on one output.csv row (and its agent trace, when given).

Families follow the problem statement's review areas:
  E  evidence   right records, right scope, visible at the cutoff, actually retrieved
  R  reasoning  reported metrics re-derive from the cited records; comparisons and creative claims are consistent
  D  decision   budget, eligibility, caps, ad limits, secondary limit, objective
  X  gold       agreement with a worked plan (sample cases only)
No check knows any case's answer; all of them re-derive from the dataset.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from ground import Ground

JSON_COLS = ["allocations_json", "decision_metrics_json", "creative_recommendations_json",
             "comparisons_json", "evidence_refs_json"]
HARD = ("D1", "D2", "D3", "D4", "D5", "E0", "E2", "E3")
MONEY_TOL = 0.51        # dollars; plans round to whole dollars
REL_TOL = 0.02
PCT_TOL = 0.06          # percentage points, covers 2-decimal rounding


@dataclass
class R:
    check: str
    status: str               # pass | warn | fail | skip
    detail: str
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def score(self) -> Optional[float]:
        return {"pass": 1.0, "warn": 0.5, "fail": 0.0}.get(self.status)

    @property
    def hard(self) -> bool:
        return self.status == "fail" and self.check.startswith(HARD)


# Requests that ask for a forecast of the objective (e.g. "round the projected count down").
PROJECTION_ASKED = re.compile(r"project|forecast|extrapolat|per historical|historical spend", re.I)


def _close(a: Optional[float], b: Optional[float], abs_tol: float = 0.05) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= max(abs_tol, REL_TOL * abs(b))


def parse_row(row: dict) -> tuple[dict, list[R]]:
    out, errs = {}, []
    for c in JSON_COLS:
        try:
            v = json.loads(row.get(c) or "[]")
            if not isinstance(v, list):
                raise ValueError("not an array")
            out[c] = v
        except Exception as e:
            out[c] = []
            errs.append(R("E0_json_valid", "fail", f"{c}: {e}"))
    try:
        out["unallocated"] = float(row.get("unallocated_budget_usd"))
    except (TypeError, ValueError):
        out["unallocated"] = None
        errs.append(R("E0_json_valid", "fail", "unallocated_budget_usd is not a number"))
    out["rationale"] = row.get("rationale") or ""
    if not errs:
        errs.append(R("E0_json_valid", "pass", "all JSON cells parse as arrays"))
    return out, errs


def _sid(x: dict) -> Optional[str]:
    s = x.get("scope")
    return s.get("scope_id") if isinstance(s, dict) else s


# ====================================================================== evidence
def check_evidence(g: Ground, case_id: str, p: dict, trace: Optional[list[dict]]) -> list[R]:
    req = g.request(case_id)
    as_of = req["as_of"]
    out: list[R] = []
    refs = [r.get("source_id") for r in p["evidence_refs_json"] if isinstance(r, dict)]
    refs += [c.get("source_id") for c in p["creative_recommendations_json"] if isinstance(c, dict) and c.get("source_id")]
    refs = [r for r in refs if r]

    phantom, late = [], []
    for sid in set(refs):
        kind, row = g.source(sid)
        if row is None:
            phantom.append(sid)
            continue
        d = g.source_date(kind, row)
        if d and d > as_of:
            late.append(f"{sid}@{d}")
    out.append(R("E1_cites_evidence", "pass" if refs else "fail", f"{len(set(refs))} distinct sources cited"))
    out.append(R("E2_sources_exist", "fail" if phantom else "pass",
                 f"cited IDs not in the dataset: {sorted(phantom)}" if phantom else "every cited ID exists"))
    out.append(R("E3_cutoff_respected", "fail" if late else "pass",
                 f"cited records dated after as_of {as_of}: {sorted(late)}" if late else f"all cited records visible by {as_of}"))

    # Each funded arm should be backed by at least one of its own records.
    cited = set(refs)
    unbacked = []
    for a in p["allocations_json"]:
        ad, sc = a.get("ad_variant_id"), _sid(a)
        if not ad or not sc or g.ad(ad) is None:
            continue
        f = g.arm(case_id, ad, sc)
        own = set(f.delivery_ids) | set(f.outcome_report_ids) | set(f.sec_report_ids) | {sc}
        own |= {l["limit_id"] for l in g.ad_limits(sc, ad, as_of)}
        if not own & cited:
            unbacked.append(f"{ad}@{sc}")
    out.append(R("E4_funded_arms_cited", "warn" if unbacked else "pass",
                 f"funded arms with none of their own records cited: {unbacked}" if unbacked else "each funded arm cites its own records"))

    # Completed comparisons for this case must be used.
    tests = g.ab_tests_for_case(case_id, as_of)
    used = {c.get("comparison_id") for c in p["comparisons_json"] if c.get("status") == "analyzed"}
    missing = sorted(set(tests) - used)
    out.append(R("E5_completed_tests_used", "skip" if not tests else ("warn" if missing else "pass"),
                 f"visible completed comparisons not analyzed: {missing}" if missing else f"{len(tests)} completed comparison(s) visible"))

    if trace is not None:
        out += check_trace(case_id, p, trace, refs)
    return out


def check_trace(case_id: str, p: dict, trace: list[dict], refs: list[str]) -> list[R]:
    """Evidence the agent actually retrieved, from CaseTools.call() trace entries."""
    out: list[R] = []
    tools = [t.get("tool") for t in trace]
    for need in ("get_request", "get_campaign_brief", "query_performance"):
        out.append(R(f"E6_called_{need}", "pass" if need in tools else "fail", f"{tools.count(need)} call(s)"))
    retrieved = {i for t in trace for i in (t.get("result_ids") or [])}
    retrieved.add(case_id)
    unretrieved = sorted(set(refs) - retrieved)
    out.append(R("E7_cited_ids_were_retrieved", "fail" if unretrieved else "pass",
                 f"cited but never returned by a tool: {unretrieved}" if unretrieved else "every cited ID came back from a tool call"))
    needs_creative = any(c.get("reference") for c in p["creative_recommendations_json"])
    looked = any(t in tools for t in ("inspect_creative", "get_video_segments"))
    out.append(R("E8_creative_inspected", "skip" if not needs_creative else ("pass" if looked else "fail"),
                 "creative references backed by inspect_creative/get_video_segments" if looked else "creative cited but never inspected"))
    errs = [t for t in trace if t.get("error")]
    out.append(R("E9_tool_errors", "warn" if errs else "pass", f"{len(errs)} tool call(s) errored"))
    return out


# ====================================================================== reasoning
def check_reasoning(g: Ground, case_id: str, p: dict) -> list[R]:
    req = g.request(case_id)
    limit, op = float(req["secondary_limit_pct"]), req["secondary_operator"]
    out: list[R] = []
    for i, m in enumerate(p["decision_metrics_json"]):
        ad, sc = m.get("ad_variant_id"), _sid(m)
        tag = f"{ad}@{sc}"
        if not ad or not sc:
            out.append(R(f"R0_metric_{i}", "fail", f"{tag}: missing ad or scope"))
            continue
        f = g.arm(case_id, ad, sc)
        if not f.delivery_ids:
            out.append(R(f"R1_metric_{i}", "fail", f"{tag}: no deliveries visible at the cutoff"))
            continue
        problems, notes = [], []
        if "spend_usd" in m and m["spend_usd"] is not None and not _close(float(m["spend_usd"]), f.spend, MONEY_TOL):
            problems.append(f"spend {m['spend_usd']} vs {f.spend}")
        if m.get("qualifying_outcomes") is not None and float(m["qualifying_outcomes"]) not in f.outcome_candidates:
            problems.append(f"outcomes {m['qualifying_outcomes']} vs visible {f.outcome_candidates}")
        prim = m.get("primary") or {}
        cands = g.primary_candidates(case_id, f)
        if prim.get("name") and prim["name"] != req["objective"]:
            problems.append(f"primary is {prim['name']}, objective is {req['objective']}")
        if prim.get("value") is not None:
            if prim.get("status") == "projected":
                if PROJECTION_ASKED.search(req.get("question") or ""):
                    notes.append("primary is the projection the request asks for; spend and outcomes checked as reported")
                else:
                    problems.append("primary marked projected but the request asks for no projection")
            elif not cands:
                notes.append("primary not re-derivable from columns (value terms in question text)")
            elif not any(_close(float(prim["value"]), c) for c in cands):
                problems.append(f"primary {prim['value']} vs derivable {[round(c, 2) for c in cands[:4]]}")
        sec = m.get("secondary") or {}
        if sec:
            truth = f.sec_rate_pct
            if sec.get("status") == "pending" and truth is not None and not f.sec_pending:
                problems.append(f"secondary marked pending but settled at {truth:.2f}%")
            if sec.get("value") is not None:
                if truth is None:
                    problems.append(f"secondary {sec['value']} reported but nothing settled by cutoff")
                elif not _close(float(sec["value"]), truth, PCT_TOL):
                    problems.append(f"secondary {sec['value']} vs {truth:.2f}%")
            if sec.get("limit") is not None and float(sec["limit"]) != limit:
                problems.append(f"limit {sec['limit']} vs request {limit}")
            if sec.get("value") is not None and sec.get("meets_limit") is not None:
                ok = float(sec["value"]) <= limit if op == "<=" else float(sec["value"]) >= limit
                if ok != sec["meets_limit"]:
                    problems.append("meets_limit contradicts value and limit")
            if sec.get("value") is None and sec.get("meets_limit") is not None:
                problems.append("meets_limit set without a value")
        out.append(R(f"R1_metric_{i}", "fail" if problems else ("warn" if notes else "pass"),
                     f"{tag}: " + ("; ".join(problems + notes) if problems or notes else "re-derives from the records"),
                     {"spend": f.spend, "outcomes": f.outcome_candidates, "sec_pct": f.sec_rate_pct}))

    tests = g.ab_tests_for_case(case_id, req["as_of"])
    for i, c in enumerate(p["comparisons_json"]):
        st = c.get("status")
        if st == "analyzed":
            cid = c.get("comparison_id")
            arms_db = {r["arm_id"] for r in tests.get(cid, [])}
            if cid not in tests:
                out.append(R(f"R2_comparison_{i}", "fail", f"{cid} is not a completed comparison visible for this case"))
            elif set(c.get("arms") or []) - arms_db:
                out.append(R(f"R2_comparison_{i}", "fail", f"{cid} arms {c.get('arms')} vs recorded {sorted(arms_db)}"))
            else:
                ok = bool(c.get("finding")) and c.get("varied") and c.get("held_fixed")
                out.append(R(f"R2_comparison_{i}", "pass" if ok else "warn", f"{cid}: arms match; finding/varied/held_fixed present={bool(ok)}"))
        elif st == "proposed":
            missing = [k for k in ("arms", "varied", "held_fixed", "decision_rule") if not c.get(k)]
            if len(c.get("arms") or []) < 2:
                missing.append("two arms")
            if "estimated_cost_usd" in c and "fits_budget" not in c:
                missing.append("fits_budget")
            if c.get("estimated_cost_usd") is not None and c.get("available_for_test_usd") is not None and "fits_budget" in c:
                if (float(c["estimated_cost_usd"]) <= float(c["available_for_test_usd"])) != bool(c["fits_budget"]):
                    missing.append("fits_budget contradicts cost vs available")
            if c.get("available_for_test_usd") is not None and p["unallocated"] is not None and \
                    not _close(float(c["available_for_test_usd"]), p["unallocated"], MONEY_TOL):
                missing.append(f"available_for_test_usd {c['available_for_test_usd']} vs unallocated {p['unallocated']}")
            out.append(R(f"R3_proposed_{i}", "fail" if missing else "pass",
                         f"proposed test problems: {missing}" if missing else "proposed test is fully specified"))
        else:
            out.append(R(f"R3_proposed_{i}", "fail", f"unknown comparison status {st!r}"))

    # Creative timestamps must fall inside a cited video segment.
    for i, cr in enumerate(p["creative_recommendations_json"]):
        ref, src = cr.get("reference"), cr.get("source_id")
        if not ref or not src or not str(src).startswith("video-segment"):
            continue
        _, seg = g.source(src)
        ts = [int(a) * 60 + int(b) for a, b in re.findall(r"(\d{1,2}):(\d{2})", ref)]
        if seg and ts:
            lo, hi = seg["segment_start_ms"] / 1000, seg["segment_end_ms"] / 1000
            inside = all(lo - 0.5 <= t <= hi + 0.5 for t in ts)
            out.append(R(f"R4_creative_ts_{i}", "pass" if inside else "fail",
                         f"{ref} vs {src} window {lo:.0f}-{hi:.0f}s"))
    return out


# ====================================================================== decision
def check_decision(g: Ground, case_id: str, p: dict) -> list[R]:
    req = g.request(case_id)
    budget, as_of = float(req["budget_usd"]), req["as_of"]
    limit, op = float(req["secondary_limit_pct"]), req["secondary_operator"]
    allocs = p["allocations_json"]
    total = sum(float(a.get("allocation_usd") or 0) for a in allocs)
    out: list[R] = []
    un = p["unallocated"]
    ok = total <= budget + 0.01 and un is not None and abs(total + un - budget) <= 0.01 and un >= -0.01
    out.append(R("D1_budget", "pass" if ok else "fail", f"allocated {total:g} + unallocated {un} vs budget {budget:g}"))

    scopes = g.scopes(case_id)
    bad_scope, bad_ad, cap_breach, sec_fail, sec_pending = [], [], [], [], []
    per_scope: dict[str, float] = {}
    per_arm: dict[tuple, float] = {}
    for a in allocs:
        ad, sc, amt = a.get("ad_variant_id"), _sid(a), float(a.get("allocation_usd") or 0)
        s = scopes.get(sc)
        if not s or s["eligible"] != 1:
            bad_scope.append(f"{sc}({'not this case' if not s else 'ineligible'})")
        row = g.ad(ad) if ad else None
        if not row or row["ad_source"] != "campaign" or row["campaign_id"] != req["campaign_id"]:
            bad_ad.append(f"{ad}({'unknown' if not row else row['ad_source'] + '/' + row['campaign_id']})")
        per_scope[sc] = per_scope.get(sc, 0) + amt
        per_arm[(ad, sc)] = per_arm.get((ad, sc), 0) + amt
    for sc, amt in per_scope.items():
        cap = scopes.get(sc, {}).get("max_spend_usd")
        if cap is not None and amt > cap + 0.01:
            cap_breach.append(f"{sc} ${amt:g} > scope cap ${cap:g}")
    for (ad, sc), amt in per_arm.items():
        lims = [l for l in g.ad_limits(sc, ad, as_of) if l["effective_on"] <= as_of and l["max_spend_usd"] is not None]
        if lims:
            lim = sorted(lims, key=lambda l: l["reported_on"])[-1]   # GUESS: latest limit governs
            if amt > lim["max_spend_usd"] + 0.01:
                cap_breach.append(f"{ad}@{sc} ${amt:g} > {lim['limit_id']} ${lim['max_spend_usd']:g}")
        if ad and sc and amt > 0:
            f = g.arm(case_id, ad, sc)
            v = f.sec_rate_pct
            if v is None:
                sec_pending.append(f"{ad}@{sc}")
            elif not (v <= limit if op == "<=" else v >= limit):
                sec_fail.append(f"{ad}@{sc}={v:.2f}%")
    out.append(R("D2_scope_eligible", "fail" if bad_scope else "pass", f"bad scopes: {bad_scope}" if bad_scope else "all funded scopes are eligible scopes of this case"))
    out.append(R("D3_campaign_ads_only", "fail" if bad_ad else "pass", f"not fundable: {bad_ad}" if bad_ad else "only the client's campaign ads funded"))
    out.append(R("D4_caps_and_limits", "fail" if cap_breach else "pass", "; ".join(cap_breach) or "within scope caps and ad limits"))
    out.append(R("D5_secondary_limit", "fail" if sec_fail else ("warn" if sec_pending else "pass"),
                 f"funded arms over the {op}{limit:g}% limit: {sec_fail}" if sec_fail else
                 (f"funded with no settled secondary result: {sec_pending}" if sec_pending else "every funded arm meets the secondary limit")))

    # Objective: is money going to the best eligible, limit-meeting arm? (cost_per_outcome only)
    if req["objective"] == "cost_per_outcome" and allocs:
        best = []
        for sc, s in scopes.items():
            if s["eligible"] != 1:
                continue
            ads = {d["ad_id"] for d in g.q("delivery_report", "select ad_id from delivery_report where scope_id=? and delivery_date<=?", (sc, as_of))}
            for ad in ads:
                row = g.ad(ad)
                if not row or row["ad_source"] != "campaign":
                    continue
                f = g.arm(case_id, ad, sc)
                v = f.sec_rate_pct
                c = g.primary_candidates(case_id, f)
                if v is not None and (v <= limit if op == "<=" else v >= limit) and c:
                    best.append((min(c), ad, sc))
        funded = {(a.get("ad_variant_id"), _sid(a)) for a in allocs}
        if best:
            def room(ad, sc):
                """Dollars the arm could still take: its ad limit minus what the plan gave it."""
                lims = [l for l in g.ad_limits(sc, ad, as_of) if l["effective_on"] <= as_of and l["max_spend_usd"] is not None]
                cap = sorted(lims, key=lambda l: l["reported_on"])[-1]["max_spend_usd"] if lims else float("inf")
                return cap - per_arm.get((ad, sc), 0)
            off = []
            for ad, sc in funded:
                mine = [v for v, a2, s2 in best if a2 == ad and s2 == sc]
                if not mine:
                    continue
                scope_cap = scopes.get(sc, {}).get("max_spend_usd")
                scope_full = scope_cap is not None and per_scope.get(sc, 0) >= scope_cap - 0.01
                better = [a2 for v, a2, s2 in best if s2 == sc and v < mine[0] - 1e-9 and room(a2, sc) > 0.01]
                if better and not scope_full:
                    off.append(f"{ad}@{sc} while {better} had room")
            out.append(R("D6_follows_objective", "warn" if off else "pass",
                         f"cheaper limit-meeting arm left unfunded: {off}" if off
                         else "money goes to the cheapest limit-meeting arms with room, per scope"))
    return out


# ====================================================================== gold
def check_gold(p: dict, gold: dict) -> list[R]:
    def arms(x):
        return {(a.get("ad_variant_id"), _sid(a)): float(a.get("allocation_usd") or 0) for a in x}
    got, exp = arms(p["allocations_json"]), arms(json.loads(gold["allocations_json"]))
    keys = set(got) | set(exp)
    j = len(set(got) & set(exp)) / len(keys) if keys else 1.0
    diff = sum(abs(got.get(k, 0) - exp.get(k, 0)) for k in keys)
    out = [R("X1_same_arms", "pass" if j == 1 else ("warn" if j >= 0.5 else "fail"), f"Jaccard {j:.2f}; expected {sorted(exp)}"),
           R("X2_same_amounts", "pass" if diff <= 1 else ("warn" if diff <= 0.2 * (sum(exp.values()) or 1) else "fail"), f"total $ difference {diff:g}")]
    try:
        gu = float(gold["unallocated_budget_usd"])
        out.append(R("X3_same_unallocated", "pass" if p["unallocated"] is not None and abs(p["unallocated"] - gu) <= 1 else "fail",
                     f"{p['unallocated']} vs expected {gu:g}"))
    except (TypeError, ValueError):
        pass
    return out
