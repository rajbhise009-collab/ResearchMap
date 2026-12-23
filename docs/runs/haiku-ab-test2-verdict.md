# Haiku 5.5 vs Gemini 3.6 Flash, test 2: **FAIL**

Scored automatically by committed code (`tools/qa/haiku_ab_test2.py`) against `docs/haiku-ab-test2-preregistration.md`. Not blind to test 1 (stated there). Gemini's set A is its stored extractions (pre-registered deviation).

| bar | met | numbers |
|:--|:--|:--|
| 1_deterministic_errors_within_3pts | NOT met | design H 36.8% vs G 1.8%; exposure_or_intervention H 10.5% vs G 0.0%; measurement H 5.3% vs G 0.0%; population H 7.0% vs G 3.5% (4 largest gaps) |
| 2_invented_numbers_no_higher | met | haiku: rate: 4.4%, bad: 15, items: 341, gemini: rate: 5.9%, bad: 17, items: 290 |
| 3_verdict_accuracy_within_1 | NOT met | haiku: 12/23, gemini: 14/23 |
| 4_false_genuine_no_higher | met | haiku: 8, gemini: 9 |
| 5_genuine_misses_within_1 | met | haiku: 1, gemini: 0 — n = 7 genuine pairs: a weak check |
| 6_validity_at_least_95pct | met | haiku: rate: 98.4%, valid: 190, outputs: 193, gemini: rate: 100.0%, valid: 193, outputs: 193 |
| 7_not_reported_misuse_no_higher | met | haiku: rate: 4.4%, flagged: 30, slots: 684, gemini: rate: 5.1%, flagged: 35, slots: 684 |

Total test-2 cost: $0.8967 (₹75.32): Haiku $0.2027, Gemini $0.6937. Errored requests: Haiku 0, Gemini 0.

Blind sheet (optional cross-check, does not change the verdict): `docs/runs/haiku-ab-test2-blind-rating.md`.
