"""LLM agent loop that turns one marketing request into one output.csv row.

Flow per case:
  1. Prefetch the core evidence (request, brief, scopes, ads, ad limits, visible
     performance, completed A/B tests) through CaseTools so it is traced.
  2. Claude reads it, calls more tools as needed (compute_metrics, video segments,
     peer benchmarks, inspect_creative, check_allocation), then calls submit_plan.
  3. Code validates the plan (schema, budget, eligibility, caps, ad limits, secondary
     limit on funded rows). Failures go back to the model as a tool error, up to
     MAX_REPAIRS times. Unallocated budget is always recomputed in code.

The model makes every judgment (which snapshot counts, what is comparable, what to
fund, what to test). Code only fetches, does arithmetic and checks limits.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from .data import DataStore
from .tools import TOOL_SPECS, CaseTools, to_json

MAX_TURNS = int(os.environ.get("AGENT_MAX_TURNS", "24"))
MAX_REPAIRS = 2
REDO_KEEP_OLD_TRACE: set[str] = set()  # case_ids rerun with main.py --redo
PREFETCH = ["get_request", "get_campaign_brief", "list_case_scopes", "list_ads",
            "get_ad_limits", "query_performance", "get_ab_tests"]
JSON_COLS = ["allocations_json", "decision_metrics_json", "creative_recommendations_json",
             "comparisons_json", "evidence_refs_json"]
OUTPUT_COLS = ["case_id", "allocations_json", "unallocated_budget_usd", *JSON_COLS[1:], "rationale"]

_arr = {"type": "array", "items": {"type": "object"}}
_metric = {"type": "object", "properties": {
    "name": {"type": "string"}, "value": {"type": ["number", "null"]}, "unit": {"type": "string"},
    "status": {"type": "string", "enum": ["confirmed", "pending", "unavailable", "partial_window", "projected"]}},
    "required": ["name", "value", "unit", "status"]}
_secondary = {"type": "object", "properties": {
    **_metric["properties"], "operator": {"type": "string"}, "limit": {"type": "number"},
    "meets_limit": {"type": ["boolean", "null"]}},
    "required": ["name", "value", "unit", "status", "operator", "limit", "meets_limit"]}
# Spelled out so models fill every field on the first submit (the field guide plus spend and outcomes,
# which let a reader re-derive the primary value).
DECISION_METRIC = {"type": "object", "properties": {
    "ad_variant_id": {"type": "string"},
    "scope": {"type": "object", "properties": {"scope_id": {"type": "string"}}, "required": ["scope_id"]},
    "primary": _metric, "secondary": _secondary,
    "spend_usd": {"type": ["number", "null"]}, "qualifying_outcomes": {"type": ["number", "null"]}},
    "required": ["ad_variant_id", "scope", "primary", "secondary", "spend_usd", "qualifying_outcomes"]}

SUBMIT_PLAN = {
    "name": "submit_plan",
    "description": "Submit the final campaign plan for this request. Call exactly once, after checking the allocation. "
                   "Each list follows the JSON field guide in the system prompt.",
    "input_schema": {
        "type": "object",
        "properties": {
            "allocations": {"type": "array", "items": {
                "type": "object",
                "properties": {"ad_variant_id": {"type": "string"}, "scope_id": {"type": "string"},
                               "allocation_usd": {"type": "number"}},
                "required": ["ad_variant_id", "scope_id", "allocation_usd"]}},
            "decision_metrics": {"type": "array", "items": DECISION_METRIC},
            "creative_recommendations": _arr,
            "comparisons": _arr,
            "evidence_refs": _arr,
            "rationale": {"type": "string"},
        },
        "required": ["allocations", "decision_metrics", "creative_recommendations",
                     "comparisons", "evidence_refs", "rationale"],
    },
}


def _repo_doc(root: Path, name: str) -> str:
    p = root / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


def build_system_prompt(dataset_root: Path) -> str:
    # The challenge's own task and field guide, verbatim, so the model follows the contract.
    field_guide = _repo_doc(dataset_root, "output_json.md")
    # The full challenge statement costs ~3k tokens per call; the rules below already encode it.
    # Free-tier token limits make that matter, so it is opt-in.
    problem = _repo_doc(dataset_root.parent, "problem_statement.md") if os.environ.get("AGENT_INCLUDE_PROBLEM") else \
        "(omitted to save tokens; the rules above and the field guide below are the contract)"
    return f"""You are a performance-marketing analyst at an agency. For one client request you recommend which ads
