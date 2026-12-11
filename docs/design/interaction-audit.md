# Interaction audit (Survey, 10 December 2026)

How it was made: `tools/qa/interaction_audit.py` walks six journeys as a first-time visitor in a real browser (desktop 1440
and iPhone 13, light and dark) and records what feels wrong; the findings below come from that run on the build before this
pass, plus what the walk exposed in the code. `tools/qa/interaction_checks.py` now holds a test for each journey and each
rule, and passes on the fixed build. The first audit run found 466 small tap targets, 62 elements that did not show they
were clickable, 12 missing focus states, 8 missing orientation cues, 4 sync, 4 URL-state and 4 lost-state problems, 2 dead
ends and one control that could not be clicked at all.

Decision to read first: **the search text stays out of the URL.** The rule asks that state live in the URL, including the
search query. The site promises that searches never leave the browser, and `tools/qa/query_privacy.py` (a standing
regression test) fails if the text is in the URL, the fragment, a Referer or the title. So the text is not in the address.
Back and Forward still bring a search back, because the text is kept for this tab only (sessionStorage) and used once on
return; every other piece of state (library, filters, selected mark, open sections) is in the address as ?lib= or a #fragment.
If you want shareable search links, that is a privacy decision for you, not a code one.

## Problems found, and what was done

| # | Journey | Problem | Fix |
|---|---|---|---|
| 1 | J1 home | The featured question's "See the evidence" link (and the marks under the headline column) could not be clicked on desktop: the copy column sat on top of the map. Playwright: "hero-copy intercepts pointer events". | The copy column ignores the pointer; only its own children take it. |
| 2 | all | 62 controls (labels, summaries, table cells that reveal text, scroll areas) had no pointer cursor, others looked inert. Nothing had a pressed state. | One rule: everything clickable gets a pointer, hover, focus ring and pressed state; reveal-only cells use the help cursor; nothing else shows a pointer. |
| 3 | all | 466 tap targets under 44 px (nav links, pills, theme switch, example chips, footer links, summaries, the search input on phones, the wordmark, the preview badge, the skip link). | 44 px minimum height and width for anything pressed; the badge and wordmark get larger hit areas. |
| 4 | J2 results | Back from a result left an empty home page: the search was gone. | The search text is kept for this tab and restored on Back and Forward (never put in the URL, see above); the results come back. |
| 5 | J2 results | After Back the scroll position was lost. | The scroll position is saved when you follow a result and restored once the results are drawn. |
| 6 | J2 results | The filter pills (Disagreements, Open questions, Set aside) were not in the URL: Back, Forward and shared links lost them. | The filter is the fragment parameter `f`; each choice is a history entry. |
| 7 | J2 results | Hovering a result rang its mark on the map, but not the other way round; no way to see which result a mark was. | Hovering or focusing a mark lights its result and the reverse; focusing a mark brings its result into view. |
| 8 | J3 library map | Marks and the list of marks were separate: no highlight in either direction, the list hidden inside a collapsed section. | One control (MapExplorer): hover or focus lights both sides; selecting one brings the other into view; the list is always visible beside the map. |
| 9 | J3 library map | Hovering a mark scrolled the whole page (the list row was scrolled into view), so the map moved from under the pointer. Found while testing sync. | Only the list scrolls; the page never moves under a pointer. |
| 10 | J3 library map | Clicking a mark opened the record at once with no selected state; Back lost the place. | Clicking a mark puts `#mark=ID` in the URL, then opens the record; Back returns to the map with that mark and its row highlighted, and a copied link shows the same selection. |
| 11 | J3 phone | The map tooltip was hover-only. | Phones: a tap selects the mark and opens a bottom sheet ("Open the question", "Close"). Desktop: tooltip on hover and focus. Esc or a tap outside closes either. |
| 12 | J3 record | Copy, cite, share, watch and print were silent (a label changed minutes later, or not at all). | One toast region: every action answers within 100 ms (measured); failures say what to do instead. |
| 13 | all | The same action had several names: Copy BibTeX / Cite; Copy link / Share; Print or save as PDF / Print as a brief; Copy citation. | One name per action (the spec's table): Cite, Share, Print as a brief (records and briefs) or Print (other pages). Downloads and "Copy as Markdown" are different actions and keep their names. |
| 14 | J3, J6 | The library map and accuracy page had no breadcrumb; inner pages did not say where you were. | A breadcrumb on every inner page (Home > section > page); the active item in the main navigation is marked. |
| 15 | J1, paper | Paper pages and several others ended with one link or none: dead ends. | A "Where next" strip (search, libraries, questions, what has been measured) ends every inner page; a record ends with "Keep exploring" (see it on the map, search this library, every question, more of the same kind). |
| 16 | J4 off-topic | The "isn't on the map yet" state ended in an email link with no word about what happens. | Kept as the request (it is an email draft), now with a plain line under the button: it opens an email draft and the search itself was never sent. |
| 17 | J5 palette | After Esc, focus was lost to the page; theme actions changed the theme silently. | Focus returns to the button that opened the palette; theme actions say what changed. |
| 18 | J1/J2 | Moving between pages was an instant swap; library switching on the home page left the address unchanged. | A 160 ms out and 220 ms in cross-fade between pages (View Transitions where the browser has them, none under reduced motion); the hero's library pill puts `?lib=` in the address. |
| 19 | home | Extracted headlines were wrapped in quotation marks on result pages. | No quotation marks; the label says "As extracted from the paper". |
| 20 | 404 | The new breadcrumb and next steps caused a hydration mismatch on the 404 page (found by the hunt). | The slot is identical on server and browser and holds its height, so nothing jumps. |

## Not changed, and why

- The explainer table's cells reveal their source sentence on hover and focus; they are not links, so they show the help
  cursor, not a pointer.
- The search text is not in the URL (see the decision above).
- Tooltips on the hero's featured question need no hover: the callout is always open.

## Verification

`tools/qa/interaction_checks.py` (desktop and phone): affordance and 44 px targets on seven page types; hover, focus ring;
breadcrumb, active nav and a next step on every inner page; Cite, Share, Watch and the theme switch answer within 100 ms;
map and list in sync both ways; tooltip and Esc; the selected mark in the URL, after Back and in a shared link; the phone
sheet; the filter in the URL and restored by Back; the search text never in the URL; Back restores results and scroll;
off-topic ends in "Ask for this field"; the hero library in the URL; the featured link clickable; the palette's keyboard
path, every result type and focus return; the page transition (and none under reduced motion); no layout jumps (CLS under
0.05) on home, record and library; the phone action bar sticks inside its column.
