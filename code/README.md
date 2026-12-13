# Campaign budget agent: HackerRank Orchestrate, December 2026

For each marketing request, an LLM agent gathers evidence through case-bound tools. It then compares ads and placements on the client's objective and secondary limit, and writes one `output.csv` row: allocations, decision metrics, creative recommendations, comparisons, evidence references and a rationale. Code takes care of arithmetic and hard limits, and the model takes care of judgment.

## Setup

```bash
pip install -r code/requirements.txt          # google-genai, anthropic, requests
# ffmpeg/ffprobe on PATH (video frame sampling for creative inspection)
```

Set the key for one model provider as an environment variable. The first key found wins, and `AGENT_PROVIDER` / `AGENT_MODEL` override the choice:

| Variable | Provider (default model) | Notes |
| --- | --- | --- |
| `MISTRAL_API_KEY` | Mistral (`mistral-medium-latest`) | Free Experiment plan: 1 request/s, 500k tokens/min; paced by `MISTRAL_RPM` (default 55) |
| `OPENAI_API_KEY` | OpenAI (`gpt-5-mini`) | Paid |
| `DEEPSEEK_API_KEY` | DeepSeek (`deepseek-flash`) | Paid, low cost |
| `CEREBRAS_API_KEY` | Cerebras (`qwen-3.8-27b`) | |
| `XAI_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY` | xAI Grok, OpenRouter, Groq | OpenAI-compatible |
| `GEMINI_API_KEY` | Google Gemini / Gemma 4 | Also used for creative inspection (video with audio). Free tier: see `gemma_free.env` and the run below |
| `ANTHROPIC_API_KEY` | Claude | |

## Reproduce `output.csv`

From the repository root, with `dataset/` from the kickoff pack:

```bash
python code/main.py --workers 8
```

To run several providers side by side, give each a share of the workers: `--lanes "mistral:4,gemini:6"`. The cases are split evenly, a lane that finishes its share takes cases from the others, and a case that fails in one lane is retried once in another.

The submitted `output.csv` was produced on the Gemini API free tier with one key:

```bash
set -a; . code/gemma_free.env; set +a
python code/main.py --lanes "gemini:14,geminiflash:8" --resume
```

The `gemini` lane runs Gemma 4 (`gemma-4-31b-it`, `gemma-4-26b-a4b-it`: no daily cap, 16k input tokens a minute per model). The `geminiflash` lane runs the Gemini flash models while their small daily quota lasts (about 20 requests a day each), then `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite`. Each model is paced to its own per-minute limits. A lane whose models are all out of daily quota hands its cases to the other lane and resumes after the midnight-Pacific reset. Each case's trace records which model planned it.

Rows planned before the final version of the plan checks were then run again with the final code: `--resume --redo @<file of case_ids>` (rows the evaluator flagged first, then the oldest). A rerun replaces a row only when it completes, so every row in `output.csv` is one complete agent run. The replaced attempt's trace stays in `code/traces/superseded/` and its tokens stay in the usage report.

This writes `output.csv` at the repository root, one trace per case under `code/traces/`, and the token and cost report to `code/evaluation/usage_report.md`. Add `--resume` to continue an interrupted run, since rows are checkpointed after every case. The usage report is rebuilt from the per-case traces, so it covers the whole CSV even across resumed runs, and attempts replaced by `--redo` reruns (kept in `code/traces/superseded/`) still count. `python code/main.py --usage-only` rebuilds it without calling a model; it also adds the evaluator judge's tokens when `code/evaluation/judge_usage.json` exists.

Evaluate the run:

```bash
python code/evaluation/main.py --output output.csv --requests dataset/marketing_requests.csv \
    --data dataset --traces code/traces --judge-sample 30
```

Development loop on the 37 worked samples:

```bash
python code/main.py --requests dataset/sample_marketing_requests.csv --out runs/sample_output.csv --traces runs/sample_traces
python code/evaluation/compare_samples.py runs/sample_output.csv dataset/sample_output.csv
python code/evaluation/main.py --output runs/sample_output.csv --requests dataset/sample_marketing_requests.csv \
    --data dataset --traces runs/sample_traces --gold dataset/sample_output.csv
```

## How the agent works

