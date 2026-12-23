# Cost to reach 5,000 papers — Haiku 5.5 vs Gemini 3.6 Flash

Free projection by `tools/qa/cost_5000.py` from real Haiku token counts (`data/qa/haiku/token_fit_summary.json`).
Live papers today: **589** in 6 libraries → **4,411 new papers** to reach 5,000. Full-text share 31% (measured on the live libraries); full-text requests per paper after 90K chunking 1.10.

| arm | extraction | population/outcome | effect sizes (upper bound) | total | padded x1.5 | padded ₹ |
|:--|--:|--:|--:|--:|--:|--:|
| haiku batch | $7.13 | $5.53 | $5.29 | $17.95 | $26.92 | ₹2,261 |
| haiku standard | $14.27 | $11.06 | $10.57 | $35.89 | $53.84 | ₹4,523 |
| gemini batch | $92.32 | $97.15 | $97.15 | $286.61 | $429.92 | ₹36,113 |
| gemini standard | $184.64 | $194.29 | $194.29 | $573.22 | $859.84 | ₹72,226 |

Assumptions: Haiku output = stored answers re-counted with Haiku's tokenizer x2 for thinking (a pad, not measured);
Gemini output = pricing.py measured figures incl. thinking; Gemini input = chars/3 (the repo's rule).
Effect sizes are an upper bound (one request per paper). OpenAlex candidates are abstracts; papers that later get
full text cost more, which the measured full-text share covers only on average.
