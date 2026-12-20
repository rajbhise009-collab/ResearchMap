# Decisions log

## 2026-12-20 — extraction model for the 5,000-paper expansion: owner override on cost

**Test 3 FAILED and that verdict stands** (`docs/test3-preregistration.md`, `docs/runs/test3-verdict.md`): Claude
Haiku 5.5 at medium effort did not match Gemini 3.6 Flash (default thinking) on 3 of the 7 pre-registered bars —
bar 1, field errors more than 3 points above Gemini on population (5.5% vs 0.0%), sample size (18.2% vs 14.5%),
follow-up (3.6% vs 0.0%) and exposure/intervention (9.1% vs 3.6%); bar 2, invented numbers (11.6% vs 9.0%); bar 7,
"not reported" misuse (5.5% vs 4.5%). Haiku has not passed any of the three tests.

**Owner decision, on cost grounds only:** new papers are extracted by `claude-haiku-5-5` at medium effort, because
5,000 papers cost about ₹828 with it against ₹11,653 with Gemini (padded, test 3's measured tokens). Gemini stays the
fallback. To limit the quality gap, a **validation gate** (`backend/app/quality/gate.py`) runs on every provider's
output before publish: it withholds any value whose quote is not in the paper, whose numbers are not in its quote
(claims: not in the paper text), or that fails a deterministic check; withheld values are marked "not verified" in
data and on pages and logged in `data/domains/<slug>/withheld.jsonl`. Study design moves to prompt v3
(`studydesign-v3`) as its own later stage; until it runs, new papers' study-design fields read "not yet extracted".
Config: `config/bulk_grow.json` (locked by `backend/tests/grow/test_bulk_config.py`).

## 2026-12-18 — second polish pass (unslop)

The owner asked for a final pass over every page with the unslop method (Damir Sokolovsky, CC BY 4.0), desktop first
and curated for phones, keeping every animation they asked for and all information. Extends, does not replace, the
entries below. Recorded in `docs/design/system.md` under "One of each". Choices made here: the dark button and chosen
pills move to the accent (one interactive colour); the "Where next" arrows go (the survey's voice rule); a matrix whose
findings all carry the same unreviewed label says it once above the list; a result's question-record line sits beside
Share under the title instead of above the back link. **Sticky parts now stick**: since 2026-08-01, `overflow-x:
hidden` on `html` and `body` had silently stopped the masthead, side nav, side column and record rail from staying in
view; `overflow-x: clip` keeps the no-sideways-scroll guarantee without that. **The home map works on a phone**: its one-column
grid was widened to about 1,800 px by the library pills' scroll row, so a phone showed 3 of its 66 marks at a huge
zoom; the column can no longer grow past the screen. Map label overlaps on the library map
come from the terrain build's label positions and are left for a build change.

## 2026-12-18 — the plan's shell, landing and remaining screens

The owner asked for everything still missing from the frontend master plan. Reverses two "not built" rows of
`docs/design/plan-vs-live.md`: the three-zone shell (left sidebar, workspace, inspector) and a dashboard (`/overview/`, with
no KPI cards and nothing invented). The landing headline becomes the plan's ("Understand the evidence. Uncover what the
research misses."); the claims-list sentence stays visible under it. Settings stay out (2026-12-16). Analytics events
wait: custom events are a paid Vercel feature, and return-visit counts would need an identifier the privacy page rules out.
Motion keeps the timings the owner approved on 2026-12-17 (large surfaces 420 to 640 ms), not the brief's 280 ms ceiling.

## 2026-12-17 — home map back
- **The home page shows a library's map again** (a section under the hero: the map with its featured open question,
  the key, and library pills that redraw it). The owner asked for it on 2026-12-17 after seeing the preview, which
  updates the 2026-12-16 choice of the pre-Survey home on this one point. Everything else in the 2026-12-16 entry
  stands; the settings screen stays out (it is built on `17ea7e0` and can come back on request).

## 2026-12-16 — frontend rebuild
- **Base look is the pre-Survey design (`dbfaa8c`)**, not the Survey redesign and not the `blend-*` variants. The
  Survey stylesheet is split: its masthead, hero, button and footer-island rules are gone; its record, results, map and
  accuracy rules stay in `records.css`. From `blend-a` only non-visual parts were reused (shared controls, token
  structure, phone and tablet layout fixes).
- **No accounts.** No sign-in, dashboard, workspaces, settings, notifications, pricing or app shell. "Saved research"
  is the existing Watch, stored in this browser.
- **Type.** Headings: Newsreader, chosen over Charter in a side-by-side (same editorial feel, tighter, identical on
  every platform; Charter only ships on Apple systems). Body stays the system serif stack. IDs, DOIs, dates, counts:
  JetBrains Mono. Both self-hosted (latin, variable, OFL licences in `frontend/app/fonts/`); only Newsreader is preloaded.
  Share-card fonts moved to `tools/og/fonts/` (not shipped).
- **Command palette loads on first use** (Cmd/Ctrl+K, "/", the Quick search button, `#palette`), the Watch list loads
  when it scrolls near, and shell links do not prefetch other routes: about 30–40 KB less JavaScript on first load.
- **Lighthouse gate restated** (see `docs/design/system.md`): not heavier or slower than the live baseline per
  template, hard ceilings 160 KB and CLS 0.1; targets 120 KB, 2.5 s, 0.05.
- **Analytics.** Page views only (Vercel Web Analytics, Hobby plan). Custom CTA and first-search events are not
  available on this plan, so they are skipped.
- **Cobalt-palette preview** (plan palette and semantic colours) deferred by the owner.
- **Structured data deferred.** JSON-LD needs raw HTML in one component; the hardening test (backend) allows only the
  theme script, and the frontend-only CI check forbids backend edits. Left for the owner; see `docs/design/signoff.md`.
