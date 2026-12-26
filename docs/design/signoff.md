# Frontend sign-off — 2026-12-19

The frontend milestone as merged in batch 5: paper records with authors, excerpts, free-copy status and study details;
text read per evidence-matrix cell; cleaned titles; share images in the site's design; Firefox checked in CI; nine bugs
found by the new checks and fixed. Merged in three pull requests: the backend export (PR #68, with its full offline
end-to-end test), the frontend (PR #69) and a script-weight fix found by the production measurement (PR #70). Each was live-checked after merging. The previous sign-off (2026-12-16)
is in the git history of this file; its performance table is the "before" below.

**Awaiting the owner's approval.** The system is not yet validated: the retrospective validation test is still owed, and nothing below claims otherwise.

## What changed in batch 5

| Item | Where | Notes |
|---|---|---|
| Authors on search rows, the papers list and paper pages | `ResultCard`, `PapersPageClient`, `PaperDetailClient` | From OpenAlex as it lists them: first three and "N others" on rows, up to twelve on the paper page. 588 of 589 live papers have authors (one has none in OpenAlex) |
| Abstract excerpt on search rows | `ResultCard` | The opening of the stored abstract in whole sentences, up to 220 characters. None where there is no abstract or it opens with a disclosure or copyright line: 522 of 589 have one |
| Free copy (open access) | rows, papers list, paper page, matrix detail | OpenAlex's flag, shown as "Free to read" (a link only when OpenAlex gives an http(s) address). Kept apart from "Text read", which says what ResearchMap read |
| Study details on paper pages | `ReportedPanel` | Kind of study, population, sample size, follow-up, exposure, outcomes, how it was measured, each with the sentence it came from, on the 290 papers the study-design reading has covered (four libraries). Others say "Not extracted"; a value whose sentence was not found in the text is "Not accepted", with the reason. No new reading was run: these were already extracted |
| Text read per matrix cell and per finding | `MatrixExplorer` | Each cell says full text or abstract; each finding's column says how many of its studies were read in full |
| Titles | `lib/text.ts` | One cleaner for markup and entities in source titles (three titles had `<i>`, `<tt>`), used in page titles, JSON-LD, headings, rows, citations and the matrix. Every built page title is at most 70 characters |
| Share images | `tools/og/` | Redrawn in the site's palette and type (Newsreader, Inter, JetBrains Mono, the colour tokens from `globals.css`), with the "Research preview · not yet validated" pill. Library cards 115–123 KB (limit 150), the default card 82 KB, 250 record cards each under 120 KB |
| Footer "Terms" | unchanged | `/terms/` has existed since 2026-10-05 and is in the frozen sitemap; the footer links only to pages that exist. **No new legal wording was written.** The existing Terms text was written by an earlier session and has not had the owner's legal review |
| Copy that said study details were missing | home (planned list), documentation, explorer | Now says where they are and where they are not |

### Bugs found by the new checks and fixed

| Bug | Found by | Since |
|---|---|---|
| At 1400 px and wider, Watch, Cite and Share on every question record could not be clicked: the side-panel toggle row was pulled up over them | Firefox click-through (confirmed in Chromium) | 2026-12-18 (redesign second pass) |
| At 901–1180 px (the icon rail) the navigation links and More had no accessible name (32 templates) | axe at 1024 | 2026-12-18 (three-zone shell) |
| Dark theme: highlighted words on record trails at 3.8:1 contrast | axe on every template | earlier |
| Findings notes: wide tables not reachable by keyboard in Firefox; a blank corner cell read as an empty header | Firefox axe at 390 | earlier |
| Daily health's stale-tab check clicked hidden or covered links after the shell change, so the production health check could fail | full end-to-end test | 2026-12-18 |
| The browser hunt looked for library-card rows the redesign removed (the weekly run's publish gate would have failed on Monday) | full end-to-end test | 2026-12-18 |
| Accuracy: closing the first part left its table on screen, drawn over that part's two links ("The full result", "the protocol"); in WebKit a closed list also stayed visible | click-timing check | 2026-12-18 (folded pages) |
| Library map: two marks of the same paper sat on the same spot and the top one hid the other completely, so it could not be clicked (live on the default library) | click-timing check | earlier |
| The click-timing check itself: it left the phone menu open over every target, counted links in closed parts and clicks on a curved mark's empty box, and judged one timing sample on a busy machine. Production's daily health check had failed on it since 2026-12-18 | full end-to-end test | 2026-12-18 |

The automated security review of the frontend commit raised three points, all fixed: the free-copy link accepts only
http(s) addresses, numeric entities are decoded only for real code points, and citation CSV cells neutralise formulas.

## Screen list (33 templates)

Home · Libraries index · Library (scoped) · Library page · Questions (gaps) · Papers · Evidence matrix · Result pages
(open question, unaddressed limitation, method transfer shown / set aside, disagreement genuine / artifact / duplicate /
unaudited, retired) · Question record (open question, disagreement, limitation, no longer listed) · Paper · Retracted
paper · Finding · Questions list · Accuracy · Briefs · Brief · Method · About · Contact · Privacy · Terms · 404.
The sidebar pages added in batch 4 (Overview, Explore, Saved, Documentation, Proposal check) are covered by the
click-through and the crawler through the links on every template.

## Screenshots

Every template at 390, 768, 1024 and 1440 px in light and dark: 264 full-page captures plus the first screen of each
(528 files) in `~/ResearchMap-private/signoff/screens-2026-12-18/` (outside the repo), with `facts.json` (titles,
landmarks, overflow, console errors, axe per capture). The 1024 px set was shot again on the final build, in `screens-2026-12-19-1024/` (the rail
changed); the other widths look the same on the final build apart from map marks that now fan out where two shared a
spot. Contact sheets of the first screens, one per width and theme:

| Width | Light | Dark |
|---|---|---|
| 390 | [screens-390-light.jpg](signoff-2026-12-18/screens-390-light.jpg) | [screens-390-dark.jpg](signoff-2026-12-18/screens-390-dark.jpg) |
| 768 | [screens-768-light.jpg](signoff-2026-12-18/screens-768-light.jpg) | [screens-768-dark.jpg](signoff-2026-12-18/screens-768-dark.jpg) |
| 1024 | [screens-1024-light.jpg](signoff-2026-12-18/screens-1024-light.jpg) | [screens-1024-dark.jpg](signoff-2026-12-18/screens-1024-dark.jpg) |
| 1440 | [screens-1440-light.jpg](signoff-2026-12-18/screens-1440-light.jpg) | [screens-1440-dark.jpg](signoff-2026-12-18/screens-1440-dark.jpg) |

## Checklist and test results

| Check | Result |
|---|---|
| Full offline end-to-end test of the weekly run, backend PR #68 (every gate, on the exact tree) | 109 passed, 0 failed; marker verified on the squash head and the PR head |
| Claims guard, live site after #68 | every claim present; 749 of 749 frozen URLs resolve |
| Smoke, Chromium (final build) | 152 passed, 0 failed |
| Smoke, Firefox (CI) | 76 of 76 |
| axe, Chromium, 33 templates at 1440 / 1024 / 768 / 390, light and dark (`--strict`) | 0 violations in all 8 runs |
| axe, Firefox (CI), the same 33 templates, 4 widths, both themes | 0 violations |
| Click-through, Chromium at 1440: every button and link once | 278 buttons, 888 links, 0 failures |
| Click-through, Firefox (CI, four shards) | 0 failures |
| Click-timing gate (daily health's check), desktop and phone | GATE OK: no dead click, no error, no chunk 404, input under 200 ms |
| Stale tab after a deploy (chunks or page data 404), desktop and phone | 8 of 8 reach the page clicked |
| Search privacy: the query never leaves the browser | 17 ways of searching, no leak |
| Built page titles | 1,148 pages, none over 70 characters, none repeated |
| Frontend-only diff (`tools/ci/frontend_paths.py`) | 287 paths, all inside the frontend |
| No scores or confidence bars; "Research preview" and "Not yet validated" visible | unchanged, checked by smoke and the copy guards |
| No pricing, ads, paid sign-ups or company wording | none added |
| No paid run | none: authors from OpenAlex free; the population, exposure and outcome reading is prepared only |

## Performance on production: before and after

Measured on https://www.research-map.com on 2026-12-19 with Lighthouse (`tools/qa/lh_gate.py --all --runs 3`, median of
three runs per page type), against the live columns of the 16 Dec sign-off. The first measurement after #69 found a
regression: 22 page types loaded 161–176 KB of script (gzip), over the 160 KB ceiling, because 136 in-page links still
prefetched other pages' code. PR #70 turned that off on every link (the site's existing rule for its navigation), and
the table's "now" columns were measured again after it went live.

| Page type | LCP 16 Dec (s) | LCP now (s) | JS 16 Dec (KB) | JS after batch 5 (KB) | JS now (KB) | CLS now | Targets met |
|---|---|---|---|---|---|---|---|
| home | 3.93 | 2.88 | 155.1 | 151.6 | 150.5 | 0.000 | no: LCP |
| library | 3.79 | 2.26 | 158.9 | 165.0 | 130.2 | 0.000 | yes |
| gaps | 3.33 | 2.57 | 167.8 | 165.8 | 148.2 | 0.000 | no: LCP |
| papers | 2.39 | 2.26 | 163.8 | 163.2 | 149.1 | 0.000 | yes |
| about | 3.09 | 1.07 | 148.3 | 120.8 | 120.7 | 0.000 | yes |
| method | 2.91 | 1.36 | 148.5 | 122.7 | 121.5 | 0.000 | yes |
| contact | – | 1.08 | – | 143.6 | 143.7 | 0.000 | yes |
| privacy | – | 1.21 | – | 143.6 | 143.6 | 0.000 | yes |
| terms | – | 1.21 | – | 143.6 | 143.7 | 0.000 | yes |
| library-scoped | – | 1.97 | – | 164.9 | 130.7 | 0.000 | yes |
| library-page | 4.72 | 1.96 | 155.5 | 164.3 | 130.1 | 0.000 | yes |
| result-unfollowed_future_work-shown | – | 1.51 | – | 164.5 | 135.3 | 0.017 | yes |
| result-unaddressed_limitation-shown | – | 1.23 | – | 164.5 | 135.5 | 0.000 | yes |
| result-method_transfer-set_aside | – | 1.51 | – | 160.9 | 135.4 | 0.000 | yes |
| result-method_transfer-shown | – | 1.80 | – | 161.1 | 135.5 | 0.000 | yes |
| result-disagreement-genuine | – | 1.52 | – | 164.5 | 135.4 | 0.033 | yes |
| result-disagreement-artifact | – | 1.22 | – | 164.5 | 135.5 | 0.016 | yes |
| result-disagreement-duplicate | – | 1.36 | – | 164.5 | 135.3 | 0.033 | yes |
| result-retired | – | 1.21 | – | 169.9 | 135.5 | 0.025 | yes |
| result-disagreement-unaudited | – | 1.36 | – | 164.5 | 135.5 | 0.033 | yes |
| paper | 3.76 | 1.51 | 162.9 | 163.2 | 136.7 | 0.016 | yes |
| paper-retracted | – | 1.50 | – | 163.2 | 136.7 | 0.013 | yes |
| finding | 3.36 | 1.81 | 152.2 | 133.2 | 122.6 | 0.013 | yes |
| questions | 3.25 | 1.97 | 156.2 | 143.5 | 124.4 | 0.000 | yes |
| accuracy | 3.03 | 1.51 | 149.0 | 120.9 | 120.8 | 0.002 | yes |
| briefs | 3.24 | 1.21 | 151.2 | 123.7 | 120.1 | 0.000 | yes |
| matrix | 3.48 | 1.21 | 163.4 | 176.1 | 151.7 | 0.009 | yes |
| record-open-question | 3.31 | 1.81 | 158.4 | 166.3 | 128.4 | 0.001 | yes |
| record-disagreement | 3.18 | 1.81 | 158.5 | 174.0 | 128.5 | 0.001 | yes |
| record-limitation | – | 1.81 | – | 173.9 | 128.4 | 0.001 | yes |
| record-no-longer-listed | – | 1.81 | – | 175.3 | 128.4 | 0.001 | yes |
| brief | – | 1.66 | – | 150.8 | 122.1 | 0.000 | yes |

30 of 32 page types meet all three (LCP < 2.5 s, JS < 160 KB gzip, CLS < 0.05).

Clicks and input delay on production (`tools/qa/prod_clicks.py --gate`, daily health's check):

| | 16 Dec (after) | Now |
|---|---|---|
| Desktop: clicks tested | 48 | 127 |
| Desktop: median click to settled page | 210 ms | 98 ms |
| Desktop: dead clicks / errors / chunk 404s | 0 / 0 / 0 | 0 / 0 / 0 |
| Desktop: longest input (INP) | 144 ms | 64 ms |
| Phone (4× CPU, slow 4G): clicks tested | 8 | 115 |
| Phone: median click to settled page | 719 ms | 24 ms |
| Phone: longest input (INP) | 120 ms | 104 ms |
| Stale tab after a deploy | recovers | recovers (8 of 8, desktop and phone) |

Targets: **CLS under 0.05: met on all 32 page types. INP under 200 ms: met (64 ms desktop, 104 ms phone). LCP under
2.5 s: met on 30 of 32**; home (2.88 s, was 3.93 s) and the results list (2.57 s, was 3.33 s) are faster than on 16 Dec
but still over. **JS: under the 160 KB ceiling on every page type, and lighter than on 16 Dec on every one measured
then; the 120 KB target is not met** (the lightest pages are at 120–122 KB, the heaviest, the evidence matrix, 152 KB).
No regression against 16 Dec remains.

## Known limits (stated, not hidden)

- **Validation (the retrospective time-split test) is still owed.** Every result is "not yet validated", and the site says so.
- **Study details cover 290 papers.** 124 more have text to read (`docs/runs/pico-dryrun.md`: ₹275 projected, ₹413
  padded, against ₹287 available; prepared, not run; the owner dispatches it). The frozen llm-calibration library is not
  read. Population and methods are in each paper's own words, so the explorer does not group them into columns.
- **Authors and free copy are OpenAlex's records**, not checked against the papers. "Free to read" means OpenAlex knows
  a free copy; the link is not tested.
- **Excerpts** are copied from the stored abstract; 67 papers show none (no abstract, or it opens with a disclosure).
- **Firefox is checked in CI on Linux**, not on the owner's Mac: Playwright's Firefox build does not start on this
  macOS ("Could not find profile folder"). WebKit (Safari's engine) is in the local smoke only.
- **Analytics** is page views only; custom events need a paid plan (a spend: not done).
- **Terms**: existing text, written by an earlier session, not reviewed by the owner (see above).
- **WebKit**: closing the Documentation "Getting started" part leaves a 36 px blank gap (the list is hidden; its box
  keeps some height in WebKit only).
- **Vercel preview deployments are behind login**, so pull requests are checked on a local build of the export.
- **Performance targets not yet met**: LCP on home (2.88 s) and the results list (2.57 s); the 120 KB JS target on every
  page type (all are under the 160 KB ceiling). The phone INP of 104 ms is from one run of daily health's check;
  the INP gate judges an input over 200 ms by the median of three samples.
- **Pull request #67** (the population, exposure and outcome dry run, `docs/runs/pico-dryrun.md`) is open with green CI;
  it changes reading code the export uses, so by the merge rule it waits for its own full end-to-end test (about 3 h).