to fund, in which scopes, and how much, plus creative edits and A/B tests, using only evidence visible at the
request's as_of date. You have tools over the agency's records; every number you report must come from them.

How to work:
- The first message already holds the request, brief, scopes, ads, ad limits, performance snapshots and
  completed comparisons. Read the request question carefully: it often names a delivery, report, market,
  date, price or rule that decides the answer.
- Match the qualifying outcome definition in the request/brief to each report's measurement_definition and
  event. Reject snapshots that count a different event, are unsigned or superseded, or were published after
  as_of. Say which snapshot you used and why.
- Use compute_metrics for every metric you report (cost per outcome, net value, secondary rate). Do not do
  the arithmetic in your head.
- Fund only campaign ads (never peer ads) in eligible client scopes, within scope caps, ad limits in effect,
  and the budget. Fund a row only if its secondary metric meets the limit with confirmed evidence; if the
  evidence is pending, partial or missing, do not fund it and leave that money unallocated. Respect minimum
  evidence thresholds stated in the request. Leave unsupported money unallocated rather than forcing spend.
- In each eligible scope, fund the one campaign ad that does best on the request's objective among those that
  pass the secondary limit: lowest cost per outcome for cost_per_outcome, most confirmed outcomes for
  max_confirmed_outcomes, highest net value for net_value. A pending variant cannot displace a confirmed one,
  even if it might win once it settles; say what result would change the plan instead.
- Size each funded row to the tightest cap: the lowest of the scope's max_spend_usd, any ad limit in effect at
  as_of for that ad and scope, and the budget still left. A scope capped at 0 is closed. If the budget runs
  short, fill the scope with the better primary metric first. Whatever is left stays unallocated, and the
  rationale says why (a cap binds, a scope is closed, nothing passes the limit).
- Proposed tests and creative edits do not spend today's budget: unallocated_budget_usd counts rollout
  allocations only.
- Credit a creative element only when a completed comparison isolates it (audience, placement, offer fixed).
  For language, check both ad copy language and audience language. Use peer ads only as benchmarks when goal,
  audience and measurement window are comparable; say so explicitly.
- When a creative detail matters, use get_video_segments and/or inspect_creative and cite the timestamp,
  image detail or exact copy line. Fill a creative recommendation's reference only from what those tools returned.
- For proposed tests with prices: estimated_cost_usd (one number: both arms plus fees), available_for_test_usd =
  budget left after rollout, fits_budget; fits_deadline only if a result date is given (include delivery + reporting time).
- Work in as few turns as possible: batch all extra tool calls into one turn, then call submit_plan once. Every source_id you
  cite must be an ID returned by a tool. Keep the rationale to 2-4 plain sentences.
- decision_metrics: one entry per ad and scope that affects the decision (funded or rejected). primary.name is the
  request's objective (cost_per_outcome or net_value in USD; max_confirmed_outcomes as a count), with spend_usd and
  qualifying_outcomes alongside: the arm's reported totals at the cutoff, never a projection. If the request has you
  project the objective (e.g. budget / historical spend x outcomes), primary.value is that projection with status
  projected. secondary.name is the request's secondary_metric, value in percent, with operator,
  limit, meets_limit and status (confirmed or pending).
