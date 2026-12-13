# Worked samples, final code, flash lane (2026-12-13 08:10Z)

The 37 worked samples (`dataset/sample_marketing_requests.csv`) run with the final code through the `geminiflash` lane only, while Gemma was busy with the main run. Models that planned them: gemini-3.1-flash-lite 26, gemini-3.5-flash-lite 11. Gemma planned 421 of the 500 submitted rows, so these numbers describe the flash-lite share of the run.

Commands (from the repository root, with `code/gemma_free.env` loaded):

```bash
python code/main.py --requests dataset/sample_marketing_requests.csv --out runs/samples_final/output.csv \
    --traces runs/samples_final/traces --lanes geminiflash:8
python code/evaluation/compare_samples.py runs/samples_final/output.csv dataset/sample_output.csv
python code/evaluation/main.py --output runs/samples_final/output.csv --requests dataset/sample_marketing_requests.csv \
    --data dataset --traces runs/samples_final/traces --gold dataset/sample_output.csv --no-llm
```

Evaluator verdicts against the worked plans: PASS (warnings) 13, REVIEW 12, PASS 12.

This sample run used 122 model calls and 1.6M tokens, all on the free tier. They are not counted in `evaluation/usage_report.md`, which covers the submitted run only.

Most allocation misses fund the right ad and placement but stop below the row's cap (the worked plans fill each funded row to its scope cap, ad limit or the budget left). In the 500 submitted rows, about 5 show that pattern.

## compare_samples.py

cases scored: 37/37
allocation exact match: 27/37   same ads+scopes: 35/37   unallocated within $0.50: 30/37
evidence source recall: 0.25   completed-comparison recall: 1.00

| case | allocation | unallocated | evidence ids | extra/different allocations |
| --- | --- | --- | --- | --- |
| case_01 | yes | yes | 4/13 |  |
| case_02 | yes | yes | 3/26 |  |
| case_03 | yes | yes | 2/25 |  |
| case_04 | yes | yes | 6/25 |  |
| case_05 | yes | yes | 3/25 |  |
| case_06 | yes | yes | 7/21 |  |
| case_07 | ads/scopes only | no | 3/21 | [(('ad_28', 'scope_48'), 73.0)] |
| case_08 | yes | yes | 3/24 |  |
| case_09 | no | yes | 4/23 | [(('ad_38', 'scope_90'), 66.0)] |
| case_10 | yes | yes | 5/21 |  |
| case_11 | yes | yes | 4/22 |  |
| case_12 | ads/scopes only | yes | 5/21 | [(('ad_53', 'scope_101'), 61.0), (('ad_53', 'scope_46'), 64.0)] |
| case_13 | yes | yes | 5/21 |  |
| case_14 | yes | yes | 3/26 |  |
| case_15 | yes | yes | 3/21 |  |
| case_16 | yes | yes | 3/23 |  |
| case_17 | yes | yes | 3/27 |  |
| case_18 | yes | yes | 2/21 |  |
| case_19 | yes | yes | 10/21 |  |
| case_20 | yes | yes | 6/25 |  |
| case_21 | ads/scopes only | yes | 1/21 | [(('ad_92', 'scope_68'), 83.0), (('ad_94', 'scope_08'), 71.0)] |
| case_22 | yes | yes | 2/23 |  |
| case_23 | yes | yes | 9/25 |  |
| case_24 | yes | yes | 7/22 |  |
| case_25 | no | no | 3/20 |  |
| case_26 | yes | yes | 9/23 |  |
| case_27 | ads/scopes only | no | 9/21 | [(('ad_123', 'scope_07'), 52.0), (('ad_124', 'scope_26'), 52.0)] |
| case_28 | yes | yes | 3/21 |  |
| case_29 | ads/scopes only | no | 7/21 | [(('ad_132', 'scope_55'), 36.0)] |
| case_30 | ads/scopes only | no | 1/23 | [(('ad_135', 'scope_71'), 58.0), (('ad_137', 'scope_27'), 55.0)] |
| case_31 | yes | yes | 6/21 |  |
| case_32 | yes | yes | 8/11 |  |
| case_33 | yes | yes | 5/8 |  |
| case_34 | yes | yes | 4/8 |  |
| case_35 | yes | yes | 4/12 |  |
| case_636 | ads/scopes only | no | 3/10 | [(('ad_139', 'scope_327'), 10.0)] |
| case_637 | ads/scopes only | no | 3/10 | [(('ad_139', 'scope_328'), 40.0)] |

