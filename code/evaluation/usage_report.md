# Token usage and cost

Final run: 500 requests, 746 attempts (an attempt replaced by a rerun still counts), model time 9870.1 min (summed per case when rebuilt from traces). Prices are list USD per million tokens
(input / output / cache read / cache write): gemini-3.1-flash-lite 0/0/0/0, gemini-3.5-flash 0/0/0/0, gemini-3.5-flash-lite 0/0/0/0, gemini-3.6-flash 0/0/0/0, gemini-3.7-flash 0/0/0/0, gemini-3.8-flash 0/0/0/0, gemma-4-26b-a4b-it 0/0/0/0, gemma-4-31b-it 0/0/0/0. Every model above ran on a free tier, so nothing was billed.

| Provider | Model | Calls | Input tokens (uncached) | Cache read | Cache write | Output tokens | Est. cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Google | gemini-3.1-flash-lite | 447 | 2,535,402 | 810,391 | 0 | 637,957 | $0.00 |
| Google | gemini-3.5-flash | 21 | 138,413 | 7,423 | 0 | 37,672 | $0.00 |
| Google | gemini-3.5-flash-lite | 474 | 2,478,163 | 1,159,374 | 0 | 468,934 | $0.00 |
| Google | gemini-3.6-flash | 28 | 159,117 | 22,284 | 0 | 39,604 | $0.00 |
| Google | gemini-3.7-flash | 20 | 79,187 | 6,367 | 0 | 22,444 | $0.00 |
| Google | gemini-3.8-flash | 5 | 45,139 | 10,187 | 0 | 21,766 | $0.00 |
| Google | gemma-4-26b-a4b-it | 829 | 4,103,715 | 1,468,678 | 0 | 2,902,327 | $0.00 |
| Google | gemma-4-31b-it | 823 | 4,668,607 | 803,477 | 0 | 1,697,558 | $0.00 |
| **Total** | | 2647 | 14,207,743 | 4,288,181 | 0 | 5,828,262 | $0.00 |

- Total tokens: 24,324,186; average per request: 48,648
- Model calls per request: 5.3
- Estimated cost per request: $0.0000
- Model calls inside `inspect_creative` (vision) are included in their model's row.
- Attempts stopped by a restart of the run wrote no trace and are not counted; they ran on the same free tier.
- Evaluator LLM judge (not part of the agent run): gemini-3.5-flash-lite: 22 calls, 75,048 input / 29,329 output tokens; gemini-3.1-flash-lite: 8 calls, 28,349 input / 6,246 output tokens
