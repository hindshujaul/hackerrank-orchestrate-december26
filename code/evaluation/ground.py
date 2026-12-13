"""Independent read-only view of the dataset, used to re-derive every number a
plan reports. Deliberately separate from the agent's own tools, so a bug in
the agent's tools does not also hide in its grader.

Cutoff rules (same as the problem statement): a record counts only if it was
reported (or delivered) on or before the request's as_of date.
"""
from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

TABLES = {
    "ab_tests": "ab_tests", "ad_limits": "ad_limits", "ads": "ads", "case_scopes": "case_scopes",
    "delivery_report": "delivery_report", "outcome_reports": "outcome_reports",
    "secondary_reports": "secondary_reports", "video_segment_metrics": "video_segment_metrics",
}

# Source ID prefix -> (db, table, id column, date column used for the cutoff)
SOURCE_KINDS = {
    "outcome-report": ("outcome_reports", "report_id", "reported_on"),
    "secondary-report": ("secondary_reports", "report_id", "reported_on"),
    "ab-test": ("ab_tests", "comparison_id", "reported_on"),
    "ad-limit": ("ad_limits", "limit_id", "reported_on"),
    "video-segment": ("video_segment_metrics", "segment_report_id", "reported_on"),
    "delivery": ("delivery_report", "delivery_id", "delivery_date"),
    "scope": ("case_scopes", "scope_id", None),
    "ad": ("ads", "ad_id", None),
}


def _f(x: Any) -> Optional[float]:
    try:
        return None if x is None or x == "" else float(x)
    except ValueError:
        return None


@dataclass
class ArmFacts:
    """Everything a plan could say about one (ad, scope) at the cutoff."""
    ad_id: str
    scope_id: str
    delivery_ids: list[str]
    spend: float
    outcome_candidates: list[float]      # one per visible snapshot combination
    outcome_pending: bool
    sec_num: Optional[float]
    sec_den: Optional[float]
    sec_pending: bool
    sec_report_ids: list[str]
    outcome_report_ids: list[str]

    @property
    def sec_rate_pct(self) -> Optional[float]:
        if self.sec_num is None or not self.sec_den:
            return None
        return 100 * self.sec_num / self.sec_den


