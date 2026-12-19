# Haiku 5.5 token fit — does every paper fit?

Counted 2026-12-19 by `tools/qa/token_fit.py` with the free `POST /v1/messages/count_tokens`
on `claude-haiku-5-5`, using exactly the request a paid batch would send (prompt v1.1.0 +
structured-output schema + effort low). Raw rows: `data/qa/haiku/token_counts.jsonl`;
summary: `data/qa/haiku/token_fit_summary.json`. No generation, no spend.

**Premise check.** `/v1/models` reports `max_input_tokens: 1,000,000` for `claude-haiku-5-5`.
100K is **not a request limit**; it is a **price tier**: a request whose prompt is over
100,000 tokens is billed at 5x ($0.25 / $1.25 per MTok batch, against $0.05 / $0.25;
pricing page checked 2026-12-19). "Fits" therefore means "stays in the cheap tier". The
provider holds every request under 90,000 input tokens by chunking long full text.

## Existing papers (941, every library on disk)

| | papers | median | p95 | max | over 100K | requests after 90K chunking | largest request after chunking |
|:--|--:|--:|--:|--:|--:|--:|--:|
| all | 941 | 3,653 | 36,721 | 388,207 | **9** (12 over 90K) | 960 | **86,877** |
| full text | 182 | 27,843 | 92,442 | 388,207 | 9 | 201 | 86,877 |
| abstract | 759 | 3,589 | 4,072 | 12,352 | 0 | 759 | 12,352 |

By library:

| library | papers | median | p95 | max | over 100K | requests | largest after chunking |
|:--|--:|--:|--:|--:|--:|--:|--:|
| deep-rl-reproducibility | 100 | 3,615 | 3,817 | 6,635 | 0 | 100 | 6,635 |
| diet-and-mortality | 112 | 4,003 | 35,507 | 388,207 | 4 | 120 | 84,072 |
| ego-depletion | 68 | 3,548 | 14,370 | 49,148 | 0 | 68 | 49,148 |
| growth-mindset | 52 | 3,597 | 4,013 | 38,036 | 0 | 52 | 38,036 |
| llm-calibration (frozen) | 113 | 18,001 | 47,749 | 187,548 | 2 | 117 | 67,739 |
| microplastics-health | 100 | 3,656 | 3,962 | 4,048 | 0 | 100 | 4,048 |
| minimum-wage | 100 | 3,480 | 3,755 | 4,544 | 0 | 100 | 4,544 |
| ml-fairness | 124 | 3,842 | 83,464 | 258,488 | 3 | 131 | 86,877 |
| nudge-effectiveness | 52 | 3,658 | 34,679 | 48,192 | 0 | 52 | 48,192 |
| social-media-teen-mental-health | 120 | 3,673 | 31,093 | 45,031 | 0 | 120 | 45,031 |

The six live libraries are llm-calibration, diet, ml-fairness, nudges, social media and ego depletion
(589 papers); the other four are on disk but not live.

## Candidates (300 sampled)

Seeded sample (seed 20261219) from the on-disk OpenAlex candidate pools (`records.slim.json`, papers not
yet in a library) across the 9 domain libraries: median **3,599**, p95 4,096, max **4,909**, **0 over 100K**.
These are abstracts only (OpenAlex carries no full text), so they understate any candidate that later
gets full text. For full text, the live libraries' measured mix (31% full text, 1.10 requests per
full-text paper after chunking) is used in the cost projection.

**Proposed new contested-field libraries were not sampled.** OpenAlex needs `OPENALEX_API_KEY`, which was
not in this session's environment. Proposed for the owner to choose from (none built):

1. Video games and aggression
2. Bilingual cognitive advantage (executive function)
3. Stereotype threat
4. Antidepressants vs placebo (health-adjacent)
5. Power posing / embodied cognition
6. Vitamin D supplementation and outcomes (health-adjacent)

Their candidates would be OpenAlex abstracts like the 300 above (abstract prompts sit at 3.5–5K tokens
regardless of field), so the fit answer does not depend on the choice; full-text share would.

## Output size (for cost)

Stored Gemini answers re-counted with Haiku's tokenizer: extraction median 1,513 / p95 3,302 / max 4,185
tokens (n=150); study design median 894 / p95 1,316 (n=60). Haiku's thinking at effort low is not yet
measured; projections pad answers x2 for it.
