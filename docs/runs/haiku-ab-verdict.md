# Haiku 5.5 vs Gemini 3.6 Flash: verdict (amendments 1, 3, 4), 2026-12-20

**Verdict: FAIL.** Pass requires every bar in items 2, 3 and 6 (amendment 1, item 7). Scores are in
`data/qa/haiku/amend1_scores.json`, from the committed scorer (00b36057, e50c9595, 21338263).

| bar | result | numbers |
|:--|:--|:--|
| 6c blind sheet (single AI rater, not human-validated) | not met | Haiku 14/20 correct (bar 16), 6 partly, 0 wrong; Gemini 14/20, 4 partly, 2 wrong. Wrong bar met (0 ≤ 2). Non-correct split: Haiku 3 schema / 3 model; Gemini 3 / 3 |
| 6a deterministic checks, every field | not met | Haiku worse on population 12.3% vs 8.8%, exposure 12.3% vs 5.3%, measurement 21.1% vs 19.3%, code_availability 3.5% vs 1.8%; better or equal on the other 8 fields and on claim numbers |
| 3 verdicts on 23 audited pairs | not met | Both 12/23 correct; Haiku missed 1 of 7 genuine (Gemini 0). By audit: genuine 6 vs 7, artifact 3 vs 0, duplicate 3 vs 5 |
| 2 field agreement ≥ 0.80 | not met | Set B status 0.70–1.00; value agreement 0.00–1.00 (population 0.46, exposure 0.42, outcome 0.37, measurement 0.36, data_availability 0.00) |
| 6b hand labels vs earlier 73% | reported only | **invalid for Haiku**, see below |

**Harness bug (ours) affecting set A.** `strict_schema` stripped the data field `description` along with
the JSON-schema annotation of the same name, so Haiku's enforced format left out evidence descriptions:
109/117 set-A outputs fail validation. The set-A numbers (item 2 set-A fields, 6b, claim-number checks)
measure that bug, not the model. Fixed with a regression test on 2026-12-20. The FAIL does not depend on
set A: bars 3, 6a and 6c fail on sets B and C, which the bug did not touch.

Run cost: $0.1968 (₹16.53) in the Anthropic ledger (first attempt $0.1747, set-B re-run $0.0219, pre-flight).