1. **Evidence tools** (`agent/tools.py`, listed in `agent/TOOLS.md`). Every tool is bound to one `case_id` and its `as_of` cutoff, so records reported after the cutoff are never shown. The tools show every report snapshot with its measurement definition and status (confirmed or pending), and they never pick a "right" one. `compute_metrics` does the arithmetic over the record IDs the model chooses. `check_allocation` checks eligibility, scope caps, ad limits in effect and the budget. `inspect_creative` sends the image, or the video with audio clipped to a time window, to a vision model. Gemini reads the video natively; Gemma gets timestamped frames from ffmpeg.
2. **Planner loop** (`agent/runner.py`). The core evidence (request, brief, scopes, ads, ad limits, performance, completed A/B tests) is prefetched through the same traced tools. The model then calls more tools in one batched turn (metrics, video segments, peer benchmarks, creative inspection) and ends with `submit_plan`, whose fields are the output columns.
3. **Validation and repair**. `validate_plan` rejects a plan that overspends, funds an ineligible or other-case scope, funds a peer ad, breaks a cap or ad limit, funds an arm without a confirmed pass on the secondary limit, or cites an ID no tool returned. It also rejects reporting mistakes: a decision metric whose spend or qualifying outcomes differ from the arm's visible reports, or whose primary value doesn't follow from them for the objective (unless the request asks for a forecast, which goes in `primary` with status `projected`), an "analyzed" comparison that isn't a completed A/B test, a proposed test without arms, varied and fixed elements and a decision rule, and a creative timestamp or detail given without inspecting the creative. On the 37 worked plans these checks raise no false alarms. The problems go back to the model for up to two repairs. After that, code drops the offending funded rows and leaves that money unallocated. `unallocated_budget_usd` is always recomputed in code.
4. **Lean prompts** (`AGENT_LEAN=1`). Null fields are dropped, performance tables are rendered as key=value lines, and prefetched tools are left out of the tool list. That cuts the first call from about 14k to 6-10k tokens, which matters on free tiers that cap input tokens per minute.

### How comparisons are used

Completed A/B tests visible by the cutoff come with their arms and delivery IDs. The model computes each arm's primary and secondary results with `compute_metrics`, reports them under `comparisons_json` with status `analyzed`, and gives a creative element credit only when the test holds audience, placement and offer fixed. When the variants differ in several ways, the result is used to compare the full ads. Pending results never displace confirmed ones. Instead, the plan says what result would change it. Proposed tests list their arms, what changes, what stays fixed, the cost of both arms, and whether they fit the remaining budget and the decision deadline.

## How the evaluator reviews decisions

See `evaluation/README.md`. Code re-derives every number from the SQLite files through its own queries, separate from the agent's tools. It grades evidence (cited IDs exist, nothing after the cutoff, the right tools were called), reasoning (decision metrics re-derive, comparison arms match, test designs are complete) and the decision (budget sums up, scopes are eligible, only the client's ads, caps and limits respected, funded arms meet the secondary limit). Hard failures make a case FAIL. An optional LLM judge scores what code can't settle and never sees the worked plans. `evaluation/meta_eval.py` checks the evaluator itself: the 37 worked plans pass with zero false alarms, and nine kinds of planted mistakes are caught.

## Results of the submitted run

- `output.csv`: 500 rows. Gemma 4 planned 421 of them, the Gemini flash-lite and flash models 79. Every row is one complete agent run: 175 with the final code, 324 with the code just before the projection fix (that fix only changes requests that ask for a forecast, and the rows it flagged were re-run), and one from earlier code, which passes every code check.
- `evaluation/evaluation.md` (code checks on every row, LLM judge on 30 rows, flagged rows first): PASS 299, PASS with warnings 191, REVIEW 10, FAIL 0. No row overspends, funds an ineligible or other-case scope, breaks a cap or ad limit, or funds an arm that fails the secondary limit.
- The 37 worked samples, run with the final code: on Gemma, which planned 421 of the 500 rows, allocations match the worked answer exactly in 34 of 37 and fund the same ads and placements in 35 of 37 (`evaluation/dev_runs/samples_gemma.md`). On the flash lane, the figures are 27 of 37 and 35 of 37 (`evaluation/dev_runs/samples_flash_lane.md`).
- `evaluation/usage_report.md`: 746 attempts (500 rows plus 246 replaced by reruns), 2,647 model calls, 24.3M tokens, $0 billed (free tier).

## Cost and reproducibility

- Model calls are not deterministic. Reruns can differ in wording and occasionally in a borderline allocation. Code-enforced limits keep every plan within budget, eligibility and the secondary limit regardless.
- Free tiers have rate limits, and `agent/llm.py` paces requests and retries overload errors. A run can also take hours on Gemma's free tier, so use `--resume`.
- `evaluation/usage_report.md` lists calls, tokens and estimated cost per model for the run that produced the submitted `output.csv`.
- No API keys are stored in this package.