- evidence_refs must be complete, not a sample: cite the case_id (objective, budget, cutoff), every eligible
  scope you considered (with its cap), and for every candidate ad in those scopes the outcome report and the
  secondary report you relied on (funded or rejected, including pending ones), plus any ad limit, A/B test,
  video segment or creative you used. One short factual detail per ref (e.g. "Rejection rate 1 of 14 over 3 days").

=== Challenge statement (data, for the output contract) ===
{problem}

=== JSON field guide for output.csv ===
{field_guide}
"""


class Usage:
    def __init__(self) -> None:
        self.calls = 0
        self._lock = threading.Lock()
        self.by_model: dict[str, dict[str, int]] = {}

    def add(self, model: str, u: Any) -> None:
      with self._lock:
        self.calls += 1
        m = self.by_model.setdefault(model, {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0})
        m["calls"] += 1
        m["input"] += getattr(u, "input_tokens", 0) or 0
        m["output"] += getattr(u, "output_tokens", 0) or 0
        m["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
        m["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0


def normalize_plan(plan: dict[str, Any]) -> list[str]:
    """Accept the shapes models commonly send for an allocation (nested scope as in output.csv, ad_id for
    ad_variant_id, numbers as strings) and drop rows that still lack an ad, a scope or an amount.
    Returns notes for the model about what was not understood."""
    notes, rows = [], []
    raw = plan.get("allocations")
    for a in raw if isinstance(raw, list) else []:
        if not isinstance(a, dict):
            notes.append(f"allocation {a!r} is not an object")
            continue
        aid = a.get("ad_variant_id") or a.get("ad_id")
        scope = a.get("scope")
        sid = a.get("scope_id") or (scope.get("scope_id") if isinstance(scope, dict) else scope if isinstance(scope, str) else None)
        try:
            usd = float(a.get("allocation_usd"))
        except (TypeError, ValueError):
            usd = None
        if not aid or not sid or usd is None:
            notes.append(f"allocation {json.dumps(a)[:200]} needs ad_variant_id, scope_id and a numeric allocation_usd")
            continue
        rows.append({"ad_variant_id": str(aid), "scope_id": str(sid), "allocation_usd": usd})
    plan["allocations"] = rows
    for k in ("decision_metrics", "creative_recommendations", "comparisons", "evidence_refs"):
        v = plan.get(k)
        if isinstance(v, dict):
            plan[k] = [v]
        elif v is None:
            plan[k] = []
    for dm in plan["decision_metrics"]:
        if not isinstance(dm, dict):
            continue
        if not dm.get("ad_variant_id") and dm.get("ad_id"):
            dm["ad_variant_id"] = dm.pop("ad_id")
        if not isinstance(dm.get("scope"), dict):
            sid = dm.pop("scope_id", None) or (dm.get("scope") if isinstance(dm.get("scope"), str) else None)
            if sid:
                dm["scope"] = {"scope_id": sid}
        else:
            dm.pop("scope_id", None)
    if not isinstance(plan.get("rationale"), str):
        plan["rationale"] = str(plan.get("rationale") or "")
    return notes


def validate_plan(tools: CaseTools, plan: dict[str, Any]) -> list[str]:
    issues: list[str] = normalize_plan(plan)
    for k in ("decision_metrics", "creative_recommendations", "comparisons", "evidence_refs"):
        if not isinstance(plan.get(k), list) or not all(isinstance(x, dict) for x in plan[k]):
            issues.append(f"{k} must be an array of objects")
    allocs = [a for a in plan.get("allocations", []) if a.get("allocation_usd", 0) > 0]
    chk = tools.check_allocation([{"ad_id": a["ad_variant_id"], "scope_id": a["scope_id"],
                                   "allocation_usd": a["allocation_usd"]} for a in allocs])
    issues += chk.get("issues", [])
    # A funded row needs a confirmed pass on the secondary limit; failing, pending or unknown is not enough.
    funded = {(a["ad_variant_id"], a["scope_id"]) for a in allocs}
    for dm in plan.get("decision_metrics", []):
        if not isinstance(dm, dict):
            continue
        key = (dm.get("ad_variant_id"), (dm.get("scope") or {}).get("scope_id"))
        sec = dm.get("secondary") or {}
        if key in funded and sec.get("meets_limit") is False:
            issues.append(f"{key[0]}@{key[1]} is funded but its secondary metric fails the limit")
        elif key in funded and (sec.get("meets_limit") is not True or sec.get("status") != "confirmed"):
            issues.append(f"{key[0]}@{key[1]} is funded but its secondary metric is not a confirmed pass "
                          f"(status {sec.get('status')}, meets_limit {sec.get('meets_limit')})")
    # Every cited source must be a record a tool returned in this run.
    unknown = sorted({str(e.get("source_id")) for e in plan.get("evidence_refs", []) or []
                      if isinstance(e, dict) and e.get("source_id") not in _known_ids(tools)})
    if unknown:
        issues.append("evidence_refs cite IDs no tool returned in this run: " + ", ".join(unknown[:10]))
    for a in allocs:
        if not any((dm.get("ad_variant_id"), (dm.get("scope") or {}).get("scope_id")) == (a["ad_variant_id"], a["scope_id"])
                   for dm in plan.get("decision_metrics", [])):
            issues.append(f"funded {a['ad_variant_id']}@{a['scope_id']} has no decision_metrics entry")
    # A timestamp or frame detail is a claim about the creative itself: it needs a look at the creative.
    looked = any(t.get("tool") in ("inspect_creative", "get_video_segments") for t in tools.trace)
    if not looked and any(isinstance(c, dict) and c.get("reference") for c in plan.get("creative_recommendations", [])):
        issues.append("creative_recommendations give a reference (timestamp, frame or copy detail) but this run never "
                      "called inspect_creative or get_video_segments: call one for that ad and cite what it returns, "
                      "or leave reference empty")
    tests = {i for t in tools.trace if t.get("tool") == "get_ab_tests" for i in (t.get("result_ids") or [])
             if str(i).startswith("ab-test")}
    budget = float(tools.req["budget_usd"])
    spent = sum(a["allocation_usd"] for a in allocs)
    arm_ids = {t["comparison_id"]: {a["arm_id"] for a in t["arms"]} for t in tools.get_ab_tests()["comparisons"]}
    for i, c in enumerate(plan.get("comparisons", [])):
        if not isinstance(c, dict):
            continue
        for k in ("estimated_cost_usd", "available_for_test_usd"):
            v = c.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                issues.append(f"comparisons[{i}].{k} must be one number in USD (got {json.dumps(v)[:80]})")
        if c.get("status") == "analyzed" and c.get("comparison_id") not in tests:
            issues.append(f"comparisons[{i}] is 'analyzed' but {c.get('comparison_id')!r} is not a completed A/B test "
                          f"from get_ab_tests ({', '.join(sorted(tests)) or 'none for this case'}): cite one, or make it "
                          "a 'proposed' test")
        elif c.get("status") == "analyzed":
            recorded = arm_ids.get(c["comparison_id"], set())
            bad = [a for a in (c.get("arms") or []) if a not in recorded]
            if bad or not c.get("arms"):
                issues.append(f"comparisons[{i}].arms must list the recorded arm ids of {c['comparison_id']} exactly "
                              f"({', '.join(sorted(recorded))}), not {json.dumps(c.get('arms'))[:120]}")
        elif c.get("status") == "proposed":
            missing = [k for k in ("arms", "varied", "held_fixed", "decision_rule") if not c.get(k)]
            if len(c.get("arms") or []) < 2:
                missing.append("two arms")
            if c.get("estimated_cost_usd") is not None and "fits_budget" not in c:
                missing.append("fits_budget")
            if missing:
                issues.append(f"comparisons[{i}] (proposed) is missing {', '.join(missing)}")
            avail = c.get("available_for_test_usd")
            if isinstance(avail, (int, float)) and not isinstance(avail, bool) and abs(avail - (budget - spent)) > 0.51:
                issues.append(f"comparisons[{i}].available_for_test_usd {avail} should be the budget left after the "
                              f"allocations ({budget - spent:.2f})")
        elif c.get("status") not in ("analyzed", "proposed"):
            issues.append(f"comparisons[{i}].status must be 'analyzed' or 'proposed'")
    issues += _metric_consistency(tools, plan)
    return issues


def _settled_secondary(tools: CaseTools, delivery_ids: list[str]) -> bool:
    """True if any report of the request's secondary metric for these deliveries has settled by the cutoff."""
    metric = tools.req.get("secondary_metric")
    return any(tools._visible(r["reported_on"]) and r["metric"] == metric and r["numerator"] is not None
               for r in tools.store.secondary_reports(delivery_ids))


