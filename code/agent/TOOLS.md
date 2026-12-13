# Evidence tools (draft v1)

`CaseTools(DataStore(), case_id)` binds every tool to one request and its `as_of` cutoff.
`CaseTools.call(name, args)` runs a tool and appends a trace entry (tool, args, record IDs
returned) for the evaluator. `TOOL_SPECS` holds the JSON schemas to pass to Claude as tools.

| Tool | What it returns |
| --- | --- |
| get_request | The request row (budget, objective, success event, secondary limit) |
| get_campaign_brief | The brief markdown, matched by the campaign ID inside the file |
| list_case_scopes | Scopes for the case with eligibility and scope caps |
| list_ads | Campaign ads (fundable) and peer ads (benchmark only) |
| get_ad_limits | Ad-and-scope limits reported by the cutoff, with `in_effect_at_cutoff` |
| query_performance | Per-delivery stats, all visible outcome and secondary snapshots, pending flags, conflict flag |
| get_ab_tests | Completed comparisons touching the case, arms and their delivery IDs |
| get_video_segments | Retention and CTA clicks by timestamp window for one delivery |
| get_peer_benchmarks | Peer ads with their deliveries, scopes and reports |
| compute_metrics | Calculator over the delivery and report IDs the model picks, with warnings |
| check_allocation | Validates a draft allocation: eligibility, caps, ad limits, budget |
| inspect_creative | Vision-model answer over the image or timestamped video frames |

Design choice: the tools never decide which of several report snapshots is "right"
(for example a signed reconciliation versus a later dashboard export). They show every
snapshot with its `measurement_definition` and leave that judgment to the model, then
`compute_metrics` does the arithmetic so numbers are exact.

## Assumptions to confirm (marked guesses)

1. GUESS: a report, limit or A/B row is visible when `reported_on <= as_of` (inclusive).
   Checked on sample case_01: ad-limit_01 (reported on the as_of date) is used in the worked plan,
   and secondary-report_05 (after as_of) is not.
2. GUESS: a delivery is visible when `delivery_date <= as_of`.
3. GUESS: a snapshot with a null value and a `settles_on` date is `pending`; a null value
   without `settles_on` is `unavailable`.
4. GUESS: an ad limit whose `effective_on` is after `as_of` is not in effect today. When several
   limits exist for one ad and scope, the model reads `reason` to decide which governs.
5. GUESS: net value = outcomes x value per outcome - spend - outcomes x incentive cost.
   Not yet checked against a worked `net_value` sample.
6. Peer ads are found by the client's `campaign_id` in `ads.sqlite` (schema says so); their
   deliveries sit in scopes with a null `case_id`.
7. Video audio is not transcribed yet; only frames are sent to the vision model.
8. The vision call is untested live: this sandbox has no Anthropic credentials. Without
   credentials `inspect_creative` returns metadata and frame timestamps, flagged `vlm_used: false`.

## Test

`python3 code/tests/smoke_tools.py` checks the tools against the numbers in the worked
plan for sample case_01 (cost per order $6/$9/$6/$10, uninstall rates 12%/4%/3.33%/pending,
$15 unallocated) and that a post-cutoff report raises a warning.
