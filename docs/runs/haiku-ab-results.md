# Haiku A/B — results

Scored by `tools/qa/haiku_ab.py` against `docs/haiku-ab-preregistration.md`.

| check | points worse than Gemini | pass |
|:--|--:|:--|
| A valid-output (≤5 pts worse) | 92.9 | NO |
| B valid-output (≤5 pts worse) | 100.0 | NO |
| C valid-output (≤5 pts worse) | 0.0 | yes |
| B not-reported accuracy (≤5 pts worse) | None | NO |
| C audited balanced accuracy (≤5 pts worse; original rule) | -6.5 | yes |
| B faithfulness (no worse) | None | NO |
| A invented numbers (no worse) | 0.0 | yes |
| B invented values (no worse) | None | NO |

**No verdict.** These are the original pre-registered metrics, reported only; amendment 1 (2026-12-20) sets the verdict rule (items 2, 3, 6) and no verdict is given before the owner's blind ratings.

```json
{
 "A": {
  "papers": 113,
  "valid_haiku": 8,
  "valid_rate_haiku": 0.07079646017699115,
  "valid_rate_gemini": 1.0,
  "field_agreement": 0.309375,
  "claim_type_agreement": 0.5714285714285714,
  "invented_number_rate_haiku": 0.0,
  "invented_number_rate_gemini": 0.0,
  "claims_with_numbers": {
   "haiku": 4,
   "gemini": 5
  }
 },
 "B": {
  "papers": 57,
  "valid_rate_haiku": 0.0,
  "valid_rate_gemini": 1.0,
  "faithfulness_haiku": null,
  "faithfulness_gemini": null,
  "invented_value_rate_haiku": null,
  "invented_value_rate_gemini": null,
  "not_reported_accuracy_haiku": null,
  "not_reported_accuracy_gemini": null,
  "status_agreement": null,
  "value_agreement_when_both_report": null
 },
 "C": {
  "pairs": 23,
  "valid_rate_haiku": 1.0,
  "valid_rate_gemini": 1.0,
  "haiku": {
   "genuine": [
    6,
    7
   ],
   "artifact": [
    3,
    11
   ],
   "duplicate": [
    3,
    5
   ]
  },
  "gemini": {
   "genuine": [
    7,
    7
   ],
   "artifact": [
    0,
    11
   ],
   "duplicate": [
    5,
    5
   ]
  },
  "balanced_accuracy_haiku": 0.5649350649350648,
  "balanced_accuracy_gemini": 0.5
 }
}
```

Limits: some audits were done by AI (set C; follow-up labels); Gemini outputs are a reference, not truth; small n.
