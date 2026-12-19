# Plan versus live

Sources: `~/ResearchMap-private/design/` (frontend-master-plan.txt, lead-developer-mandate.txt, ResearchMap_design_spec.pdf,
ResearchMap_redesign.pdf) and `docs/design/` (survey-spec.md, audit-2026-12.md, interaction-audit.md, signoff.md, system.md).
Checked against the code on `main` (`b5832f4`, 2026-12-17) and production, then re-checked item by item before batch 3, and updated when batches 4 and 5 went live (2026-12-19)
(the first draft had marked six live items as partly live or missing; they are corrected below). Base look: the pre-Survey design, as the owner
asked; Survey items are built inside it.

Status: **live** (on production), **partly** (some of it live; what is missing is named), **missing** (to build), **not
built** (breaks a standing rule or needs something that does not exist; the reason is given). The "Batch" column says
which pull request builds it; this file is updated as each one merges.

## Screens and views

| # | Item (source) | Status | What is there / what is missing | Batch |
|---|---|---|---|---|
| 1 | Home: headline, one sentence, search box, topic chips, scope line (spec p.11) | live | Pre-Survey headline kept (claims list) | |
| 2 | Home: live terrain map with a featured question and callout, library pills that swap it (spec p.11) | live | Restored 2026-12-17 at the owner's request (`docs/decisions.md`): a home section under the hero; the pills glide and the map cross-fades; the side card follows the chosen library | 3 |
| 3 | Home: what the map marks, four kinds with counts, one specimen (spec p.11) | live | | |
| 4 | Home: built to be checked, three proofs (spec p.11) | live | | |
| 5 | Home: the map is redrawn every week, latest events, Watch bar (spec p.11) | live | | |
| 6 | Home: fields mapped so far as tiles, plus a request tile (spec p.11) | live | "Ask for a field" is a button under the tiles | |
| 7 | Home: headline counts (papers, open questions, disagreements, libraries) | live | Counts roll in once with the odometer (item 45) | 1 |
| 8 | Search results: scope line naming the library searched and the others' match counts (spec p.18) | live | "Searched only the X library. Also in Y (n results)", counted in the browser from each library's own index; a link switches library in place and runs the same words | 3 |
| 9 | Search results: filter pills with counts, grouped by kind, set-aside last, not-advice note (spec p.18) | live | | |
| 10 | Search results: matched words marked with the highlighter (spec p.18, p.34) | live | | |
| 11 | Search results: sticky map beside results, ringing the region of the matches; hover pulses a mark (spec p.18) | live | | |
| 12 | Search results: authors and an excerpt per paper row (master plan screen 4) | live | Year, venue, DOI, text read, authors (first three and "N others", from OpenAlex), "Free to read" where OpenAlex knows a free copy, and the opening of the abstract (whole sentences up to 220 characters; none where the abstract is missing or opens with a disclosure). Authors on 588 of 589 papers, an excerpt on 522 | 5 |
| 13 | Not on the map yet: query in the headline, why nothing is guessed, Ask for this field, unsurveyed terrain (spec p.19) | live | | |
| 14 | Question record, disagreement: crumbs, status line, facts strip, Watch / Cite / Share / Print as a brief, face-off with the fault line, explainer table, two verdicts, read next, history, how we know, possibly related, BibTeX and RIS (spec p.20) | live | | |
| 15 | Explainer table: hovering a cell shows the sentence it came from (spec p.20) | live | Hover or focus a value | |
| 16 | Question record, open question on a phone: facts grid, follow-up dots, caveats, bottom bar with Watch / Cite / Share (spec p.22) | live | The actions stick to the bottom of the screen under 900 px | |
| 17 | Library map: pills, blurb, .bib, list every question, not-advice note, map with per-kind toggles and counts, zoom, what was read, marks by kind, recent changes (spec p.25) | live | | |
| 18 | Library switch: the page cross-fades into the next library (spec p.9, p.34) | live | A client navigation (no reload) plus a 240 ms cross-fade; not a View Transition (those are for the theme toggle only) | 1 |
| 19 | Accuracy: "Not yet validated." headline, stamp card, ranking dot plot with 95% intervals, audit stacked bar, benchmark rules G1 to G3, not-yet-measured list (spec p.26) | live | | |
| 20 | Command palette, ⌘K / Ctrl K / "/" (spec p.27) | live | | |
| 21 | Share card per question (spec p.28) | live | | |
| 22 | Watch a question with no account; home says which watched questions changed (spec p.33) | live | | |
| 23 | Saved research: the watch list as its own screen, with search, sort and remove (master plan screen 9) | live | `/saved/`: each question with the day saved and its changes since; search, sort, Unwatch, hold to clear all; what this browser keeps, hold to clear everything | 2, 3 |
| 24 | Settings: theme, motion, clearing what the browser keeps (master plan screen 11) | not built | The owner ruled out a settings screen on 2026-12-16 (`docs/decisions.md`: no accounts, no settings). The theme switch is in the masthead; motion follows the device's Reduce motion; clearing what the browser keeps is on `/saved/` | |
| 25 | Evidence matrix: sticky headers, filters, counts, full-text indicator, status labels, drill-down, tooltips (master plan screen 6) | live | Batch 5: each cell says whether that paper was read in full or from its abstract; each finding's column says how many of its studies were read in full; the detail adds the free copy | 5 |
| 26 | Evidence matrix: search within the matrix (master plan screen 6) | live | Search papers, filter by mark and label, sort | |
| 27 | Paper detail: title, authors, publication, abstract, DOI, study design, population, outcomes, findings, full-text availability, source passages, reported / not reported / not verified (master plan screen 7) | live | Title, authors (up to twelve, then "and N others"), venue, year, DOI, OpenAlex id, text read, free copy (OpenAlex), abstract, methods, datasets, findings, limitations, save. Study details (kind of study, population, sample size, follow-up, exposure, outcomes, how it was measured) with the sentence each came from, on the 290 papers the study-design reading has covered (four libraries); the others say "Not extracted". A value whose quoted sentence was not found in the text is "Not accepted", with the reason. Each claim still shows its nearest abstract sentence, labelled as the nearest | 4, 5 |
| 28 | Disagreement comparison: effect sizes side by side with sentences (master plan screen 8) | live | Shown only once a paid extraction has produced data; none yet | |
| 29 | Methodology and provenance (master plan screen 10) | live | /method/, /accuracy/ | |
| 30 | Loading, empty and error states (master plan 5) | live | Skeletons shaped like the list or detail that follows, which fades in where they stood (item 34) | 2 |
| 31 | Verification labels with explanations and filters (mandate 4G) | live | After the honesty fix, no item is Researcher-reviewed | |

