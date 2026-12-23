# Test 3: cheapest setup that matches Gemini (default thinking)

Scored automatically by committed code (`tools/qa/test3.py`) against `docs/test3-preregistration.md`. Prompt `studydesign-hardened-v2` (3547fe1dcdba) for every arm.

## WINNER: **baseline** (no candidate has passed: Haiku failed and the cost-saver has not run (see below))

## haiku_medium vs baseline: **FAIL**

| bar | met | numbers (candidate vs baseline) |
|:--|:--|:--|
| 1_deterministic_errors_within_3pts | NOT met | {"population": {"candidate": 0.05454545454545454, "baseline": 0.0}, "design": {"candidate": 0.0, "baseline": 0.01818181818181818}, "sample_size": {"candidate": 0.18181818181818182, "baseline": 0.14545454545454545}, "follow_up": {"candidate": 0.03636363636363636, "baseline": 0.0}, "exposure_or_intervention": {"candidate": 0.09090909090909091, "baseline": 0.03636363636363636}, "outcome_definition": {"candidate": 0.03636363636363636, "baseline": 0.01818181818181818}, "measurement": {"candidate": 0.01818181818181818, "baseline": 0.03636363636363636}, "datasets": {"candidate": 0.0, "baseline": 0.01818181818181818}, "result_direction": {"candidate": 0.0, "baseline": 0.01818181818181818}, "data_availability": {"candidate": 0.0, "baseline": 0.03636363636363636}, "code_availability": {"candidate": 0.0, "baseline": 0.0}, "preregistration": {"candidate": 0.0, "baseline": 0.0}} |
| 2_invented_numbers_no_higher | NOT met | {"candidate": {"rate": 0.11594202898550725, "bad": 24, "items": 207}, "baseline": {"rate": 0.09036144578313253, "bad": 15, "items": 166}} |
| 3_verdict_accuracy_within_1 | met | {"candidate": "14/23", "baseline": "12/23"} |
| 4_false_genuine_no_higher | met | {"candidate": 6, "baseline": 11} |
| 5_genuine_misses_within_1 | met | {"candidate": 1, "baseline": 0} (n = 7 genuine pairs: a weak check) |
| 6_validity_at_least_95pct | met | {"candidate": {"rate": 0.9924812030075187, "valid": 132, "outputs": 133}, "baseline": {"rate": 1.0, "valid": 133, "outputs": 133}} |
| 7_not_reported_misuse_no_higher | NOT met | {"candidate": {"rate": 0.05454545454545454, "flagged": 36, "slots": 660}, "baseline": {"rate": 0.045454545454545456, "flagged": 30, "slots": 660}} |

## gemini_minimal: not run

Haiku failed, so the cost-saver is next, but it was REFUSED and nothing was submitted for it: test cap: ₹106.04 spent + ₹183.30 projected > ₹200. Pre-registered: to run it, raise the Gemini budget and re-run with --cap/--cap-gemini.

## Test cost

Total ₹106.04 (Gemini ₹91.31, Anthropic ₹14.73). Errored requests: haiku_medium 0, baseline 0

## 5,000-paper extraction cost (4,411 new papers, padded x1.5)

| setup | abstract paper (tokens) | full-text paper (tokens) | standard (30.7% full text) | abstract-only except contested (10.1%) |
|:--|--:|--:|--:|--:|
| haiku_medium | 3,971 in / 1,971 out | 45,964 in / 3,986 out | ₹828 | ₹530 |
| gemini_minimal | not measured | | | |
| baseline (output from production ledger) | 2,231 in / 3,268 out | 32,802 in / 3,268 out | ₹11,653 | ₹9,028 |
