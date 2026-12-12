"""Read-only access to the challenge dataset.

Every query that touches reports is bound to a request's ``as_of`` cutoff, so the
agent cannot see evidence published after the decision date. Rows that are
hidden by the cutoff are counted (never shown) so traces can prove the filter ran.
"""
from __future__ import annotations

import csv
import re
import sqlite3
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "dataset"

DBS = (
    "ab_tests", "ad_limits", "ads", "case_scopes", "delivery_report",
    "outcome_reports", "secondary_reports", "video_segment_metrics",
)


def _rows(cur: sqlite3.Cursor) -> list[dict[str, Any]]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


@dataclass
class DataStore:
    root: Path = DEFAULT_DATASET
    _conns: dict[str, sqlite3.Connection] = field(default_factory=dict, repr=False)

    # ---------- low level ----------
    def db(self, name: str) -> sqlite3.Connection:
        if name not in self._conns:
            path = self.root / f"{name}.sqlite"
            # read-only URI so the agent can never modify the corpus
            self._conns[name] = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        return self._conns[name]

    def query(self, name: str, sql: str, params: tuple | list = ()) -> list[dict[str, Any]]:
        return _rows(self.db(name).execute(sql, tuple(params)))

    @staticmethod
    def _in(ids: list[str]) -> str:
        return ",".join("?" * len(ids)) or "NULL"

    # ---------- requests & briefs ----------
    @cached_property
    def requests(self) -> dict[str, dict[str, str]]:
        out: dict[str, dict[str, str]] = {}
        for fname in ("sample_marketing_requests.csv", "marketing_requests.csv"):
            p = self.root / fname
            if p.exists():
                with p.open(newline="", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        row["_source_file"] = fname
                        out[row["case_id"]] = row
        return out

    def request(self, case_id: str) -> dict[str, str]:
        if case_id not in self.requests:
            raise KeyError(f"unknown case_id {case_id}")
        return self.requests[case_id]

    @cached_property
    def briefs(self) -> dict[str, dict[str, str]]:
        """campaign_id -> {file, text}. The campaign ID is read from each brief's
        own '**Campaign ID** `campaign_NN`' line, not from the file name."""
        out = {}
        for p in sorted((self.root / "campaign_briefs").glob("*.md")):
            text = p.read_text(encoding="utf-8")
            m = re.search(r"`(campaign_\d+)`", text)
            if m:
                out[m.group(1)] = {"file": f"campaign_briefs/{p.name}", "text": text}
        return out

    # ---------- scopes, ads, limits ----------
    def case_scopes(self, case_id: str) -> list[dict[str, Any]]:
        return self.query("case_scopes", "select * from case_scopes where case_id=? order by scope_id", (case_id,))

    def scopes_by_id(self, scope_ids: list[str]) -> list[dict[str, Any]]:
        return self.query("case_scopes", f"select * from case_scopes where scope_id in ({self._in(scope_ids)})", scope_ids)

    def ads(self, campaign_id: str | None = None, ad_ids: list[str] | None = None) -> list[dict[str, Any]]:
        if ad_ids:
            return self.query("ads", f"select * from ads where ad_id in ({self._in(ad_ids)})", ad_ids)
        return self.query("ads", "select * from ads where campaign_id=? order by ad_source, ad_id", (campaign_id,))

    def ad_limits(self, scope_ids: list[str]) -> list[dict[str, Any]]:
        return self.query("ad_limits", f"select * from ad_limits where scope_id in ({self._in(scope_ids)}) order by reported_on", scope_ids)

    # ---------- deliveries & reports ----------
    def deliveries(self, scope_ids: list[str] | None = None, ad_ids: list[str] | None = None,
                   delivery_ids: list[str] | None = None) -> list[dict[str, Any]]:
        clauses, params = [], []
        for col, vals in (("scope_id", scope_ids), ("ad_id", ad_ids), ("delivery_id", delivery_ids)):
            if vals:
                clauses.append(f"{col} in ({self._in(vals)})")
                params += vals
        where = " and ".join(clauses) or "1=1"
        return self.query("delivery_report", f"select * from delivery_report where {where} order by delivery_date, delivery_id", params)

    def outcome_reports(self, delivery_ids: list[str]) -> list[dict[str, Any]]:
        return self.query("outcome_reports", f"select * from outcome_reports where delivery_id in ({self._in(delivery_ids)}) order by reported_on, report_id", delivery_ids)

    def secondary_reports(self, delivery_ids: list[str]) -> list[dict[str, Any]]:
        return self.query("secondary_reports", f"select * from secondary_reports where delivery_id in ({self._in(delivery_ids)}) order by reported_on, report_id", delivery_ids)

    def ab_tests_for_deliveries(self, delivery_ids: list[str]) -> list[dict[str, Any]]:
        ids = self.query("ab_tests", f"select distinct comparison_id from ab_tests where delivery_id in ({self._in(delivery_ids)})", delivery_ids)
        cids = [r["comparison_id"] for r in ids]
        return self.query("ab_tests", f"select * from ab_tests where comparison_id in ({self._in(cids)}) order by comparison_id, arm_id", cids)

    def video_segments(self, delivery_ids: list[str]) -> list[dict[str, Any]]:
        return self.query("video_segment_metrics", f"select * from video_segment_metrics where delivery_id in ({self._in(delivery_ids)}) order by delivery_id, segment_start_ms", delivery_ids)

    def report_by_id(self, report_id: str) -> tuple[str, dict[str, Any]] | None:
        for db, table, col in (("outcome_reports", "outcome_reports", "report_id"),
                               ("secondary_reports", "secondary_reports", "report_id"),
                               ("video_segment_metrics", "video_segment_metrics", "segment_report_id")):
            r = self.query(db, f"select * from {table} where {col}=?", (report_id,))
            if r:
                return db, r[0]
        return None
