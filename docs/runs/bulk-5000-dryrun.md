# Bulk grow to 5,000 papers: free dry run (2026-12-20)

Config `config/bulk_grow.json`: **claude-haiku-5-5, medium effort** (owner override on cost grounds; test 3 FAILED, `docs/runs/test3-verdict.md`), the validation gate on, mode **abstract-only except papers in disagreements**. Gemini 3.6 Flash is the fallback. Per-paper tokens and cost are test 3's measured Haiku-medium values; padded x1.5; ₹84/$. Supply = OpenAlex works matching each library's seed or supply filter (before the library's on-scope rubric, so an upper bound).

| library | now | new | after | OpenAlex supply | runs now | tokens in / out | Haiku $ (padded) | Gemini $ (padded) | est. withheld claims |
|:--|--:|--:|--:|--:|:--|--:|--:|--:|--:|
| diet-and-mortality | 112 | 300 | 412 | 8883 | yes | 1,191,300 / 591,300 | 0.31 | 5.56 | 6 |
| ego-depletion | 68 | 335 | 403 | 11027 | yes | 1,330,285 / 660,285 | 0.35 | 6.21 | 6 |
| social-media-teen-mental-health | 120 | 328 | 448 | 10551 | yes | 1,302,488 / 646,488 | 0.34 | 6.08 | 6 |
| nudge-effectiveness | 52 | 209 | 261 | 4303 | yes | 829,939 / 411,939 | 0.22 | 3.87 | 4 |
| ml-fairness | 124 | 101 | 225 | 2284 | yes | 401,071 / 199,071 | 0.10 | 1.87 | 2 |
| stereotype-threat | 0 | 499 | 499 | 3928 | no: build + blind self-audit first | 1,981,529 / 983,529 | 0.52 | 9.25 | 9 |
| growth-mindset | 0 | 616 | 616 | 9770 | no: build + blind self-audit first | 2,446,136 / 1,214,136 | 0.64 | 11.41 | 11 |
| moderate-drinking-health | 0 | 533 | 533 | 5349 | no: build + blind self-audit first | 2,116,543 / 1,050,543 | 0.55 | 9.88 | 10 |
| ultra-processed-foods-health | 0 | 614 | 614 | 9650 | no: build + blind self-audit first | 2,438,194 / 1,210,194 | 0.64 | 11.38 | 11 |
| remote-work-productivity | 0 | 876 | 876 | 32484 | no: build + blind self-audit first | 3,478,596 / 1,726,596 | 0.91 | 16.23 | 16 |
| **total** | 476 (+113 frozen) | 4411 | 5000 | | | | **4.57 (₹383)** | 81.74 | 82 |

**This run (the 5 built libraries): 1,273 new papers, ₹111 padded of the ₹600 extraction cap.** The 5 new libraries' 3,138 papers (at least 300 each) are reserved: a new library takes papers only after it is built and passes the blind self-audit (80% agreement, `docs/findings/domain-selection-2026-10-09.md`). Their extraction then costs about ₹273 more (padded).

## What the numbers assume

- Every new paper is read from its abstract: new papers are in no disagreement yet. A full-text paper costs $0.00329 vs $0.00069 (unpadded); papers that enter a disagreement are re-read from full text in a later stage.
- Withheld values: the gate withheld 0.3% of claims on test 3's Haiku-medium outputs (1 of 377, 54 papers); estimate at ~7 claims per paper. Every withheld value is logged in `data/domains/<slug>/withheld.jsonl` and shown as "not verified".
- Extraction only. Study design (prompt v3, `studydesign-v3`) is a separate later stage with its own dry run and cap (`tools/grow/bulk_studydesign.py`); until then new papers' study-design fields show "not yet extracted". The paid disagreement check is also separate (`tools/grow/bulk_pairs.py --dry-run`).
- Availability: a library whose search tiers run dry ends `exhausted` and the shortfall is reported.

## Money rules today

- Haiku: Anthropic remaining per the money rule $9.50; this run's padded projection $1.32. The run refuses anything over the ₹600 cap.

## Run time (estimate)

- Retrieval (abstract-only, no full-text fetch): ~0.4 h at about 1.2 s per kept paper; cached and resumable.
- Batches: Anthropic usually under 1 h each (up to 24 h).
- Collect, gate, validate: minutes per library. Publishing and the grow e2e are a later session.
- Build: a measured 6,000-paper synthetic build took 98 s (`docs/runs/bulk-6000-dryrun.md`).

## Labels

New items are Machine-generated / Pending review; new disagreements are not featured until audited.
