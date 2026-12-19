# Haiku A/B — free dry run

Generated 2026-12-20 00:17 IST by `tools/qa/haiku_ab.py` (count_tokens only; no generation, no spend).
Pre-registration: `docs/haiku-ab-preregistration.md`.

| set | papers/pairs | requests | input tokens | output tokens (est.) | USD (unpadded) |
|:--|--:|--:|--:|--:|--:|
| A | 113 | 117 | 2,446,565 | 772,668 | $0.3155 |
| B | 57 | 57 | 325,856 | 150,024 | $0.0538 |
| C | 23 | 23 | 13,711 | 6,900 | $0.0024 |

- Largest request: **75,602 input tokens**; requests over 100K: **0** (every request is held under 90,000).
- Papers split into chunks: 3 (openalex:W4281690148, openalex:W4393213364, openalex:W4404534210)
- Output assumption: stored-answer p95 per set ({'A': 3302, 'B': 1316, 'C': 150}) x2 for thinking; Haiku batch prices ${'input': 0.05, 'output': 0.25, 'input_over_100k_prompt': 0.25, 'output_over_100k_prompt': 1.25}.
- **Projected: $0.3717 → padded x1.5 $0.5576 = ₹46.83** against the ₹150 cap: **fits**. Anthropic account remaining (ledger): $4.50.
- **Hard ceiling** (every request uses all 16,000 max_tokens, thinking included; none over 100K): $0.9273 = ₹77.89. The guard checks the larger of this and the padded projection against the cap, so the cap holds however much Haiku thinks.
- Set C: 23 of 23 audited pairs matched uniquely; unmatched (excluded): [].
- Set D (follow-up precision): not measurable — the 40 gold labels were never saved (see pre-registration).

No sample shrink needed.
