# Worked samples, final code, Gemma lane (2026-12-13 09:31Z)

The 37 worked samples (`dataset/sample_marketing_requests.csv`) run with the final code through the `gemini` lane only, which serves the free Gemma 4 models. Models that planned them: gemma-4-31b-it 28, gemma-4-26b-a4b-it 9. Gemma planned 421 of the 500 submitted rows, so these numbers describe most of the run. The flash-lite share is measured in `samples_flash_lane.md`.

Commands (from the repository root, with `code/gemma_free.env` loaded):

```bash
python code/main.py --requests dataset/sample_marketing_requests.csv --out runs/samples_gemma/output.csv \
    --traces runs/samples_gemma/traces --lanes gemini:14
python code/evaluation/compare_samples.py runs/samples_gemma/output.csv dataset/sample_output.csv
python code/evaluation/main.py --output runs/samples_gemma/output.csv --requests dataset/sample_marketing_requests.csv \
    --data dataset --traces runs/samples_gemma/traces --gold dataset/sample_output.csv --no-llm
```

Evaluator verdicts against the worked plans: PASS 20, PASS (warnings) 14, REVIEW 3.

This sample run used 114 model calls and 1.6M tokens, all on the free tier. They are not counted in `evaluation/usage_report.md`, which covers the submitted run only.

## compare_samples.py

cases scored: 37/37
allocation exact match: 34/37   same ads+scopes: 35/37   unallocated within $0.50: 36/37
evidence source recall: 0.52   completed-comparison recall: 1.00

| case | allocation | unallocated | evidence ids | extra/different allocations |
| --- | --- | --- | --- | --- |
| case_01 | yes | yes | 11/13 |  |
| case_02 | yes | yes | 6/26 |  |
| case_03 | yes | yes | 13/25 |  |
| case_04 | no | yes | 8/25 | [(('ad_13', 'scope_69'), 81.0)] |
| case_05 | yes | yes | 7/25 |  |
| case_06 | yes | yes | 19/21 |  |
| case_07 | yes | yes | 19/21 |  |
| case_08 | yes | yes | 9/24 |  |
| case_09 | yes | yes | 16/23 |  |
| case_10 | yes | yes | 5/21 |  |
| case_11 | yes | yes | 6/22 |  |
| case_12 | ads/scopes only | yes | 19/21 | [(('ad_53', 'scope_101'), 36.0), (('ad_53', 'scope_46'), 89.0)] |
| case_13 | yes | yes | 3/21 |  |
| case_14 | yes | yes | 6/26 |  |
| case_15 | yes | yes | 11/21 |  |
| case_16 | yes | yes | 5/23 |  |
| case_17 | yes | yes | 14/27 |  |
| case_18 | yes | yes | 13/21 |  |
| case_19 | yes | yes | 7/21 |  |
| case_20 | yes | yes | 9/25 |  |
| case_21 | yes | yes | 19/21 |  |
| case_22 | yes | yes | 6/23 |  |
| case_23 | yes | yes | 5/25 |  |
| case_24 | yes | yes | 11/22 |  |
| case_25 | yes | yes | 11/20 |  |
| case_26 | yes | yes | 20/23 |  |
| case_27 | yes | yes | 7/21 |  |
| case_28 | no | no | 5/21 |  |
| case_29 | yes | yes | 8/21 |  |
| case_30 | yes | yes | 11/23 |  |
| case_31 | yes | yes | 19/21 |  |
| case_32 | yes | yes | 9/11 |  |
| case_33 | yes | yes | 5/8 |  |
| case_34 | yes | yes | 6/8 |  |
| case_35 | yes | yes | 6/12 |  |
| case_636 | yes | yes | 7/10 |  |
| case_637 | yes | yes | 7/10 |  |