## Interactions (owner's list, 2026-12-17)

| # | Interaction | Status | Where it goes | Batch |
|---|---|---|---|---|
| 32 | Toggle squash on press | live | Buttons, pills, toggles, theme and menu buttons compress on press and settle with a spring | 1 |
| 33 | Tap pill glide: the active indicator slides | live | Search result filters; the theme pills on `/saved/` follow the same rule. Library pills are links to other pages, so nothing slides between pages | 1 |
| 34 | Skeleton handoff: layout-matched skeletons that cross-fade into content | live | Every page that loads a library file: what replaces the skeleton fades in where it stood | 2 |
| 35 | Button to progress to done; never a dead button | live | Copy buttons cross-fade to a check, then back; Watch shows Watching at once; hold buttons fill while held | 1 |
| 36 | Search expand from the icon; results stagger in; full width on a phone | live | The palette grows out of the Quick search button; palette and search rows rise in 25 ms apart; on a phone the palette fills the screen | 2 |
| 37 | Expand the same element into its detail (shared element, same object only) | live | A matrix cell expands into its detail (same object). The libraries index card into its map would be a page change, and View Transitions on navigation are ruled out, so that one is not built | 3 |
| 38 | Icon cross-fade with a short blur | live | Menu and close, sun and moon, copy and copied | 1 |
| 39 | Rubber band past the edge | live | Touch overscroll on the library pills, kind cards, matrix, wide tables and the map's pan view | 2 |
| 40 | Origin-aware menus | live | The phone menu grows from its button. The library switcher and label filters are the browser's own select menus, which already open from the control | 1 |
| 41 | Mask reveal for section entrances | live | Home section headings below the fold; the library map legend | 2 |
| 42 | Stage the focus: blur behind dialogs, the palette and detail sheets | live | The palette blurs and dims what is behind it. There are no other modal dialogs; the matrix detail is an in-page panel, not a modal | 1 |
| 43 | Hold to confirm, only for clearing user data | live | `/saved/` only: clear all saved questions; clear everything this browser keeps | 2 |
| 44 | Dark mode wipe: circular reveal from the toggle (the only View Transition on the site) | live | The masthead theme switch (back in the masthead; it was dropped in the rebuild). The only View Transition on the site | 1 |
| 45 | Number odometer for headline counts | live | Home: papers, fields, open questions, disagreements. Library pages: papers, open questions, disagreements | 1 |
| 46 | Swipe between tabs on a phone, if it does not fight scrolling | not built | There are no tabbed views to swipe between (the library page uses toggles and links, not tabs) |  |