class Ground:
    def __init__(self, data_dir: Path, requests_csv: Path):
        self.dir = Path(data_dir)
        self.requests = {r["case_id"]: r for r in csv.DictReader(open(requests_csv, encoding="utf-8"))}

    @lru_cache(maxsize=None)
    def _db(self, name: str) -> sqlite3.Connection:
        c = sqlite3.connect(f"file:{self.dir / (name + '.sqlite')}?mode=ro", uri=True, check_same_thread=False)
        c.row_factory = sqlite3.Row
        return c

    def q(self, name: str, sql: str, params: tuple = ()) -> list[dict]:
        return [dict(r) for r in self._db(name).execute(sql, params)]

    # ------------------------------------------------------------ lookups
    def request(self, case_id: str) -> dict:
        return self.requests[case_id]

    def scopes(self, case_id: str) -> dict[str, dict]:
        return {r["scope_id"]: r for r in self.q("case_scopes", "select * from case_scopes where case_id=?", (case_id,))}

    def ad(self, ad_id: str) -> Optional[dict]:
        r = self.q("ads", "select * from ads where ad_id=?", (ad_id,))
        return r[0] if r else None

    def ad_limits(self, scope_id: str, ad_id: str, as_of: str) -> list[dict]:
        return self.q("ad_limits", "select * from ad_limits where scope_id=? and ad_id=? and reported_on<=?",
                      (scope_id, ad_id, as_of))

    def ab_tests_for_case(self, case_id: str, as_of: str) -> dict[str, list[dict]]:
        scope_ids = list(self.scopes(case_id))
        if not scope_ids:
            return {}
        ph = ",".join("?" * len(scope_ids))
        dels = [r["delivery_id"] for r in self.q("delivery_report", f"select delivery_id from delivery_report where scope_id in ({ph})", tuple(scope_ids))]
        if not dels:
            return {}
        ph = ",".join("?" * len(dels))
        out: dict[str, list[dict]] = {}
        for r in self.q("ab_tests", f"select * from ab_tests where delivery_id in ({ph}) and reported_on<=?", (*dels, as_of)):
            out.setdefault(r["comparison_id"], []).append(r)
        return out

    def source(self, source_id: str) -> tuple[str, Optional[dict]]:
        """Resolve any cited ID. Returns (kind, row or None). Request IDs (case_*) resolve to the request."""
        if source_id in self.requests:
            return "request", self.requests[source_id]
        if source_id.endswith(".md"):   # the agent cites a brief by its file path
            f = self.dir / "campaign_briefs" / Path(source_id).name
            return ("brief", {"path": source_id, "text": f.read_text(encoding="utf-8")[:2000]}) if f.exists() else ("unknown", None)
        kind = source_id.rsplit("_", 1)[0]
        spec = SOURCE_KINDS.get(kind)
        if not spec:
            return "unknown", None
        db, col, _ = spec
        rows = self.q(db, f"select * from {db} where {col}=?", (source_id,))
        return kind, (rows[0] if rows else None)

    def source_date(self, kind: str, row: dict) -> Optional[str]:
        spec = SOURCE_KINDS.get(kind)
        return row.get(spec[2]) if spec and spec[2] else None

    # ------------------------------------------------------------ metrics
    def arm(self, case_id: str, ad_id: str, scope_id: str) -> ArmFacts:
        req = self.request(case_id)
        as_of, event, metric = req["as_of"], req["success_event"], req["secondary_metric"]
        dels = self.q("delivery_report", "select * from delivery_report where ad_id=? and scope_id=? and delivery_date<=?",
                      (ad_id, scope_id, as_of))
        ids = [d["delivery_id"] for d in dels]
        spend = sum(d["spend_usd"] for d in dels)
        per_delivery: list[list[float]] = []
        pending, o_ids = False, []
        s_num = s_den = None
        s_pending, s_ids = False, []
        for d in ids:
            snaps = self.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=? and reported_on<=? order by reported_on",
                           (d, event, as_of))
            o_ids += [s["report_id"] for s in snaps]
            vals = [float(s["count"]) for s in snaps if s["count"] is not None]
            if snaps and not vals:
                pending = True
            per_delivery.append(vals or [0.0])
            sec = self.q("secondary_reports", "select * from secondary_reports where delivery_id=? and metric=? and reported_on<=? order by reported_on",
                         (d, metric, as_of))
            s_ids += [s["report_id"] for s in sec]
            settled = [s for s in sec if s["numerator"] is not None]
            if sec and not settled:
                s_pending = True
            if settled:
                last = settled[-1]   # GUESS: latest settled snapshot; judge reviews snapshot choice
                s_num = (s_num or 0) + last["numerator"]
                s_den = (s_den or 0) + last["denominator"]
        # Every way of choosing one snapshot per delivery (small in practice).
        cands = [0.0]
        for vals in per_delivery:
            cands = [c + v for c in cands for v in set(vals)][:64]
        return ArmFacts(ad_id, scope_id, ids, spend, sorted(set(cands)), pending,
                        s_num, s_den, s_pending, s_ids, o_ids)

    def primary_candidates(self, case_id: str, facts: ArmFacts) -> list[float]:
        """Every value the primary metric could legitimately take for this arm."""
        req = self.request(case_id)
        obj = req["objective"]
        val, inc = _f(req.get("outcome_value_usd")), _f(req.get("incentive_cost_usd")) or 0.0
        out = []
        for n in facts.outcome_candidates:
            if obj == "cost_per_outcome":
                if n:
                    out.append(facts.spend / n)
            elif obj == "max_confirmed_outcomes":
                out.append(n)
            elif obj == "net_value" and val is not None:
                out.append(n * (val - inc) - facts.spend)   # GUESS, same as the agent's tool
        return out
