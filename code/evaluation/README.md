# Evaluator

Grades every case of an `output.csv` run, from evidence retrieval to the recommendation, and writes one verdict per `case_id` to `evaluation/evaluation.md`.

## How it decides

Code re-derives every number from the SQLite files with the `as_of` cutoff, through its own read-only queries (`ground.py`), separate from the agent's tools. An optional LLM judge (`judge.py`) reviews what code can't settle. It uses the agent's shared backend (`agent/llm.py`: Gemini via `GEMINI_API_KEY`, with the same throttle, retries and model fallback), or Claude when no Gemini key is set. Free-tier quota is tight, so it runs only with `--judge-sample N`: every FAIL/REVIEW case first, then an even spread of the rest. It sees the cited records, the code-computed facts and the code results, but never a worked plan.

| Area | Check | By |
|---|---|---|
| Evidence | E0 JSON cells parse; E1 sources cited; **E2 cited IDs exist**; **E3 nothing cited from after as_of**; E4 each funded arm cites its own records; E5 visible completed A/B tests are analyzed | code |
| | E6 brief/request/performance tools called; E7 every cited ID was returned by a tool call; E8 creative inspected before a creative claim; E9 tool errors (from the agent trace) | code |
| Reasoning | R1 each decision metric: spend, qualifying outcomes, primary value, secondary %, pending status, limit and `meets_limit` re-derive from the records; R2 analyzed comparison IDs and arms match `ab_tests`; R3 proposed tests have arms, varied, held fixed, decision rule, and consistent cost/`fits_budget`/`available_for_test_usd`; R4 cited video timestamps fall inside the cited segment | code |
| Decision | **D1 allocations + unallocated = budget**; **D2 funded scopes are eligible scopes of this case**; **D3 only the client's campaign ads**; **D4 scope caps and ad limits**; **D5 funded arms meet the secondary limit**; D6 money goes to the cheapest limit-meeting arm with room (cost_per_outcome) | code |
| Judge (sampled) | evidence_scope, metric_reasoning, creative_claims, test_design, decision_fit, answers_question (1-5, with cited record) | LLM |
| Gold | X1-X3 same arms, amounts and unallocated as the worked plan (sample cases only) | code |

Bold checks are hard: one failure makes the case **FAIL**. Other failures give **REVIEW**; warnings alone give **PASS (warnings)**. A plan field of the wrong type (a list where a number belongs, say) is recorded as a hard `E0_malformed_<group>` failure for that case instead of stopping the run.

## Is the evaluator right? (`meta_eval.py`)

- The 37 worked plans pass every code check: 0 false alarms, and all 270 decision metrics re-derive.
- Nine kinds of planted mistakes (overspending, a wrong unallocated amount, a made-up source, a peer ad, another case's scope, an inflated metric, a flipped limit flag, funding an arm that fails the limit, citing a post-cutoff report) are each caught in every case where they apply. See `dev_runs/meta_eval.md`.

## Run

From the repository root:

```
pip install -r code/requirements.txt
python code/evaluation/meta_eval.py --data dataset
python code/evaluation/main.py --output output.csv --requests dataset/marketing_requests.csv --data dataset --traces code/traces
#   add --judge-sample 20 to run the LLM judge on 20 cases; --gold dataset/sample_output.csv on the sample set
```

The judge follows the agent's provider settings. For the submitted run it used Gemma 4 on the Gemini API free tier (`set -a; . code/gemma_free.env; set +a` first), which returns schema-checked JSON.

Traces: one `<case_id>.json` per case holding the `CaseTools.trace` list. If a case has no trace, the evidence-retrieval checks fail for it.

## Guesses (marked GUESS in the code)
- A primary value with status `projected` is accepted when the request asks for a forecast ("project", "forecast", "per historical"...); its spend and outcomes must still be the reported ones. Elsewhere `projected` is flagged.
- Secondary metric uses the latest settled snapshot per delivery. For the outcome count, any snapshot visible at the cutoff is accepted, and the judge checks whether the chosen one matches the request's counting rule.
- When several ad limits apply, the latest one reported governs.
- net_value = outcomes x (value - incentive) - spend. When the value terms appear only in the question text, the primary value is left to the judge.
