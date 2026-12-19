# Population, exposure and outcomes for every live paper: free dry run

Run on 2026-12-18. Nothing was spent and no model was called: this counts what would be sent and prices it. The extraction is the existing study-design pass (schema study-design-v1, prompt `05cfa3e46af6`), the one already run on 290 live papers: population, design, sample size, follow-up, exposure or intervention, outcome definition, measurement, datasets and more, each value with the sentence it was copied from. Papers already extracted with this prompt are skipped, so only the rest are priced.

## What would be extracted

| Library | Live papers | Already extracted | No text to read | **To extract** | of which full text | Projected | Padded x1.5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| diet-and-mortality | 112 | 89 | 20 | **3** | 0 | ₹3.83 | ₹5.75 |
| ml-fairness | 124 | 0 | 9 | **115** | 54 | ₹262.41 | ₹393.61 |
| nudge-effectiveness | 52 | 46 | 3 | **3** | 0 | ₹3.82 | ₹5.73 |
| social-media-teen-mental-health | 120 | 98 | 19 | **3** | 1 | ₹5.05 | ₹7.57 |
| ego-depletion | 68 | 57 | 11 | **0** | 0 | ₹0.00 | ₹0.00 |
| **All** | 476 | 290 | 62 | **124** | 55 | **₹275.11** | **₹412.66** |

- Not included: **llm-calibration**, the frozen library. Its papers are not in `data/domains`, so no step reads them, and its subject (language-model calibration) has no study populations or exposures to extract. Adding it would need a new step.

## Projected cost (Gemini batch, the same model and pricing as the earlier study-design runs)

- Input: about 2,010,784 tokens. Output: 471,200 tokens (3,800 per paper, measured on the first study-design run: answer plus thinking tokens).
- **Projected: ₹275.11. Padded x1.5 (what each cap is checked against): ₹412.66.**
- Money rule (config/money.json): remaining ₹302.93, minus batches already submitted and not yet billed (₹15.87) = available ₹287.05. **The padded total does NOT fit the available budget: dispatch only the libraries that fit.**

## Dispatch (owner only), one batch per library

```
python -m backend.app.studydesign.run --step library:nudge-effectiveness --cap 6 --pay
python -m backend.app.studydesign.run --step library:diet-and-mortality --cap 6 --pay
python -m backend.app.studydesign.run --step library:social-media-teen-mental-health --cap 8 --pay
# does not fit what is left of the budget (padded ₹393.61 > ₹268.00): python -m backend.app.studydesign.run --step library:ml-fairness --cap 394 --pay
python -m backend.app.api.multi_library_export      # publishes the new fields on paper pages
```

Each command is refused by code if its padded projection exceeds `--cap`, and every paid call is refused past the ledger total plus the cap. One batch per library, submitted once and billed once at collection; re-run the same command to collect a pending batch. Papers already extracted are skipped for free.

## What the extraction does and does not do

- The model copies a value and the exact sentence it came from for each field; a value the paper does not give is "not reported". Nothing is inferred.
- Code checks each quoted sentence against the text the model was given. A quote that is not found is not accepted: the field becomes "not reported" with that reason, shown on the paper page.
- No scoring and no ranking use these fields; the disagreement explainer compares them by rule.
