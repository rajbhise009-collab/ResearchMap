# Decisions log

## 2027-01-01 — counting nine actions

- **Custom events are on** (`actionEvents`, `frontend/lib/action-events.ts`). The 2026-12-16 entry left them out because of the Hobby plan; the team is
  now on Vercel Pro. Name, kind of page and, for a library, its name: two facts at most, never what was typed or which paper or question. Off again
  before any move to Hobby (docs/OPERATIONS.md).

## 2026-12-26 — email updates, without a script

- **`/updates/` posts straight to Kit, the mailing service.** A plain HTML form: no Kit script, styles or images, so the site still loads nothing
  from other companies beyond page-view counts, and never sees or stores an address. `/privacy/` names Kit. With no form address in
  `frontend/site.config.json` the page shows an email link instead.

## 2026-12-26 — a short sitemap for search engines

- **`/sitemap-main.xml` lists the 520 pages to read first.** On 21 December Google had indexed 153 of 10,160 addresses. The short list holds home, the
  main pages, libraries, briefs, findings and the 475 records counted on the site. Records set aside, less sure, duplicate, not yet checked or no
  longer listed are left out of it; they stay live and in `/sitemap.xml`. Dates come from recorded events only; pages without one carry none.
- **Tested on a production-mode build.** Every other build is noindex on purpose, so an ordinary build could not show that the live one is open.

## 2026-12-25 — launch: fewer disagreements, plainer pages

- **216 to 37 disagreements.** The owner asked for every listed disagreement to be read again and for failures to get a dated status
  change. The rule was strict: a pair stays only if the same question, a comparable group and a comparable measure give findings that cannot both hold.
  Code pulled the passages and checked that every quote is in the paper; Claude (AI, in session, no API) judged. All results: `docs/launch/recheck-2026-12-24/`.
  Remote work and nudges have none left. This is one AI reader checking an AI's earlier work: its error rate has not been measured.
- **The audit file is never rewritten.** `contradiction_audit.json` is append-only. The re-check is its own file, `contradiction_recheck.json`,
  laid over it by code (`contradiction_audit.layer_recheck`); the older verdict stays under `previous`. Deleting the new files restores the old state.
- **AI-written titles** live in `data/titles/display_titles.json`, each tied to the text it was written from by a hash. If the text changes, the old
  title drops out and code's title is used. The weekly run never writes the file.
- **Two study-specific notes stay listed** in language-model reliability (Q63LQSDH, QEM6XERV): that library is frozen and its results are not retired.
- **"Why they may differ" notes are not on the site.** When twelve were read again, one was wrong and one overstated; the other 25 have not been read again.
- **Twelve flagship pairs** for launch, both papers free, eight from psychology: `docs/launch/flagship-12.md`. A person still has to check them.
- **A verb is not an idea in search.** A long question counts as covered only if three documents hold most of its ideas. Words like "increase"
  counted as one, so "does alcohol increase stroke risk" hung on three papers and would have tipped over as the library grew (found in the launch rehearsal).
- **Study design for the 293 papers** needs the owner's paid run (`tools/launch/disagreement_papers.py`, cap $0.95). Until then those rows say "not extracted yet".

## 2026-12-23 — the site speaks for 5,000 papers, and says what is not checked

The owner asked for the growth to 5,000 papers to be put forward and the site made uniform.

