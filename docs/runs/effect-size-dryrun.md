# Effect sizes for disagreement papers: free dry run

Run on 2026-12-17. Nothing was spent and no model was called: this counts what would be sent and prices it.

## What would be extracted

- Live disagreement results (every library, whatever the audit verdict; set-aside pages are live too): 44
- Distinct papers in them: 48
- Distinct (paper, claim) items, one model call each: 71
- Already extracted with this prompt: 0
- No readable text (no abstract or full text in the corpus), skipped, listed below: 0
- **Projected calls: 71** (16 diet-and-mortality) (36 ego-depletion) (19 social-media-teen-mental-health)

## Projected cost (Gemini batch, the same model and pricing as the study-design run)

- Input: about 86,646 tokens. Output: 269,800 tokens (3,800 per call, the figure measured for the study-design run: answer plus thinking tokens).
- **Projected: ₹90.45. Padded x1.5 (what the cap is checked against): ₹135.67.**
- Money rule (config/money.json): remaining ₹302.93, minus batches already submitted and not yet billed (₹15.87) = available ₹287.05. The padded projection fits.

## Dispatch (owner only)

```
python -m backend.app.effectsize.run --cap 136 --pay
```

The command is refused by code if the padded projection exceeds `--cap` or the money rule's budget, and every paid call is refused past the ledger total plus the cap. One batch, submitted once and billed once at collection. Re-run it to collect a pending batch. After it, `python -m backend.app.effectsize.publish` writes the pages' data.

## What the extraction does and does not do

- Extracts per item: effect measure, estimate, confidence interval (and its level), standard error, n, direction, each with the exact sentence it came from. A value the paper does not give is "not reported": nothing is inferred, converted or computed.
- Code checks each value: the sentence is in the paper text; the number is in its sentence; the measure is allowed; units are sane; direction agrees with the sign; the interval contains the estimate; n is a positive whole number. A failure is shown as "Not yet verified" with the reason, never dropped.
- No pooled estimate, no meta-analysis, no verdict.