## The plan's remaining screens (batch 4, owner's brief of 2026-12-18)

| # | Item (source) | Status | What is there / what is missing | Batch |
|---|---|---|---|---|
| 47 | Overview / dashboard: continue where you left off, libraries, recent additions (screen 3) | live | `/overview/`: from this browser only (last library, recent searches, saved); every library with its counts; the newest dated record events. No invented figures | 4 |
| 48 | Three-zone shell: left navigation, workspace, collapsible right inspector; rail on a tablet, drawer and bottom sheet on a phone (section 3) | live | Sidebar in two groups (Research: Overview, Libraries, Explore evidence, Questions, Papers, Saved; How it is checked: Methodology, Accuracy) plus More (Proposal check, Documentation, About, Contact). The landing page keeps a public top bar. The inspector is on `/explore/`; records keep their right rail | 4 |
| 49 | Landing: plan headline and supporting line, real interface preview, three concepts, three steps, capabilities now vs planned, methodology and trust, final call (screen 1) | live | The original promise ("Find research questions nobody has answered yet.") stays visible under the new headline (claims list). The concepts are drawn from this build's data, not pictures. Planned items sit in a closed fold | 4 |
| 50 | Evidence explorer: scope, counts, filters, coverage map, empty means none in this corpus, inspector (screen 5) | partly | `/explore/`: kinds of result and reported limitation categories by library, text read per library. Populations and methods are recorded per paper in the paper's own words (on the paper pages); almost every paper words them differently, so neither is grouped into columns | 4, 5 |
| 51 | Evidence matrix: virtualise large tables (screen 6) | not needed | The largest matrix is 16 findings by 13 papers; nothing to virtualise | |
| 52 | Search rows: authors, excerpt; local search history; saved searches (screen 4) | live | Recent searches (clearable) and Save this search; authors and excerpts (item 12) | 4, 5 |
| 53 | Saved: questions, papers, searches; rename, delete, sort, filter, export JSON / CSV (screen 9) | live | Tabs for the three kinds; questions keep their Watch store | 4 |
| 54 | Documentation (footer, public nav) | live | `/documentation/`: screens, kinds, statuses, labels, field states, keyboard, export, limits | 4 |
| 55 | Export the visible matrix, list or citations as CSV / JSON | live | Matrix, papers list, questions list, Saved; citations were already on records and papers | 4 |
| 56 | Global ⌘K: jump to any page, library or record | live | Searched in the browser; nothing is sent | 4 |
| 57 | Filter state in the address and across navigation, never the search text | live | Questions (library, kind, status), explorer (view, library), papers (text read, sort), matrix (label) | 4 |
| 58 | Inter for the interface | live | Self-hosted, latin subset, not preloaded, metric-matched fallback; Newsreader headings and the reading serif unchanged | 4 |
| 59 | Analytics events (owner's brief, batch 8) | waiting | Vercel custom events need a paid plan (a spend: CLAUDE.md hard stop a). Return-visit counts would need an identifier, which the privacy page rules out. The calls to track are marked in the markup (`data-track`); nothing is sent | |

## Today's list (owner's brief, 2026-12-18 evening: finish the frontend milestone)

| # | Item (source) | Status | What is there / what is missing | Batch |
|---|---|---|---|---|
| 60 | Authors, free-copy status and excerpts from OpenAlex and the stored abstracts, no paid extraction (correction to the brief) | live | Backend export in its own pull request (`paper-meta`): authors on 588 of 589 papers, an excerpt on 522, a free copy known for 382. Missing authorships fetched free from OpenAlex with the API key (the polite pool is retired; about 28 free credits), cached in `data/openalex_meta.json` | 5 |
| 61 | Authors and excerpts on search rows and paper pages (items 12, 27, 52) | live | Search rows: first three authors and "N others", one excerpt from the abstract. Paper pages: up to twelve authors, the free copy, study design where the reading has run | 5 |
| 62 | Full-text coverage per matrix cell (item 25) | live | Each cell says whether that paper was read in full or from its abstract; each finding's column counts its studies read in full | 5 |
| 63 | Footer "Terms": link only to pages that exist; no new legal wording | live | `/terms/` exists since 2026-10-05 and stays linked; no legal text was added or changed. Its wording was written by an earlier session and is listed for the owner's review | 5 |
| 64 | The one page title over 75 characters, shortened (aim 70) | live | All 1,148 built pages have titles of 70 characters or fewer, none repeated | 5 |
| 65 | Share images redrawn in the current design, each under the old size limit | live | 250 record images (largest 103 KB), library cards 115 to 123 KB, the default 82 KB | 5 |
| 66 | Firefox: axe, click-through and smoke; fix what fails | live | Run in CI (Playwright Firefox does not start on the build Mac): smoke 76 of 76; axe 0 violations on 33 page types at 390, 768, 1024 and 1440 in both themes; click-through in four shards, 0 failures. Fixed on the way: dark highlight contrast, the findings table's focus and labels, rail link names at 1024, Watch / Cite / Share covered at 1400 and wider, a closed Accuracy part's table left on screen, map marks of one paper on the same spot | 5 |
| 67 | Performance on production for every page type (JS, LCP, CLS, INP; median of 3) against the 16 Dec baselines | live | Measured on production 2026-12-19, median of 3. A regression found (22 page types over the 160 KB script ceiling: links prefetched other pages' code) was fixed in #70. Now: CLS and INP met everywhere, LCP met on 30 of 32 (home 2.88 s, results list 2.57 s), every page under the JS ceiling and lighter than on 16 Dec; the 120 KB JS target is not met. Table in `docs/design/signoff.md` | 5 |
| 68 | Population, exposure and outcomes for the papers not yet read: free dry run only | prepared | `docs/runs/pico-dryrun.md` in pull request #67 (open: it changes the reading code the export uses, so it waits for its own full end-to-end test): 124 papers, projected cost and the dispatch command. Not run; the owner dispatches it | |

### Data the screens need (not shown until it exists)

| Screen | Field | Where it would come from |
|---|---|---|
| Search rows, paper detail | Authors | Shipped in batch 5 (from OpenAlex, free; `data/openalex_meta.json`) |
| Paper detail | Study design as a category, population, exposure, outcomes | Shipped in batch 5 for the 290 papers already read (four libraries). 124 more papers have text to read (`docs/runs/pico-dryrun.md`, prepared; the owner dispatches it). The frozen llm-calibration library is not read |
| Paper detail | The exact source sentence of a claim | `source_sentence_id` is empty; the nearest abstract sentence is shown and labelled as the nearest |
| Explorer | Populations | Per paper, in the paper's own words (not grouped) |
| Disagreement workspace | Effect sizes | Built; shown once the owner dispatches the extraction |

## Not built, with the reason

| Item (source) | Reason |
|---|---|
| Public nav "Pricing", "Sign in", "Get Started"; sign-up flows; billing (master plan 3, screen 1; mandate 16) | No pricing, ads, paid sign-ups or company wording until 31 May 2027 (CLAUDE.md) |
| Accounts, user account screens, notifications by email, onboarding behind an account (mandate 4, 14, 15) | No accounts by design: Watch and history stay in the browser, nothing is sent |
| KPI cards on the dashboard (master plan screen 3) | No figure for its own sake; `/overview/` (item 47) shows only counts from the records |
| Conflict engine, Finding Camps, new extraction pipelines (master plan 11) | Out of scope for the frontend milestone; effect sizes are built but run only on the owner's dispatch |
| Ordering navigation by real use from Vercel Analytics (owner's principle 3) | The analytics dashboard needs the owner's login; no usage data is readable from here. Order kept until the owner shares the top pages |
| "Swipe actions" (owner's list) | Skipped on purpose (owner) |

## Count

Batches 4 and 5 merged on 2026-12-19 (pull requests #68 and #69). 68 items: 62 live, 1 partly (item 50:
populations are recorded per paper, not grouped), 1 not needed (item 51), 1 waiting (item 59, analytics:
a paid plan), 2 not built with the reason in the row (items 24, 46), 1 prepared (item 68, the reading the
owner dispatches), plus the 7 items in "Not built, with the reason".
