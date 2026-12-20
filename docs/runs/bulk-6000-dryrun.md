# Bulk grow to 6,000 papers: free dry run (2026-12-20)

No API call, no OpenAlex retrieval. Per-paper cost and tokens are measured values from `data/qa/haiku/cost_5000.json` (941-paper token fit); padded x1.5; ₹84/$. Availability per library is checked only at retrieval: a library whose search tiers run dry reports `exhausted`.

| library | now | new | after | requests | Haiku $ (padded) | Gemini $ (padded) | audit items |
|:--|--:|--:|--:|--:|--:|--:|--:|
| diet-and-mortality | 112 | 1160 | 1272 | 1197 | 2.82 | 36.42 | 166 |
| ml-fairness | 124 | 773 | 897 | 798 | 1.88 | 24.27 | 449 |
| nudge-effectiveness | 52 | 1160 | 1212 | 1197 | 2.82 | 36.42 | 223 |
| social-media-teen-mental-health | 120 | 1159 | 1279 | 1196 | 2.82 | 36.39 | 338 |
| ego-depletion | 68 | 1159 | 1227 | 1196 | 2.82 | 36.39 | 153 |
| **total** | 589 | 5411 | 6000 | 5584 | **13.15 (₹1,104)** | **169.88 (₹14,270)** | 1329 |

Tokens per new paper (extraction, measured): 14,798 in / 3,509 out; full-text share 31%.

**What this leaves out.** Extraction only. With study design and effect sizes added, the earlier full-pipeline projection to 5,000 was Haiku $26.92 and Gemini $429.92 padded (`docs/runs/haiku-cost-5000.md`). New claim pairs for the paid disagreement check are not costed: at about 1 claims per paper and up to 25 topic-blocked pairs per new claim, that is up to ~135,045 pairs (an upper bound; they wait as 'awaiting paid check' and are not featured). Availability per library is unknown until retrieval: the weekly rubric and core scope may not find this many on-scope papers in every library (smaller fields such as ego depletion are the most doubtful); such a library ends `exhausted`.

## Money rules today

- Haiku: `config/money.json` anthropic account total is $5.00 (buffer $0.50). The Haiku projection is $13.15, so the money rule refuses until the owner raises that total.
- Gemini: the lifetime ledger ceiling applies (`spend_gate`): ₹303 left of ₹2,292. The Gemini projection is ₹14,270, so it is refused unless the owner raises the ceiling.

## Build impact (scale check, linear from the current build)

- Papers 589 → 6000 (x10.19); pages 1,149 → ~11,705; build output 219 MB → ~2,236 MB; largest search index 392 KB → ~3,989 KB.
- Build time now: 16 s (warm cache, local); linear ~2.7 min. Vercel Hobby allows 45 min per build: no pre-rendering limit is needed on time.
- Watch: the per-library search index would pass ~2 MB, which every visitor downloads; shard it if it does. Output size and file count against Vercel's deployment limits are unverified; check the first PR's preview build before merging the rest. No pre-rendering limit applied now.

## Run time (estimate)

- Retrieval + full text: ~3.8 h (about 2.5 s per kept paper, cached on resume).
- Batches: Anthropic usually under 1 h, Gemini a few hours; both up to 24 h.
- Collect, validate, regenerate, gates: under 1 h per library.

## Audit workload

New results arrive Machine-generated; new disagreements are Pending review and not featured until audited. 'audit items' scales each library's current results per paper.

## Proposed new contested-field libraries (owner approves; not built)

| proposal | OpenAlex works (exact phrase in title/abstract) | why contested |
|:--|--:|:--|
| Stereotype threat | 3926 | large early effects; replications and meta-analyses disagree |
| Growth mindset interventions | 9760 | national trials vs meta-analyses showing tiny effects |
| Moderate alcohol and health | 2041 | J-curve vs Mendelian randomization |
| Minimum wage and employment | 22077 | decades of opposing estimates |

## Measured: synthetic 6,000-paper build (2026-12-20, `tools/qa/scale_build.py`)

Real paper records copied under new ids to 6,000 papers; results and question pages not multiplied.
Local `next build`: **98 s, OK**; 6,560 HTML pages; **20,545 output files; 1,018 MB**; largest file 4.6 MB.
Vercel Hobby (docs/limits, read 2026-12-20): Git builds have a 45-minute build limit and no output size or
file-count limit (the 15,000-file / 100 MB limits apply to CLI uploads only; 100,000+ files may slow builds).
At several times local build time this fits, so **no pre-rendering limit is applied**. Results and question
pages also grow with new audits (today 118 MB); even multiplied 8x the tree stays well under 100,000 files.
Not deployed: a real preview needs the Vercel CLI logged in or a pushed branch of synthetic data (owner's call).
