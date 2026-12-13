"""Evidence tools for the campaign-planning agent.

A ``CaseTools`` instance is bound to one request (case_id). Every tool reads the
request's ``as_of`` cutoff itself, so the model cannot ask for evidence that was
published after the decision date. Each call is appended to ``trace`` so the
evaluator can check which evidence the agent actually retrieved.

The tools return raw, cited records plus light arithmetic. Choosing between
conflicting report snapshots, judging creative details and building the plan are
left to the model.
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable

from . import creative
from .data import DataStore


def _num(x: str | None) -> float | None:
    try:
        return float(x) if x not in (None, "") else None
    except ValueError:
        return None


def _ratio(n: float | None, d: float | None, scale: float = 1.0, nd: int = 4) -> float | None:
    if n is None or not d:
        return None
    return round(n / d * scale, nd)


def _passes(value: float | None, op: str, limit: float | None) -> bool | None:
    if value is None or limit is None:
        return None
    return {"<=": value <= limit, "<": value < limit, ">=": value >= limit, ">": value > limit}.get(op)


@dataclass
class CaseTools:
    store: DataStore
    case_id: str
    trace: list[dict[str, Any]] = field(default_factory=list)
    usage: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.req = self.store.request(self.case_id)
        self.as_of = self.req["as_of"]
        self._scopes = {s["scope_id"]: s for s in self.store.case_scopes(self.case_id)}

    # ------------------------------------------------------------------ helpers
    def _visible(self, reported_on: str | None) -> bool:
        return bool(reported_on) and reported_on <= self.as_of

    def _case_deliveries(self) -> list[dict[str, Any]]:
        return self.store.deliveries(scope_ids=list(self._scopes))

    def _visible_deliveries(self) -> tuple[list[dict[str, Any]], int]:
        all_d = self._case_deliveries()
        vis = [d for d in all_d if d["delivery_date"] <= self.as_of]
        return vis, len(all_d) - len(vis)

    @staticmethod
    def _report_status(row: dict[str, Any], value_key: str) -> str:
        if row.get(value_key) is None:
            return "pending" if row.get("settles_on") else "unavailable"
        return "confirmed"

    # ------------------------------------------------------------------ tools
    def get_request(self) -> dict[str, Any]:
        r = {k: v for k, v in self.req.items() if not k.startswith("_")}
        r["budget_usd"] = _num(r.get("budget_usd"))
        r["secondary_limit_pct"] = _num(r.get("secondary_limit_pct"))
        r["outcome_value_usd"] = _num(r.get("outcome_value_usd"))
        r["incentive_cost_usd"] = _num(r.get("incentive_cost_usd"))
        r["source_id"] = self.case_id
        return r

    def get_campaign_brief(self) -> dict[str, Any]:
        cid = self.req["campaign_id"]
        b = self.store.briefs.get(cid)
        if not b:
            return {"campaign_id": cid, "error": "No brief found for this campaign."}
        return {"campaign_id": cid, "source_id": b["file"], "brief_markdown": b["text"]}

    def list_case_scopes(self) -> dict[str, Any]:
        rows = []
        for s in self._scopes.values():
            rows.append({k: s[k] for k in ("scope_id", "country", "region", "audience", "platform", "channel",
                                           "device", "os", "language", "age_band", "max_spend_usd")}
                        | {"eligible": bool(s["eligible"])})
        return {"case_id": self.case_id, "as_of": self.as_of, "scopes": rows,
                "note": "Only eligible scopes can be funded; max_spend_usd is the scope cap (null = no cap given)."}

    def list_ads(self, include_peers: bool = True) -> dict[str, Any]:
        rows = self.store.ads(campaign_id=self.req["campaign_id"])
        if not include_peers:
            rows = [r for r in rows if r["ad_source"] == "campaign"]
        for r in rows:
            mp = r.get("media_path") or ""
            r["media_type"] = "video" if mp.lower().endswith((".mp4", ".mov", ".webm")) else ("image" if mp else None)
        return {"campaign_id": self.req["campaign_id"], "ads": rows}

    def get_ad_limits(self) -> dict[str, Any]:
        rows = self.store.ad_limits(list(self._scopes))
        vis, hidden = [], 0
        for r in rows:
            if not self._visible(r["reported_on"]):
                hidden += 1
                continue
            r["in_effect_at_cutoff"] = r["effective_on"] <= self.as_of
            vis.append(r)
        return {"as_of": self.as_of, "limits": vis, "hidden_after_cutoff": hidden,
                "note": "Several limits can exist for one ad and scope; read reported_on, effective_on and reason to decide which governs."}

    def query_performance(self, scope_ids: list[str] | None = None, ad_ids: list[str] | None = None) -> dict[str, Any]:
        """Per-delivery performance with every outcome/secondary snapshot visible at the cutoff."""
        deliveries, hidden_deliveries = self._visible_deliveries()
        if scope_ids:
            deliveries = [d for d in deliveries if d["scope_id"] in set(scope_ids)]
        if ad_ids:
            deliveries = [d for d in deliveries if d["ad_id"] in set(ad_ids)]
        dids = [d["delivery_id"] for d in deliveries]
        outs = defaultdict(list)
        secs = defaultdict(list)
        hidden_reports = 0
        for r in self.store.outcome_reports(dids):
            if not self._visible(r["reported_on"]):
                hidden_reports += 1
                continue
            r["status"] = self._report_status(r, "count")
            r["is_success_event"] = r["event"] == self.req["success_event"]
            outs[r["delivery_id"]].append(r)
        for r in self.store.secondary_reports(dids):
            if not self._visible(r["reported_on"]):
                hidden_reports += 1
                continue
            r["status"] = self._report_status(r, "numerator")
            r["rate_pct"] = _ratio(r["numerator"], r["denominator"], 100, 2)
            r["is_request_metric"] = r["metric"] == self.req["secondary_metric"]
            secs[r["delivery_id"]].append(r)

        out = []
        for d in deliveries:
            o = outs[d["delivery_id"]]
            success = [x for x in o if x["is_success_event"]]
            out.append(d | {
                "ctr_pct": _ratio(d["clicks"], d["impressions"], 100, 2),
                "scope_eligible": bool(self._scopes[d["scope_id"]]["eligible"]),
                "outcome_snapshots": o,
                "secondary_snapshots": secs[d["delivery_id"]],
                # >1 visible snapshot of the success event: the model must pick the one whose
                # measurement_definition matches the brief (e.g. signed vs dashboard export).
                "success_snapshot_conflict": len(success) > 1,
            })
        return {"as_of": self.as_of, "success_event": self.req["success_event"],
                "secondary_metric": self.req["secondary_metric"], "deliveries": out,
                "hidden_after_cutoff": {"deliveries": hidden_deliveries, "reports": hidden_reports},
                "note": "Use compute_metrics with the report_ids you judge valid to get cost per outcome and the limit check."}

    def get_ab_tests(self) -> dict[str, Any]:
        deliveries, _ = self._visible_deliveries()
        rows = self.store.ab_tests_for_deliveries([d["delivery_id"] for d in self._case_deliveries()])
        tests: dict[str, dict[str, Any]] = {}
        hidden = 0
        for r in rows:
            if not self._visible(r["reported_on"]):
                hidden += 1
                continue
            t = tests.setdefault(r["comparison_id"], {"comparison_id": r["comparison_id"], "reported_on": r["reported_on"], "arms": {}})
            arm = t["arms"].setdefault(r["arm_id"], {"arm_id": r["arm_id"], "delivery_ids": [], "assignment_method": r["assignment_method"],
                                                     "changed_element": r["changed_element"], "held_fixed": r["held_fixed"]})
            arm["delivery_ids"].append(r["delivery_id"])
        for t in tests.values():
            t["arms"] = list(t["arms"].values())
        return {"as_of": self.as_of, "comparisons": list(tests.values()), "hidden_after_cutoff": hidden,
                "note": "Arm metrics: call query_performance / compute_metrics on each arm's delivery_ids. Credit an element only if the design isolates it."}

    def get_video_segments(self, delivery_id: str) -> dict[str, Any]:
        rows = [r for r in self.store.video_segments([delivery_id]) if self._visible(r["reported_on"])]
        for r in rows:
            r["start"] = creative._fmt_ts(r["segment_start_ms"] / 1000)
            r["end"] = creative._fmt_ts(r["segment_end_ms"] / 1000)
            r["retention_pct"] = _ratio(r["playbacks_at_end"], r["playbacks_at_start"], 100, 1)
        return {"delivery_id": delivery_id, "segments": rows,
                "note": "Timestamps are from the start of the linked original video."}

    def get_peer_benchmarks(self) -> dict[str, Any]:
        peers = [a for a in self.store.ads(campaign_id=self.req["campaign_id"]) if a["ad_source"] == "peer"]
        res = []
        for a in peers:
            ds = [d for d in self.store.deliveries(ad_ids=[a["ad_id"]]) if d["delivery_date"] <= self.as_of]
            dids = [d["delivery_id"] for d in ds]
            scopes = {s["scope_id"]: s for s in self.store.scopes_by_id([d["scope_id"] for d in ds])}
            outs = [r for r in self.store.outcome_reports(dids) if self._visible(r["reported_on"])]
            secs = [r for r in self.store.secondary_reports(dids) if self._visible(r["reported_on"])]
            res.append({"ad": a, "deliveries": [d | {"scope": scopes.get(d["scope_id"])} for d in ds],
                        "outcome_snapshots": outs, "secondary_snapshots": secs})
        return {"as_of": self.as_of, "peers": res,
                "note": "Use peer numbers as a benchmark only when goal, audience and measurement window are comparable. Peers are never fundable."}

    def compute_metrics(self, groups: list[dict[str, Any]]) -> dict[str, Any]:
        """Deterministic calculator over records the model selected.

        groups: [{label, delivery_ids, outcome_report_ids, secondary_report_ids, value_per_outcome_usd?}]
        """
        op = self.req.get("secondary_operator") or "<="
        limit = _num(self.req.get("secondary_limit_pct"))
        incentive = _num(self.req.get("incentive_cost_usd")) or 0.0
        all_d = {d["delivery_id"]: d for d in self._case_deliveries()}
        results = []
        for g in groups:
            warn: list[str] = []
            dids = g.get("delivery_ids", [])
            spend = 0.0
            for did in dids:
                d = all_d.get(did)
                if not d:
                    warn.append(f"{did} is not a delivery in this case's scopes")
                elif d["delivery_date"] > self.as_of:
                    warn.append(f"{did} delivered after cutoff")
                else:
                    spend += d["spend_usd"]
            outcomes, o_status = 0, "confirmed"
            for rid in g.get("outcome_report_ids", []):
                found = self.store.report_by_id(rid)
                if not found or found[0] != "outcome_reports":
                    warn.append(f"{rid} is not an outcome report"); o_status = "unavailable"; continue
                r = found[1]
                if r["delivery_id"] not in dids:
                    warn.append(f"{rid} belongs to {r['delivery_id']}, not to this group's deliveries")
                if not self._visible(r["reported_on"]):
                    warn.append(f"{rid} published {r['reported_on']}, after cutoff"); o_status = "unavailable"; continue
                if r["event"] != self.req["success_event"]:
                    warn.append(f"{rid} counts {r['event']}, not the success event {self.req['success_event']}")
                if r["count"] is None:
                    o_status = "pending"
                else:
                    outcomes += r["count"]
            num = den = 0
            s_status = "confirmed" if g.get("secondary_report_ids") else "unavailable"
            for rid in g.get("secondary_report_ids", []):
                found = self.store.report_by_id(rid)
                if not found or found[0] != "secondary_reports":
                    warn.append(f"{rid} is not a secondary report"); s_status = "unavailable"; continue
                r = found[1]
                if r["delivery_id"] not in dids:
                    warn.append(f"{rid} belongs to {r['delivery_id']}, not to this group's deliveries")
                if not self._visible(r["reported_on"]):
                    warn.append(f"{rid} published {r['reported_on']}, after cutoff"); s_status = "unavailable"; continue
                if r["metric"] != self.req["secondary_metric"]:
                    warn.append(f"{rid} measures {r['metric']}, not {self.req['secondary_metric']}")
                if r["numerator"] is None:
                    s_status = "pending"
                else:
                    num += r["numerator"]; den += r["denominator"] or 0
            cpo = round(spend / outcomes, 2) if (o_status == "confirmed" and outcomes) else None
            rate = _ratio(num, den, 100, 2) if s_status == "confirmed" else None
            vpo = g.get("value_per_outcome_usd")
            if vpo is None:
                vpo = _num(self.req.get("outcome_value_usd"))
            net = round(outcomes * vpo - spend - outcomes * incentive, 2) if (vpo is not None and o_status == "confirmed") else None
            results.append({
                "label": g.get("label"), "spend_usd": round(spend, 2), "outcomes": outcomes,
                "primary": {"cost_per_outcome_usd": cpo, "status": o_status,
                            "net_value_usd": net, "value_per_outcome_usd": vpo, "incentive_cost_usd": incentive or None},
                "secondary": {"name": self.req["secondary_metric"], "numerator": num, "denominator": den,
                              "value_pct": rate, "status": s_status, "operator": op, "limit": limit,
                              "meets_limit": _passes(rate, op, limit)},
                "warnings": warn,
            })
        return {"as_of": self.as_of, "results": results}

    def check_allocation(self, allocations: list[dict[str, Any]]) -> dict[str, Any]:
        """Validate a draft allocation against eligibility, scope caps, ad limits and budget."""
        budget = _num(self.req["budget_usd"]) or 0.0
        limits = self.get_ad_limits()["limits"]
        ads = {a["ad_id"]: a for a in self.store.ads(campaign_id=self.req["campaign_id"])}
        issues, per_scope = [], defaultdict(float)
        total = 0.0
        for a in allocations:
            sid, aid, amt = a.get("scope_id"), a.get("ad_id"), float(a.get("allocation_usd", 0))
            total += amt
            per_scope[sid] += amt
            s = self._scopes.get(sid)
            if not s:
                issues.append(f"{sid} is not a scope of {self.case_id}")
            elif not s["eligible"]:
                issues.append(f"{sid} is not eligible")
            if aid not in ads:
                issues.append(f"{aid} is not an ad of this campaign")
            elif ads[aid]["ad_source"] != "campaign":
                issues.append(f"{aid} is a peer ad and cannot be funded")
            for lim in limits:
                if lim["scope_id"] == sid and lim["ad_id"] == aid and lim["in_effect_at_cutoff"] \
                        and lim["max_spend_usd"] is not None and amt > lim["max_spend_usd"] + 1e-9:
                    issues.append(f"{aid}@{sid} ${amt} exceeds {lim['limit_id']} cap ${lim['max_spend_usd']} (check whether a later limit supersedes it)")
        for sid, amt in per_scope.items():
            cap = (self._scopes.get(sid) or {}).get("max_spend_usd")
            if cap is not None and amt > cap + 1e-9:
                issues.append(f"{sid} total ${amt} exceeds scope cap ${cap}")
        if total > budget + 1e-9:
            issues.append(f"allocations ${total} exceed budget ${budget}")
        return {"budget_usd": budget, "allocated_usd": round(total, 2),
                "unallocated_budget_usd": round(budget - total, 2), "ok": not issues, "issues": issues}

    def inspect_creative(self, ad_id: str, question: str, start_s: float | None = None,
                         end_s: float | None = None) -> dict[str, Any]:
        ads = self.store.ads(ad_ids=[ad_id])
        if not ads:
            return {"error": f"unknown ad {ad_id}"}
        return creative.inspect(self.store.root, ads[0], question, start_s, end_s, usage_sink=self.usage)

    # ------------------------------------------------------------------ dispatch
    def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        fn: Callable[..., dict[str, Any]] | None = getattr(self, name, None) if name in TOOL_NAMES else None
        t0 = time.time()
        try:
            if fn is None:
                raise ValueError(f"unknown tool {name}")
            result = fn(**args)
            err = None
        except Exception as e:  # surfaced to the model as an error tool_result
            result, err = {"error": f"{type(e).__name__}: {e}"}, str(e)
        self.trace.append({"tool": name, "args": args, "ms": int((time.time() - t0) * 1000),
                           "error": err, "result_ids": _collect_ids(result)})
        return result


def _collect_ids(obj: Any) -> list[str]:
    """Pull record IDs out of a result so traces show which evidence was retrieved."""
    keys = ("report_id", "delivery_id", "scope_id", "limit_id", "comparison_id", "arm_id",
            "segment_report_id", "ad_id", "source_id", "campaign_id", "case_id")
    list_keys = ("delivery_ids", "scope_ids", "ad_ids")
    found: set[str] = set()

    def walk(o: Any) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k in keys and isinstance(v, str):
                    found.add(v)
                elif k in list_keys and isinstance(v, list):
                    found.update(x for x in v if isinstance(x, str))
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obj)
    return sorted(found)


def _obj(props: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": required or [], "additionalProperties": False}


_ids = {"type": "array", "items": {"type": "string"}}

TOOL_SPECS: list[dict[str, Any]] = [
    {"name": "get_request", "description": "The client request for this case: question, as_of cutoff, budget, objective, success event and the secondary metric limit.",
     "input_schema": _obj({})},
    {"name": "get_campaign_brief", "description": "The campaign brief: goal, audience, qualifying outcome definition, total budget, testing allowance and deadline rules.",
     "input_schema": _obj({})},
    {"name": "list_case_scopes", "description": "Markets/audiences/placements for this case with eligibility and scope spend caps.",
     "input_schema": _obj({})},
    {"name": "list_ads", "description": "Campaign ads (fundable) and peer ads (benchmarks only) with copy, CTA and media type.",
     "input_schema": _obj({"include_peers": {"type": "boolean"}})},
    {"name": "get_ad_limits", "description": "Ad-and-scope spend or capacity limits reported by the cutoff, with whether each is in effect.",
     "input_schema": _obj({})},
    {"name": "query_performance", "description": "Per-delivery delivery stats plus every outcome and secondary-metric snapshot visible at the cutoff, with measurement definitions and pending flags. Filter by scope or ad.",
     "input_schema": _obj({"scope_ids": _ids, "ad_ids": _ids})},
    {"name": "get_ab_tests", "description": "Completed A/B comparisons that touch this case's deliveries: arms, assignment, changed element, what was held fixed.",
     "input_schema": _obj({})},
    {"name": "get_video_segments", "description": "Playback retention and CTA clicks by timestamp range for one video delivery.",
     "input_schema": _obj({"delivery_id": {"type": "string"}}, ["delivery_id"])},
    {"name": "get_peer_benchmarks", "description": "Peer (competitor) ads for this campaign with their deliveries, scopes and reports visible at the cutoff.",
     "input_schema": _obj({})},
    {"name": "compute_metrics", "description": "Calculate spend, outcomes, cost per outcome, net value and the secondary rate with its limit check from the delivery and report IDs you choose. Returns warnings for wrong events, wrong deliveries or post-cutoff reports.",
     "input_schema": _obj({"groups": {"type": "array", "items": _obj({
         "label": {"type": "string"}, "delivery_ids": _ids, "outcome_report_ids": _ids,
         "secondary_report_ids": _ids, "value_per_outcome_usd": {"type": ["number", "null"]}},
         ["label", "delivery_ids", "outcome_report_ids", "secondary_report_ids"])}}, ["groups"])},
    {"name": "check_allocation", "description": "Validate a draft allocation against eligibility, scope caps, ad limits and the budget; returns issues and the unallocated amount.",
     "input_schema": _obj({"allocations": {"type": "array", "items": _obj({
         "ad_id": {"type": "string"}, "scope_id": {"type": "string"}, "allocation_usd": {"type": "number"}},
         ["ad_id", "scope_id", "allocation_usd"])}}, ["allocations"])},
    {"name": "inspect_creative", "description": "Look at an ad's image or video (sampled timestamped frames) with a vision model and answer a specific question. Give start_s/end_s to focus on a video window.",
     "input_schema": _obj({"ad_id": {"type": "string"}, "question": {"type": "string"},
                           "start_s": {"type": ["number", "null"]}, "end_s": {"type": ["number", "null"]}},
                          ["ad_id", "question"])},
]
TOOL_NAMES = {t["name"] for t in TOOL_SPECS}


def to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)