def _outcome_candidates(tools: CaseTools, delivery_ids: list[str]) -> list[float]:
    """Every count the arm's outcomes could be: one visible success-event snapshot per delivery, summed
    (a pending or missing snapshot counts 0)."""
    per: dict[str, set[float]] = {d: set() for d in delivery_ids}
    for r in tools.store.outcome_reports(delivery_ids):
        if tools._visible(r["reported_on"]) and r["event"] == tools.req["success_event"] and r["count"] is not None:
            per[r["delivery_id"]].add(float(r["count"]))
    cands = [0.0]
    for d in delivery_ids:
        cands = [c + v for c in cands for v in (per[d] or {0.0})][:64]
    return sorted(set(cands))


def _metric_consistency(tools: CaseTools, plan: dict[str, Any]) -> list[str]:
    """decision_metrics must agree with the records and with themselves: spend_usd is the spend of the arm's
    deliveries visible at the cutoff, and primary.value follows from spend and outcomes for the objective."""
    issues: list[str] = []
    req = tools.req
    vis, _ = tools._visible_deliveries()
    for dm in plan.get("decision_metrics", []):
        if not isinstance(dm, dict):
            continue
        ad, sid = dm.get("ad_variant_id"), (dm.get("scope") or {}).get("scope_id")
        tag = f"for {ad} in {sid}"  # no ad@scope token: the out-of-repairs fallback defunds rows named that way
        try:
            sp = None if dm.get("spend_usd") is None else float(dm["spend_usd"])
            oc = None if dm.get("qualifying_outcomes") is None else float(dm["qualifying_outcomes"])
            pv = (dm.get("primary") or {}).get("value")
            pv = None if pv is None else float(pv)
        except (TypeError, ValueError):
            issues.append(f"decision_metrics {tag}: spend_usd, qualifying_outcomes and primary.value must be numbers or null")
            continue
        arm = [d for d in vis if d["ad_id"] == ad and d["scope_id"] == sid]
        missing = [k for k in ("spend_usd", "qualifying_outcomes") if k not in dm]
        if missing and arm:
            issues.append(f"decision_metrics {tag}: add {' and '.join(missing)} (null if unknown)")
        sec = dm.get("secondary") or {}
        if isinstance(sec, dict):
            try:
                lim_ok = sec.get("limit") is None or abs(float(sec["limit"]) - float(req["secondary_limit_pct"])) < 1e-6
            except (TypeError, ValueError):
                lim_ok = False
            if not lim_ok or (sec.get("operator") not in (None, req.get("secondary_operator"))):
                issues.append(f"decision_metrics {tag}: secondary.limit and operator must be the request's "
                              f"({req.get('secondary_operator')} {req.get('secondary_limit_pct')} percent), "
                              f"not {sec.get('operator')} {sec.get('limit')}")
            if sec.get("value") is None and sec.get("meets_limit") is not None:
                issues.append(f"decision_metrics {tag}: secondary.meets_limit must be null when secondary.value is null")
            if sec.get("value") is not None and arm and not _settled_secondary(tools, [d["delivery_id"] for d in arm]):
                issues.append(f"decision_metrics {tag}: secondary.value {sec.get('value')} but no settled "
                              f"{req.get('secondary_metric')} report is visible for this arm by the cutoff: use value "
                              "null, meets_limit null and status pending (or unavailable)")
        if sp is not None and arm:
            real = round(sum(d["spend_usd"] or 0 for d in arm), 2)
            if abs(sp - real) > 0.51:
                issues.append(f"decision_metrics {tag}: spend_usd {sp:g} but its {len(arm)} visible deliveries spent {real:g}")
        if oc is not None and arm:
            cands = _outcome_candidates(tools, [d["delivery_id"] for d in arm])
            if not any(abs(oc - c) < 1e-6 for c in cands):
                issues.append(f"decision_metrics {tag}: qualifying_outcomes {oc:g} is not a reported count; its visible "
                              f"{req.get('success_event')} reports give {', '.join(f'{c:g}' for c in cands[:4])}. "
                              "spend_usd and qualifying_outcomes hold reported values; a projection goes in "
                              "primary.value with status projected")
        if pv is None or sp is None or oc is None or (dm.get("primary") or {}).get("status") == "projected":
            continue  # a projected primary is a forecast the request asked for, not spend and outcomes to date
        obj, want = req.get("objective"), None
        if obj == "cost_per_outcome" and oc > 0:
            want = sp / oc
        elif obj == "max_confirmed_outcomes":
            want = oc
        elif obj == "net_value" and req.get("outcome_value_usd") not in (None, ""):
            inc = float(req.get("incentive_cost_usd") or 0)
            want = oc * float(req["outcome_value_usd"]) - sp - oc * inc
        if want is not None and abs(pv - want) > max(0.51, abs(want) * 0.02):
            issues.append(f"decision_metrics {tag}: primary.value {pv:g} does not follow from spend_usd {sp:g} and "
                          f"qualifying_outcomes {oc:g} for objective {obj} (expected about {want:.2f})")
    return issues


