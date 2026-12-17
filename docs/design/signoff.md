# Frontend sign-off — 2026-12-16

Base design: the pre-Survey look (`dbfaa8c`) with every later feature kept. Merged in four pull requests (batch 1; batch 2, #51;
batch 3, #52, the first version of this document; batch 4, a one-line matrix fix plus this revision). Batch 1 and batch 2
passed the gate before merging (batch 2's last commit, a palette keystroke fix, got only tests, smoke, privacy and
click-through before merge). The final tree was then put through the whole gate below again; the numbers here are
from that run. Each merge was live-checked after.

## Screen inventory (33 templates, each checked at 390 and 1440 px, light and dark)

Home · Libraries index · Library (scoped) · Library page · Questions (gaps) · Papers (search) · Evidence matrix ·
Result pages (open question, unaddressed limitation, method transfer shown / set aside, disagreement genuine /
artifact / duplicate / unaudited, retired) · Question record (open question, disagreement, limitation, no longer
listed) · Paper · Retracted paper · Finding · Accuracy · Briefs · Brief · Method · About · Contact · Privacy · Terms ·
404.

## Checklist

| Item | Result |
|---|---|
| Production build | pass |
| Full test suite (`pytest backend/tests`) | 1281 passed, 3 skipped |
| Claims guard (`check-build`, `check`) | pass, 0 failures |
| Frozen sitemap | 749 of 749 URLs resolve |
| Privacy check (search text never leaves the browser) | OK, 17 ways of searching |
| axe, 33 templates × 390/768/1024/1440 × light/dark (264 captures) | 0 violations. Correction: axe had only ever been run at 1440 before 2026-12-17, so the earlier "0 at 390" was not verified. Running it at 390 found `/method/` tables that scroll without keyboard access; fixed (each table is a labelled, focusable scroll region) |
| Console errors | 0 (except the browser's own log line for the 404 template's 404 status) |
| Crawler, every sitemap page | 1143 pages, 1739 internal links, 0 broken |
| Smoke | 41 of 41 |
| Click-through (every button and link on each template once) | 1440, 1024 and 768: 173 buttons, 832 links each, 0 failures; 390: 206 buttons, 830 links, 0 failures (2026-12-17, final tree) |
| Live check after each merge | 14 of 14 |
| Responsive widths | 390, 768, 1024 and 1440: full audit, click-through and axe (2026-12-17). The earlier lighter pass at 1024/768 found the matrix page 6000 px wide (hidden cell words escaping the scroller); fixed |

The audit lists four "issues": all are the 404 template, whose only finding is the browser logging its own 404 status.

## Lighthouse (mobile, simulated slow 4G, median of 3)

"Live" is the measurement of the live site before the rebuild (Vercel, brotli). "Now" is measured locally with gzip,
which is slower than Vercel; the like-for-like comparison is main built and served the same way ("main, local").
Gate per template: not heavier and not slower than its baseline, JS ceiling 160 KB, CLS gate 0.1.

| template | LCP live (s) | LCP main, local (s) | LCP now, local (s) | JS live (KB) | JS now (KB) | CLS live | CLS now | Perf now | A11y now |
|---|---|---|---|---|---|---|---|---|---|
| home | 3.93 | 3.30 | 2.71 | 155.1 | 142.6 | 0 | 0.067 | 95 | 100 |
| library | 3.79 | 3.15 | 2.71 | 158.9 | 150.8 | 0 | 0 | 96 | 100 |
| gaps | 3.33 | 3.92 | 3.16 | 167.8 | 147.4 | 0 | 0 | 93 | 100 |
| papers | 2.39 | 3.31 | 2.91 | 163.8 | 144.1 | 0 | 0 | 93 | 100 |
| about | 3.09 | 2.70 | 2.25 | 148.3 | 109.9 | 0 | 0 | 98 | 100 |
| method | 2.91 | 2.85 | 2.40 | 148.5 | 110.5 | 0 | 0 | 97 | 100 |
| library-page | 4.72 | 3.15 | 2.86 | 155.5 | 144.7 | 0 | 0 | 94 | 100 |
| paper | 3.76 | 3.00 | 2.76 | 162.9 | 144.1 | 0 | 0.041 | 94 | 100 |
| finding | 3.36 | 2.85 | 2.56 | 152.2 | 138.6 | 0 | 0.013 | 95 | 100 |
| questions | 3.25 | 3.15 | 2.71 | 156.2 | 138.3 | 0 | 0 | 95 | 100 |
| accuracy | 3.03 | 2.85 | 2.40 | 149.0 | 109.2 | 0 | 0 | 97 | 100 |
| briefs | 3.24 | 2.70 | 2.25 | 151.2 | 111.5 | 0 | 0 | 98 | 100 |
| matrix | 3.48 | 3.77 | 2.41 | 163.4 | 153.5 | 0 | 0.024 | 97 | 100 |
| record (open question) | 3.31 | 3.00 | 2.71 | 158.4 | 148.2 | 0 | 0 | 95 | 100 |
| record (disagreement) | 3.18 | 3.00 | 2.71 | 158.5 | 148.2 | 0 | 0 | 95 | 100 |

Every template is lighter than live and faster than main served the same way; all are under the 160 KB ceiling and
the 0.1 CLS gate. Accessibility 100 on all 15; performance 93–98. The table is from the final merged tree.

## Not built yet (from the build list)

- **Search and the papers list.** Search results (home box and Quick search) show groups of matches with status (shape
  plus word), paper count, a one-line reason and a link, filter pills for the kind of match, a copy-link button and a
  map of where matches sit; the search text is never in the URL. Not built: authors, source, excerpt and DOI on result
  rows; filters and sort kept in the URL; sort and title search on `/papers/`, which has only a "what we had" filter
  (full text or abstract only) held in the page, not the URL. Loading and error states exist on the papers list; a
  no-results state was not re-checked here.
- **Remaining-pages polish** beyond the templates changed in batches 1 and 2 (records, paper, matrix, home, header,
  footer, shared components) was not done page by page.
- **Titles.** The facts pass found the title "The library — ResearchMap" on more than one template, and
  data-derived result-page and paper titles longer than 75 characters. Not fixed.
- **Structured data (JSON-LD)**: see below.

## Known limitations (stated, not hidden)

- **Targets not yet met everywhere.** JS target 120 KB is met on About, Method, Accuracy and Briefs only; every other
  template sits at 138–153 KB (under the ceiling). LCP target 2.5 s is met on five templates in the local run
  (About, Method, Accuracy, Briefs, Matrix; Vercel's brotli is faster than the local gzip server); the other ten are
  2.56–3.16 s locally. CLS target 0.05:
  home is 0.067 (under the 0.1 gate, over the target).
- **Vercel preview deployments are behind login**, so they cannot be measured; all numbers are from a local server
  serving the built export. Local gzip is slower than Vercel's brotli, so absolute numbers are pessimistic;
  comparisons are like-for-like.
- **Evidence matrix cells** show the study count per finding and the mark with its word. Full-text coverage per cell is
  not part of the matrix data yet, and the page says so.
- **Structured data (JSON-LD)** is not shipped. It needs one inline `<script type="application/ld+json">`, and
  `backend/tests/api/test_hardening.py` allows only the theme script as raw HTML; changing that guard is a backend
  change, outside this frontend-only series. Titles, descriptions, canonicals, OG tags and the sitemap are in place.
  Ready to add once the owner allows that one test line (an escaped-JSON component was built and passed everything else).
- **Analytics** is page views only (Hobby plan); CTA and first-search events were skipped by design.
- **Share cards** (`/og/…`) are still generated in the Survey-era style; the pages around them are the new look.
- **Cobalt-palette preview** was skipped at the owner's request; the old palette ships, all colours are named tokens
  (`docs/design/system.md`).
- **Validation (Phase 6)** is still owed; nothing on the site claims it is done, and the home page says the system is
  not yet validated.

## Key screens

Eight screenshots are kept in `~/ResearchMap-private/signoff/key-screens-2026-12-16/` (home 1440 and 390; question
record 1440 open question and 390 disagreement; paper 1440; evidence matrix 1440 and 390; library 1440 dark).

## Speed and clicks batch (2026-12-17)

Local gate on the final tree: pytest 1281 passed, 3 skipped; smoke 41 of 41; crawler 1143 pages, 0 broken; privacy OK;
claims guard and frozen sitemap pass; Lighthouse (median of 3, against the pre-batch baseline) no template slower;
`tools/qa/prod_clicks.py --gate` on desktop (69 clicks, max INP 152 ms) and phone (64 clicks, max INP 136 ms): 0 dead,
0 errors, 0 chunk 404s. Every built page title is at most 70 characters and unique. Measured production timings are in
`docs/perf/production-audit.md`. Search rows show year, venue, DOI and whether the full text was read; authors and an
excerpt are not in the data the browser loads, so they are not shown (they would have to be invented otherwise).
