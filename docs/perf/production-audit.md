# Production click-and-timing audit — 2026-12-16

Measured on https://www.research-map.com with `tools/qa/prod_clicks.py` (Playwright, Chromium): desktop 1440×900, and
iPhone 13 with 4× CPU slowdown and Fast 3G (1.6 Mbps, 562 ms round trip). Pages: home, a library, a question record,
a paper, search, the matrix, /accuracy/, /briefs/. On each it clicks the nav links, tabs, filters, pills, toggles and
buttons it finds (18 per page on desktop, 10 on the phone, controls first) and records, per click, the time to the
first visible change, the time until the page settles, the longest input-event duration (INP), console and page
errors, and failed requests. A stale-tab test makes every script chunk the page has not yet loaded return 404 (what an
old tab sees after a deploy), and the next page's data likewise, then clicks on.
Vercel Speed Insights field data (real-user INP and LCP) was **not available** from this machine (no Vercel
access); the numbers below are synthetic, from one run per profile.

## Findings, worst first

1. **Every page-to-page click waited about 4 seconds before anything changed.** Desktop: 54 navigations, median
   4.10 s to the new page (first visible change median 4.03 s, worst 4.82 s). Phone: 32 navigations, median 4.06 s.
   Each one logged the page error `Transition was aborted because of timeout in DOM update` (48 on desktop, 31 on the
   phone). Cause: `ClientNav` wrapped every internal link in a View Transition whose update callback waited for the
   new page using `requestAnimationFrame`; while a transition holds the screen, frames are not produced, so the
   callback could only end when the browser's own 4 s limit aborted it. Nothing moved for 4 s, so people clicked again
   ("needs two tries") or concluded the button was dead. It also explains "slow tab switching".
2. **Stale tab, script chunk missing: the click did nothing, for good.** With the next page's script chunk returning
   404, a click on a nav link left the visitor on the same page. No handler reloaded or navigated the plain way.
3. **Search and palette cold starts.** Opening the Quick search palette took 485 ms (desktop) and 711 ms (phone) at
   first use (its code loads on demand); the first search from the home box took 709 ms desktop and 2.5 s on the phone
   (the 100 KB search index arrives on first use).
4. **Slow in-page responses.** "How we know" on a question record 1.9 s on desktop; "Cite" 0.5 s on the phone.
   Two clicks on a record page had INP above 200 ms (232 and 224 ms) on desktop.
5. **Data files were revalidated on every request** (`Cache-Control: public, max-age=0, must-revalidate` on
   `/data/*.json`), so each library data fetch cost a round trip even when nothing had changed.
6. **No feedback inside 100 ms.** Pressed states existed on a few buttons only; links had none; no progress cue
   during navigation; "Check it" with an empty box only moved focus.

Not found: no 404s for script chunks on normal visits, no failed requests, no console errors other than the page
errors in finding 1.

Audit tool notes (so the numbers are read correctly): the tool first flagged 11 and 6 "dead" clicks; after hand
checks, those were its own artifacts (links inside a closed `<details>`, a wrapped link aimed at its middle, an
already-selected pill, smooth-scroll moving the target, and the honest "nothing in this library matches" answer
arriving instead of a result list). The tool was corrected for each. The real dead-feeling clicks were findings 1, 2
and the empty "Check it".

## Changes (this batch)

- `ClientNav`: no View Transition. A click marks the page at once (`html[data-nav="pending"]`: a 3 px progress bar and
  the main area dims on the first frame); Next navigates as usual; after 8 s without arrival the visitor is taken to
  the page the plain way (every page is static HTML).
- `ChunkGuard`: a script or stylesheet of ours that fails to load sends the visitor to the page they clicked, or
  reloads the current one — at most once a minute, so it cannot loop.
- Pressed state (`:active`) on every link, button, tab and summary; "Type a question, then press Check it." on an
  empty search.
- Hover and first touch prefetch the page a link points to; the palette's code is fetched when the pointer reaches
  the Quick search button.
- `/data/*` files: `Cache-Control: public, max-age=300, stale-while-revalidate=3600` (hashed assets are already
  immutable on Vercel).
- Hero library pills no longer use a View Transition either.
- The audit tool itself (`tools/qa/prod_clicks.py --gate`) is the production click-and-timing test; wiring it into
  daily health is a separate PR (a workflow file, outside the frontend-only series).

## After

See the section appended after the merge (production, same tool, same profiles).