def _known_ids(tools: CaseTools) -> set[str]:
    ids = {i for t in tools.trace for i in (t.get("result_ids") or [])}
    return ids | {tools.case_id, str(tools.req.get("campaign_id"))}


def enforce_limits(tools: CaseTools, plan: dict[str, Any]) -> list[str]:
    """Last-resort fallback after the repair rounds: clip each row to its scope cap, ad limits in effect and
    the budget left, in the model's order, and drop evidence refs no tool returned. Returns what it changed."""
    notes: list[str] = []
    budget_left = float(tools.req["budget_usd"])
    limits = [l for l in tools.get_ad_limits()["limits"]
              if l.get("in_effect_at_cutoff") and l.get("max_spend_usd") is not None]
    scope_used: dict[str, float] = {}
    kept = []
    for a in plan.get("allocations", []):
        sid, aid, amt = a.get("scope_id"), a.get("ad_variant_id"), float(a.get("allocation_usd") or 0)
        scope = tools._scopes.get(sid) or {}
        caps = [budget_left]
        if scope.get("max_spend_usd") is not None:
            caps.append(float(scope["max_spend_usd"]) - scope_used.get(sid, 0.0))
        caps += [float(l["max_spend_usd"]) for l in limits if l["scope_id"] == sid and l["ad_id"] == aid]
        new = max(0.0, min([amt, *caps]))
        if new < amt - 1e-9:
            notes.append(f"{aid}@{sid} clipped from {amt} to {new}")
        if new > 0:
            kept.append({**a, "allocation_usd": round(new, 2)})
            budget_left -= new
            scope_used[sid] = scope_used.get(sid, 0.0) + new
    plan["allocations"] = kept
    known = _known_ids(tools)
    refs = plan.get("evidence_refs") or []
    plan["evidence_refs"] = [e for e in refs if isinstance(e, dict) and e.get("source_id") in known]
    if len(plan["evidence_refs"]) < len(refs):
        notes.append(f"dropped {len(refs) - len(plan['evidence_refs'])} evidence refs no tool returned")
    return notes


