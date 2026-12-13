"""LLM review (optional; runs on a sample of cases to save free-tier quota) of what code cannot settle: whether creative claims follow from
the creative and the comparison, whether a proposed test answers the client's
question (cost, timing), and whether the rationale answers what was asked.

The judge sees the question, the plan, every cited record pulled from the
dataset by code, the code-recomputed arm facts, and the code check results.
It never sees a worked plan, so its verdict on scored cases is not anchored
to an answer.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from checks import R, _sid
from ground import Ground

JUDGE_MODEL = os.environ.get("EVAL_JUDGE_MODEL", "claude-opus-5-5")   # used only when the agent backend is not Gemini
CRITERIA = ["evidence_scope", "metric_reasoning", "creative_claims", "test_design", "decision_fit", "answers_question"]


class Criterion(BaseModel):
    name: str = Field(description="one of: " + ", ".join(CRITERIA))
    score: int = Field(description="1 (wrong) to 5 (fully right); 0 if not applicable to this request")
    evidence: str = Field(description="the record ID, number or quote that justifies the score")


class Judgement(BaseModel):
    criteria: list[Criterion]
    unsupported_statements: list[str] = Field(default_factory=list,
                                              description="plan statements the cited records do not support")
    verdict: str = Field(description="one sentence a reviewer can read on its own")


SYSTEM = """You review one marketing budget plan against the records it cites.
Trust only the records and the code-computed facts given to you. Code has already checked the arithmetic,
budget, eligibility, caps and secondary limit; use those results, do not redo them.
Be strict. Do not reward confident wording."""

RUBRIC = """Score each criterion:
- evidence_scope: the plan uses the right brief, the case's own scopes and records, and only evidence visible at as_of. Where several snapshots of one report exist, it picked the one whose measurement definition matches the request's counting rule.
- metric_reasoning: metrics come from the right records (the success event and secondary metric the request defines); pending or partial results are labelled as such.
- creative_claims: each creative recommendation follows from the cited creative detail and results; an element gets credit only when a comparison isolates it (other elements held fixed). Timestamps, image details or copy lines are cited where they matter.
- test_design: a proposed test compares what the request asks, says what is varied and held fixed, has a decision rule on both primary and secondary metrics, and when the request gives prices or a result date it accounts for both arms' cost, fees, delivery and reporting time. Score 0 if no test was needed or proposed.
- decision_fit: allocations follow the client's objective within budget, eligibility and the secondary limit; unsupported spend is left unallocated.
- answers_question: the rationale answers the specific question asked (ordering, explanation, reconciliation, etc.).
List any statements in the plan that the records do not support."""


def _brief_text(g: Ground, campaign_id: str) -> Optional[str]:
    for f in sorted((g.dir / "campaign_briefs").glob("*.md")):
        t = f.read_text(encoding="utf-8")
        if campaign_id in t:
            return t[:6000]
    return None


def digest(g: Ground, case_id: str, row: dict, p: dict) -> dict:
    req = g.request(case_id)
    cited = {}
    ids = {r.get("source_id") for r in p["evidence_refs_json"] if isinstance(r, dict)}
    ids |= {c.get("source_id") for c in p["creative_recommendations_json"] if isinstance(c, dict)}
    for sid in sorted(i for i in ids if i):
        kind, rec = g.source(sid)
        cited[sid] = rec if kind != "request" else "(the request itself)"
    arms = {}
    for m in p["decision_metrics_json"] + p["allocations_json"]:
        ad, sc = m.get("ad_variant_id"), _sid(m)
        if ad and sc and f"{ad}@{sc}" not in arms and g.ad(ad):
            f = g.arm(case_id, ad, sc)
            arms[f"{ad}@{sc}"] = {"spend": f.spend, "outcome_options": f.outcome_candidates,
                                  "outcome_pending": f.outcome_pending,
                                  "secondary_pct": None if f.sec_rate_pct is None else round(f.sec_rate_pct, 2),
                                  "secondary_pending": f.sec_pending,
                                  "ad_copy": g.ad(ad).get("ad_copy"), "cta": g.ad(ad).get("cta")}
    return {"request": req, "brief": _brief_text(g, req["campaign_id"]), "scopes": g.scopes(case_id),
            "cited_records": cited, "code_computed_arms": arms}


def _agent_backend():
    """The agent's shared backend (code/agent/llm.py): one throttle, retry and
    model-fallback policy for the agent run and the judge. None if not importable."""
    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from agent.llm import get_backend
        return get_backend()
    except Exception:
        return None


class _Usage:
    """Same shape as agent.runner.Usage, so the judge's tokens can go into usage_report.md."""
    def __init__(self):
        self.by_model: dict[str, dict[str, int]] = {}

    def add(self, model: str, u) -> None:
        m = self.by_model.setdefault(model, {"calls": 0, "input": 0, "output": 0})
        m["calls"] += 1
        m["input"] += getattr(u, "input_tokens", 0) or 0
        m["output"] += getattr(u, "output_tokens", 0) or 0


USAGE = _Usage()


def _ask_gemini(be, prompt: str) -> Judgement:
    t = be.types
    cfg = t.GenerateContentConfig(
        system_instruction=SYSTEM,
        response_mime_type="application/json",
        response_json_schema=Judgement.model_json_schema(),
        thinking_config=t.ThinkingConfig(thinking_budget=int(os.environ.get("JUDGE_THINKING_BUDGET", "4096"))),
        max_output_tokens=16384,
    )
    resp, _model = be.generate(prompt, cfg, USAGE)
    return Judgement.model_validate_json(resp.text)


def _ask_claude(prompt: str) -> Judgement:
    import anthropic
    resp = anthropic.Anthropic().beta.messages.parse(
        model=JUDGE_MODEL, max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "high"}, system=SYSTEM,
        messages=[{"role": "user", "content": prompt}], output_format=Judgement,
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("judge refused")
    USAGE.add(JUDGE_MODEL, resp.usage)
    return resp.parsed_output


def judge(g: Ground, case_id: str, row: dict, p: dict, code_results: list[R]) -> Judgement:
    payload = {"digest": digest(g, case_id, row, p),
               "plan": {k: row.get(k) for k in row},
               "code_checks": [{"check": r.check, "status": r.status, "detail": r.detail} for r in code_results]}
    prompt = RUBRIC + "\n\n" + json.dumps(payload, default=str)
    be = _agent_backend()
    if be is not None and getattr(be, "name", "") == "gemini":
        return _ask_gemini(be, prompt)
    return _ask_claude(prompt)




def to_results(j: Judgement) -> list[R]:
    out = []
    for c in j.criteria:
        if c.score == 0:
            out.append(R(f"J_{c.name}", "skip", "not applicable"))
            continue
        out.append(R(f"J_{c.name}", "pass" if c.score >= 4 else ("warn" if c.score == 3 else "fail"),
                     f"{c.score}/5: {c.evidence[:200]}", {"score": c.score}))
    if j.unsupported_statements:
        out.append(R("J_unsupported_statements", "warn", "; ".join(s[:120] for s in j.unsupported_statements[:5])))
    out.append(R("J_verdict", "skip", j.verdict))
    return out