- **One total.** The site says 5,023 papers: a paper in two libraries counts once (the libraries' own counts add up to 5,090).
  It is computed (`siteTotals`, `frontend/lib/data.ts`), and wherever it is put forward the page says most were read from their
  abstracts (202 in full text). Each library keeps its own count.
- **"Questions tracked" left the home page.** Most of its records are flagged pairs that did not turn out to be a clear
  disagreement, which by our own rule are not counted. The home page shows open questions (348); the full count of records stays on Questions.
- **A flagged pair without a title of its own is named by its two papers** ("Possible disagreement: … and …", "Less sure: … and …"
  or "Set aside: … and …"),
  by code, on every page (`frontend/lib/pairTitle.ts`). The data still carries the old line; ids, addresses and history are unchanged.
- **Order and maps.** Questions lists what stands first, with disagreements, open questions and recurring limits in turn; then questions a later
  paper took up, less sure pairs, pairs set aside, records that left the lists, and unchecked pairs (none today) last. "Disagreement: less sure"
  is a status word of its own on every page. Pairs that are less sure, set aside or not checked start
  switched off on a library's map, with their count and a "Show" switch; the home map leaves them out and says where they are.
- **A false line corrected.** Six libraries said that no pair "was flagged as conflicting" while 32 to 422 flagged pairs were waiting for a
  check. All 1,981 have since been read by AI; a page still says so whenever flagged pairs are waiting. `site-facts.json` still carries the old note; the page corrects it when it reads the file.

## 2026-12-22 — 5,000 papers, five new libraries, weekly growth on Haiku

- **Bulk run** (`tools/grow/bulk_all.py`, `docs/runs/bulk-all.md`): 5,022 papers read, ₹397.67 of a ₹450 Anthropic cap. New
  papers are read from abstracts by Claude Haiku 5.5 (medium effort) behind the validation gate; study design is not
  extracted yet. Papers added to the existing libraries have had no disagreement check beyond the pairs listed in the
  report; in the new libraries about 14% of candidate pairs (best word overlap first) were checked. Unchecked pairs are
  never counted, and every new disagreement is Pending review.
- **New libraries:** stereotype threat, growth mindset, moderate drinking, ultra-processed foods, remote work. Blind
  self-audits were labelled by AI, 15 papers each: 100%, 87%, 80%, 93%, 80% (bar 80%). After the audits the title rule in
  `backend/app/grow/scope.py` was tightened for four of them.
- **Embeddings:** owner top-up of ₹100 on the Gemini account; `tools/grow/bulk_embed.py`, capped at ₹214.
- **Weekly growth** reads new papers with Haiku (`backend/app/grow/haiku.py`, workflow input `provider`, default
  anthropic; key: the repository secret RESEARCHMAP_ANTHROPIC_KEY): abstracts only, batch mode only, on the Anthropic
  money rule and ledger. Follow-on checks, embeddings and queued builds stay on Gemini. `provider: gemini` goes back.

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

## 2026-12-18 — authors, open access, excerpts and study design on paper records

- **Authors and open-access status come from OpenAlex, free**, into one committed store, `data/openalex_meta.json`
  (`python -m backend.app.corpus.paper_meta fill`). 410 of the 589 live papers came from the local full fetch with no
  network; the other 179 took 22 OpenAlex calls with the API key (the polite-pool mailto was retired on 2026-02-13).
  Sixteen frozen-library ids that OpenAlex had merged into other records were resolved through the single-work
  endpoint (`matched_by: "merged record"`). One paper (a book) has no authors in OpenAlex. The export never fetches:
  CI and the weekly runner read the store; papers a weekly run adds carry `authorships` and `open_access` in their slim
  record (`records.slim()` now keeps `open_access`).
- **Open access is not text read.** `is_oa` says a free copy exists somewhere (OpenAlex); `abstract_only` says what
  ResearchMap read. They are published and shown apart.
- **Excerpt**: the opening of the stored abstract, whole sentences up to 220 characters, else cut at a word with an
  ellipsis. Copied, never rewritten. An abstract that opens with a disclosure or a notice gets no excerpt.
- **Study design on paper pages**: the study-design pass (schema study-design-v1, paid earlier) already holds
  population, design, sample size, follow-up, exposure, outcome and measurement for 290 papers, each value with the
  sentence it was copied from, checked by code. Paper records now carry them (no pipeline bookkeeping); before this,
  the paper page said they were not extracted.
- **Evidence matrix**: each paper says whether it was read in full; each finding counts its papers and how many were
  read in full.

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

## 2026-12-22 — the home page leads with where the gaps come from

The owner asked for the main point of difference (gaps and open questions taken straight from the research papers) to be the
highlight. The headline, the claims-list sentence above it and "See how it works" stay as they were. What changed: the line under
the headline says where the questions come from; the window shows one real open question being traced (it showed a
disagreement; that is still the fallback, and disagreements keep their own row and card); "How it works" explains how a gap
is found; "The product" lists the four kinds of gap, each with a real one and its paper. The three cards that were there
moved down to "Built to be checked".

## 2026-12-22 — one shape for every control, and less on each page

The owner asked for consistent buttons and no information overload. Controls had eight corner sizes; they now come from one scale
(`docs/design/system.md`). Taken off a page because the same thing was already on it: the home page's second list of the four counts
and its small disagreement card, the library page's second list of mark counts and second tagline, three of Overview's six recent
changes and its "Where next" row. Moved one tap away, not removed: the footer's library notes, source descriptions and privacy
text, the home page's evidence-boundaries and living-record cards, and Explore's "Not mapped yet".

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
