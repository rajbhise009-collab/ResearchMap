# Decisions log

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
