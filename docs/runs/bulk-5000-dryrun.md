# Bulk grow to 5,000 papers: free dry run (2026-12-20)

No API call, no OpenAlex retrieval. Per-paper cost and tokens are measured values from `data/qa/haiku/cost_5000.json` (941-paper token fit); padded x1.5; ₹84/$. Availability per library is checked only at retrieval: a library whose search tiers run dry reports `exhausted`.

| library | now | new | after | requests | Haiku $ (padded) | Gemini $ (padded) | audit items |
|:--|--:|--:|--:|--:|--:|--:|--:|
| diet-and-mortality | 112 | 946 | 1058 | 976 | 2.30 | 29.70 | 135 |
| ml-fairness | 124 | 630 | 754 | 650 | 1.53 | 19.78 | 366 |
| nudge-effectiveness | 52 | 945 | 997 | 975 | 2.30 | 29.67 | 182 |
| social-media-teen-mental-health | 120 | 945 | 1065 | 975 | 2.30 | 29.67 | 276 |
| ego-depletion | 68 | 945 | 1013 | 975 | 2.30 | 29.67 | 125 |
| **total** | 589 | 4411 | 5000 | 4551 | **10.72 (₹900)** | **138.48 (₹11,633)** | 1084 |

Tokens per new paper (extraction, measured): 14,798 in / 3,509 out; full-text share 31%. Extraction only; study design and effect sizes are later stages.

## Money rules today

- Haiku: `config/money.json` anthropic account total is $5.00 (buffer $0.50). The Haiku projection is $10.72, so the money rule refuses until the owner raises that total.
- Gemini: the lifetime ledger ceiling applies (`spend_gate`): ₹303 left of ₹2,292. The Gemini projection is ₹11,633, so it is refused unless the owner raises the ceiling.

## Build impact (scale check, linear from the current build)

- Papers 589 → 5000 (x8.49); pages 1,149 → ~9,754; build output 219 MB → ~1,863 MB; largest search index 392 KB → ~3,325 KB.
- Build time now: 16 s (warm cache, local); linear ~2.3 min. Vercel Hobby allows 45 min per build: no pre-rendering limit is needed on time.
- Watch: the per-library search index would pass ~2 MB, which every visitor downloads; shard it if it does. Output size and file count against Vercel's deployment limits are unverified; check the first PR's preview build before merging the rest. No pre-rendering limit applied now.

## Run time (estimate)

- Retrieval + full text: ~3.1 h (about 2.5 s per kept paper, cached on resume).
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