def plan_to_row(case_id: str, budget: float, plan: dict[str, Any]) -> dict[str, str]:
    allocs = [{"ad_variant_id": a["ad_variant_id"], "scope": {"scope_id": a["scope_id"]},
               "allocation_usd": _clean_num(a["allocation_usd"])}
              for a in plan.get("allocations", []) if a.get("allocation_usd", 0) > 0]
    unalloc = _clean_num(round(budget - sum(a["allocation_usd"] for a in allocs), 2))
    dumps = lambda v: json.dumps(v or [], ensure_ascii=False, separators=(",", ":"))
    return {"case_id": case_id, "allocations_json": dumps(allocs), "unallocated_budget_usd": str(unalloc),
            "decision_metrics_json": dumps(plan.get("decision_metrics")),
            "creative_recommendations_json": dumps(plan.get("creative_recommendations")),
            "comparisons_json": dumps(plan.get("comparisons")),
            "evidence_refs_json": dumps(plan.get("evidence_refs")),
            "rationale": (plan.get("rationale") or "").strip()}


def _clean_num(x: float) -> float | int:
    return int(x) if float(x).is_integer() else round(float(x), 2)


def compact(obj: Any, parent: dict[str, Any] | None = None) -> Any:
    """Drop null/empty fields and fields that repeat the parent record, to keep prompts small
    (free-tier models cap input tokens per minute). Values are never changed."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if v is None or v == [] or v == {}:
                continue
            if parent is not None and k in parent and parent[k] == v and k != "report_id":
                continue
            out[k] = compact(v, obj)
        return out
    if isinstance(obj, list):
        return [compact(v, parent) for v in obj]
    return obj


def to_lines(obj: Any, indent: str = "") -> str:
    """Render a tool result as indented key=value lines: same fields and values as the JSON,
    roughly half the tokens because keys and quotes are not repeated as JSON syntax."""
    def scalar(v: Any) -> str:
        return json.dumps(v, ensure_ascii=False) if isinstance(v, str) and (" " in v or not v) else str(v)
    if isinstance(obj, dict):
        flat = [f"{k}={scalar(v)}" for k, v in obj.items() if not isinstance(v, (dict, list))]
        lines = [indent + " ".join(flat)] if flat else []
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                if isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v):
                    lines.append(f"{indent}  {k}=[{', '.join(scalar(x) for x in v)}]")
                else:
                    lines.append(f"{indent}  {k}:")
                    lines.append(to_lines(v, indent + "    "))
        return "\n".join(l for l in lines if l)
    if isinstance(obj, list):
        return "\n".join(to_lines(x, indent) if isinstance(x, (dict, list)) else indent + "- " + scalar(x) for x in obj)
    return indent + scalar(obj)


def render_prefetch(name: str, result: Any) -> str:
    c = compact(result)
    if os.environ.get("AGENT_LEAN") and name in ("query_performance", "list_case_scopes", "list_ads"):
        return to_lines(c)
    return to_json(c)


def agent_tool_specs() -> list[dict[str, Any]]:
    """Prefetched tools are left out of the model's tool list when AGENT_LEAN is set: their results are
    already in the first message, and each spec costs input tokens on every call."""
    if os.environ.get("AGENT_LEAN"):
        return [s for s in TOOL_SPECS if s["name"] not in PREFETCH]
    return list(TOOL_SPECS)


class _Tee:
    """Counts tokens both for the whole run and for this case (the case total goes into its trace,
    so a usage report can be rebuilt from traces after resumed runs)."""
    def __init__(self, *sinks: Usage) -> None:
        self.sinks = sinks

    def add(self, model: str, u: Any) -> None:
        for s in self.sinks:
            s.add(model, u)


def run_case(backend: Any, store: DataStore, case_id: str, system: str, usage: Usage,
             trace_dir: Path | None = None) -> dict[str, str]:
    case_usage = Usage()
    usage = _Tee(usage, case_usage)  # type: ignore[assignment]
    t_start = time.time()
    tools = CaseTools(store, case_id)
    budget = float(tools.req["budget_usd"])
    pre = {name: tools.call(name, {}) for name in PREFETCH}
    first = ("Evidence retrieved for this case (tool results, as_of cutoff applied; null fields omitted):\n"
             + "\n".join(f"<{k}>\n{render_prefetch(k, v)}\n</{k}>" for k, v in pre.items())
             + "\n\nAnswer the request in get_request. The tools above are already called: do not call them "
               "again. If you need more (compute_metrics, video segments, peer benchmarks, inspect_creative, "
               "check_allocation), request everything you need in ONE turn as parallel calls, then call "
               "submit_plan. submit_plan is validated automatically and returns any problems to fix.")
    chat = backend.new_chat(system, [*agent_tool_specs(), SUBMIT_PLAN])
    chat.add_user(first)
    plan: dict[str, Any] | None = None
    repairs, turns, last_issues = 0, 0, []
    log: list[dict[str, Any]] = []

    while turns < MAX_TURNS and plan is None:
        turns += 1
        calls = chat.step(usage)
        if not calls:
            log.append({"turn": turns, "stop": "no_tool_call"})
            chat.add_user("Call submit_plan with your final plan now.")
            continue
        results = []
        for c in calls:
            if c.name == "submit_plan":
                draft = dict(c.input)
                issues = validate_plan(tools, draft)
                tools.trace.append({"tool": "submit_plan", "args": {"n_alloc": len(draft.get("allocations", []))},
                                    "error": "; ".join(issues) or None, "result_ids": []})
                if issues and repairs < MAX_REPAIRS:
                    repairs += 1
                    last_issues = issues
                    results.append((c, "Plan rejected, fix and resubmit: " + "; ".join(issues), True))
                else:
                    plan, last_issues = draft, issues
                    results.append((c, "accepted", False))
            else:
                out = tools.call(c.name, dict(c.input))
                results.append((c, to_json(out), "error" in out and len(out) == 1))
        chat.add_results(results)

    if plan is None:
        plan = {"allocations": [], "decision_metrics": [], "creative_recommendations": [], "comparisons": [],
                "evidence_refs": [], "rationale": "No validated plan was produced, so the full budget is left unallocated."}
    elif last_issues:
        # Out of repair rounds: drop any funded row that still breaks a rule and leave its money unallocated.
        bad = {w for i in last_issues for w in i.split() if "@" in w}
        plan["allocations"] = [a for a in plan["allocations"] if f"{a['ad_variant_id']}@{a['scope_id']}" not in bad]
        # Issues with no ad@scope key (scope cap, budget, unknown evidence) are clipped in code.
        last_issues = last_issues + [f"fallback: {n}" for n in enforce_limits(tools, plan)]
    row = plan_to_row(case_id, budget, plan)

    if trace_dir:
        trace_dir.mkdir(parents=True, exist_ok=True)
        old = trace_dir / f"{case_id}.json"
        if case_id in REDO_KEEP_OLD_TRACE and old.exists():
            # A rerun replaces this case's row; its earlier attempt still cost calls, so the usage report keeps it.
            keep = trace_dir / "superseded"
            keep.mkdir(exist_ok=True)
            n = len(list(keep.glob(f"{case_id}.*.json"))) + 1
            old.rename(keep / f"{case_id}.{n}.json")
        (trace_dir / f"{case_id}.json").write_text(json.dumps({
            "case_id": case_id, "provider": backend.name, "model": chat.model_used, "turns": turns, "repairs": repairs,
            "unresolved_issues": last_issues, "tool_calls": tools.trace, "trace": tools.trace, "vision_usage": tools.usage,
            "usage": case_usage.by_model, "wall_s": round(time.time() - t_start, 1),
            "plan": plan, "row": row, "loop_log": log,
        }, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return row
