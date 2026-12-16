# Frontend sign-off — 2026-12-16

Base design: the pre-Survey look (`dbfaa8c`) with every later feature kept. Merged in batches; each batch passed the
gate below on the exact tree before it was merged, and was live-checked after.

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
| axe, 33 templates × 390/1440 × light/dark (132 captures) | 0 violations |
| Console errors | 0 (except the browser's own log line for the 404 template's 404 status) |
| Crawler, every sitemap page | 1143 pages, 1739 internal links, 0 broken |
| Smoke | 41 of 41 |
| Click-through (every button and link on each template once) | 1440: 172 buttons, 885 links, 0 failures; 390: 205 buttons, 883 links, 0 failures |
| Live check after each merge | 14 of 14 |
| Responsive layouts | 1440, 1024, 768, 390 |

The audit lists four "issues": all are the 404 template, whose only finding is the browser logging its own 404 status.

## Lighthouse (mobile, simulated slow 4G, median of 3)

"Live" is the measurement of the live site before the rebuild (Vercel, brotli). "Now" is measured locally with gzip,
which is slower than Vercel; the like-for-like comparison is main built and served the same way ("main, local").
Gate per template: not heavier and not slower than its baseline, JS ceiling 160 KB, CLS gate 0.1.

| template | LCP live (s) | LCP main, local (s) | LCP now, local (s) | JS live (KB) | JS now (KB) | CLS live | CLS now |
|---|---|---|---|---|---|---|---|
| home | 3.93 | 3.30 | 2.71 | 155.1 | 142.5 | 0 | 0.067 |
| library | 3.79 | 3.15 | 2.60 | 158.9 | 150.7 | 0 | 0 |
| gaps | 3.33 | 3.92 | 3.16 | 167.8 | 147.2 | 0 | 0 |
| papers | 2.39 | 3.31 | 2.86 | 163.8 | 144.0 | 0 | 0 |
| about | 3.09 | 2.70 | 2.26 | 148.3 | 109.8 | 0 | 0 |
| method | 2.91 | 2.85 | 2.40 | 148.5 | 110.4 | 0 | 0 |
| library-page | 4.72 | 3.15 | 2.86 | 155.5 | 144.6 | 0 | 0 |
| paper | 3.76 | 3.00 | 2.75 | 162.9 | 144.0 | 0 | 0.041 |
| finding | 3.36 | 2.85 | 2.56 | 152.2 | 138.5 | 0 | 0.013 |
| questions | 3.25 | 3.15 | 2.71 | 156.2 | 138.2 | 0 | 0 |
| accuracy | 3.03 | 2.85 | 2.40 | 149.0 | 109.1 | 0 | 0 |
| briefs | 3.24 | 2.70 | 2.25 | 151.2 | 111.4 | 0 | 0 |
| matrix | 3.48 | 3.77 | 2.45 | 163.4 | 153.4 | 0 | 0.024 |
| record (open question) | 3.31 | 3.00 | 2.71 | 158.4 | 148.1 | 0 | 0 |
| record (disagreement) | 3.18 | 3.00 | 2.71 | 158.5 | 148.1 | 0 | 0 |

Every template is lighter than live and faster than main served the same way; all are under the 160 KB ceiling and
the 0.1 CLS gate. Accessibility 100 on all 15; performance 93–98.

## Known limitations (stated, not hidden)

- **Targets not yet met everywhere.** JS target 120 KB is met on About, Method, Accuracy and Briefs only; every other
  template sits at 138–153 KB (under the ceiling). LCP target 2.5 s is met on five templates in the local run
  (About, Method, Accuracy, Briefs, Matrix; Vercel's brotli is faster than the local gzip server); the other ten are
  2.56–3.16 s locally. CLS target 0.05:
  home is 0.067 (under the 0.1 gate, over the target).
- **Vercel preview deployments are behind login**, so they cannot be measured; all numbers are from a local server
  serving the built export. Local gzip is slower than Vercel's brotli, so absolute numbers are pessimistic;
  comparisons are like-for-like.
- **Search results** show title, year, source, excerpt, DOI and full-text status where the data has them; author names
  are not in the data for every paper, so they are not shown for those.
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
