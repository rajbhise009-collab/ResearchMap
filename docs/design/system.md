# ResearchMap design system (frontend rebuild, December 2026)

The look is the pre-Survey design (commit `dbfaa8c`): warm paper, one deep-teal accent, serif headings, text first.
Everything added since (question records, "Not yet checked", opt-in search links, share cards, "not on the map yet",
command palette, browser-only Watch, footer library notes) is kept. The terrain map is an optional view
(search results and library pages), not the home page.

## Colour: named tokens only
All colours are custom properties in `frontend/app/globals.css`. A component, page or sheet never holds a hex value.
Re-theming (for example the plan's cobalt palette) is a change to those values only.

| Token group | Names | Use |
|---|---|---|
| Surfaces | `--paper` `--raise-1` `--raise-2` `--band` | page, cards and the search sheet, dialogs, footer band |
| Text | `--ink-strong` `--ink` `--ink-soft` `--muted` `--faint` | headings, body, secondary, meta, placeholder |
| Lines | `--rule` `--rule-strong` `--rule-ui` | dividers, stronger dividers, the 3:1 hairline round a control |
| Interactive | `--accent` `--accent-hover` `--accent-soft` `--accent-ink` (aliases `--primary*`) | links, primary buttons, focus ring |
| Caveat | `--note` `--note-bg` `--note-rule` `--note-ink` | the caveat strip under a result |
| Marks | `--flag` (open question) `--fault` / `--fault-text` (disagreement) `--ridge` (recurring limit) `--bridge` (method transfer) | glyph fills only |
| Controls | `--ctl-*`, `--query-*` | derived from the above in `globals.css`, read by `components/controls.css` |

Dark values live in one block, repeated for `prefers-color-scheme: dark` and for an explicit `data-theme="dark"`.

## Status is a shape plus a word
`components/Glyph.tsx` draws the shape (circle open question, diamond disagreement, dashed circle "Not yet checked",
triangle recurring limit, two dots and an arc method that might transfer). The word always sits beside it
(`lib/status.ts`). Colour only tints the shape. Nothing important is carried by colour alone.

## Type
| Role | Face | Where |
|---|---|---|
| Headings | Newsreader (self-hosted, variable) | `--font-display`: h1, h2, record titles, section headings |
| Body, 16 px and up | Newsreader (self-hosted, variable) | `--font-serif` |
| Interface, and any text under 16 px | Inter (self-hosted, variable) | `--font-sans` / `--font-ui`: nav, buttons, labels |
| IDs, DOIs, dates, counts | JetBrains Mono (self-hosted, variable) | `--font-mono`: `.mono`, `.qid`, `time`, `.tnum` |
Scale: `--step--2` … `--step-6`, ratio 1.2. At most one font file is preloaded (Newsreader).

## Components (one definition each)
- Controls (`components/controls.css`, `Controls.tsx`): buttons `.btn` (`-primary`, `-dark`, `-quiet`), search field,
  select, pills, chips. 44 px targets, 16 px field text, one focus ring (`--focus`).
- Status (`Glyph`, `StatusLine`, `StatusChange`), caveat strip (`.caveat`), cards (`.specimen`, `.highlight-card`, `.tile`),
  tables (`.cmp`, matrix), tabs and the map/list switch, dialog (command palette), toast (`Toaster`), skeletons and
  empty/error states (`States.tsx`, `states.css`).
- Shared page sheet: `components/ui.css` (type, home, steps, kind cards). Record, results, library map and accuracy
  rules: `records.css`. Old per-page sheets: `launch.css`, `pages.css`, `palette.css`.

## One of each (second polish pass, recorded 2026-12-18; `components/system.css`)
- **Notes that stay open** (health note, accuracy note, our own doubt, a status change): one style, the note surface with
  a 3 px left rule, 14 px serif, body in `--ink-soft`, the lead-in in `--ink-strong`. Two notes in a row read as one box.
  The "Opened in … library" notice is a muted line, not a box.
- **Chips and tags** ("Summary only", "Full text read", years): sans 12 px, hairline border, no fill.
- **Fields**: every select and text box is the boxed control (44 px, `--r-md` radius, chevron), label above it.
- **Selected state**: segmented tabs are a raised thumb on a tinted track; a chosen pill takes the accent-soft fill
  with accent text; the dark button is the primary action, so it takes the accent like every other primary.
- **Links in the page** carry a light underline (40 % of the text colour, 1 px, 3 px offset) that darkens on hover,
  so long titles do not read as heavy rules. No arrows are appended to links (survey voice rule), so the "Where next"
  cards have none; the landing's "See how it works →" is the hero the owner approved and stays.
- **Folds** (Method, Documentation, Accuracy): one heading size (1.375 rem), the subtitle under the title.
- **Sticky parts stick.** `html` and `body` clip sideways overflow with `overflow-x: clip`; `hidden` had made `body` a
  scroll box of its own, so since 2026-08-01 nothing inside it could stick. The masthead, the side nav, the results'
  side column, the record rail, the result page's "On this page" list and the inspector now stay in view on a desktop;
  the side column and the rail scroll inside themselves when taller than the window, and anchors land below the
  masthead (`scroll-padding-top`). On a phone the record's Watch, Cite, Share and Print bar sticks to the bottom as
  the principles below describe, and a toast rises above it.
- **Phone**: tables that do not fit become stacked blocks (Explore's coverage as one card per library with its counts
  in a grid, About's libraries as one block each); the accuracy chart puts its labels above the lines instead of
  scrolling sideways; the home map fits the screen (its column had been widened to about 1,800 px by the library
  pills' scroll row); filters sit two to a row with their labels above; record breadcrumbs stay on one line, the
  library name shortening first.

## Performance and accessibility gate (restated 2026-12-16)
Run by `tools/qa/lh_gate.py` (mobile, simulated slow 4G, text compressed like Vercel):

| Metric | Gate | Target |
|---|---|---|
| Initial-load JS, gzipped | no heavier than the live baseline (5 % noise), ceiling 160 KB | 120 KB |
| LCP, median of 3 | no slower than the live baseline (5 % noise) | 2.5 s |
| CLS | below 0.1 | 0.05 |
axe: zero violations on every template at 390 and 1440 px, light and dark (`tools/qa/design_audit.py`).
Live baseline: `~/ResearchMap-private/signoff/lighthouse-live-baseline.json` (private, not in the repo).

## Principles (recorded 2026-12-17)
- **Frequency of use.** Order navigation and actions by how often they are used. The order is meant to come from
  Vercel Web Analytics, which needs the owner's login and has not been read yet. Until it is, the order follows the
  reading path: search, libraries, a record, its papers.
- **Fitts.** Every touch target is at least 44 × 44 px (`controls.css`). On a phone, a record's primary actions
  (Watch, Share, Cite) sit at the bottom, within thumb reach.
- **Hick.** Show 5 to 7 choices in a group and put the rest behind "More". Today: six sections in the masthead (one
  "Menu" on a phone); search filters show only kinds with results; the "not in this library" panel shows three other libraries and folds the rest
  into "All N other libraries".
- **Doherty.** Feedback within 100 ms of a press (the squash, the pressed state, the toast). Content within 400 ms,
  or a skeleton the same shape as the content, or a progress state on the control. A control never looks dead.

## Motion (recorded 2026-12-17; `components/motion.css`)
- Animate only `transform`, `opacity` and `filter`. Never animate layout properties.
- One timing system: the older `--dur`, `--dur-slow` and `--ease` tokens are aliases of the `--m-*` tokens.
- Press feedback 140 ms. Controls and small elements 280 ms with a soft ease-out (`--m-out`,
  `cubic-bezier(0.22, 1, 0.36, 1)`); staggers 55 ms apart. Springs (`--m-spring`) only for the press squash and
  the glide.
- **Exception (2026-12-17, after the owner found 180 to 260 ms hurried):** large surfaces take 420 to 640 ms — the
  page entry (420 ms, a 10 px rise from 0.92 opacity, never a dim), the theme wipe (560 ms), the home map cross-fade and the
  library change (480 ms), a matrix cell growing into its detail (480 ms), the odometer roll (about 640 ms) and the
  section-heading mask reveal (640 ms). The owner may veto this; the values live in `motion.css` and the components
  named in the table below.
- **2026-12-18, at the owner's request:** position changes ease in and out. The pill and tab glide is 440 ms
  `cubic-bezier(0.65, 0, 0.35, 1)` with a slight stretch at mid-travel (no longer a spring; the spring stays only on
  the press). Menus and popovers open in 250 ms from 0.95 scale and close faster, in 150 ms. Long lists show 20 rows,
  then "Show all"; the extra rows rise in, staggered.
- Progressive disclosure keeps every word in the static HTML: native `<details>` on the home page, `Fold.tsx` on
  Accuracy and Method (open without JavaScript, opened by a link to a section or by find-in-page), `Capped.tsx` for
  long lists.
- Every reaction uses the theme's tokens (`--accent`, `--accent-soft`, `--ctl-on`, `--ink-strong`), so light and dark
  match. A press no longer greys a control out; it squashes and washes in the accent.
- Navigation: nothing dims. The top progress bar appears only if a page takes longer than 150 ms, and a skeleton only
  after 300 ms.
- `prefers-reduced-motion: reduce` turns every movement off. A plain cross-fade may remain.
- CSS and the Web Animations API come first. A library must be 5 KB gzipped or less, and no page's JavaScript may
  grow past its baseline or the 160 KB ceiling. CLS stays below 0.1.
- The View Transitions API is used only for the theme toggle (the circular wipe from the switch), never for
  navigation.
- Where each motion is used:

| Motion | Where | Component |
|---|---|---|
| Toggle squash | buttons, pills, switches (press) | `motion.css` |
| Pill glide | search result filters | `Glide.tsx` |
| Icon blur cross-fade | menu and close, sun and moon, copy and copied | `.swap`, `CopyState.tsx` |
| Origin-aware menu | phone menu grows from the menu button | `motion.css` |
| Stage the focus | blur behind the command palette (the only modal) | `palette.css`, `.stage-backdrop` for any later dialog |
| Dark mode wipe | theme switch only (View Transition) | `ThemeSwitch.tsx` |
| Number odometer | headline counts on home and library pages only | `Odometer.tsx` |
| Button to done | copy buttons show a check, then return | `CopyState.tsx` |
| Library cross-fade | library switch and the search scope line (a client navigation, no reload) | `LibrarySwitcher.tsx`, `ScopeLine.tsx` |
| Skeleton handoff | what replaces a loading skeleton fades in where it stood | `States.tsx` |
| Search expand and stagger | the palette grows from the Quick search button; result rows rise in 25 ms apart | `PaletteHint.tsx`, `motion.css` |
| Expand the same element | a matrix cell grows into its detail panel (same object only) | `MatrixExplorer.tsx` |
| Rubber band | touch overscroll on horizontal strips, the matrix and the map's pan view | `RubberBand.tsx` |
| Mask reveal | home section headings below the fold; the library map legend (only these) | `MaskReveal.tsx`, `motion.css` |
| Hold to confirm | only for clearing what this browser keeps, on `/saved/` | `HoldButton.tsx` |

## Launch polish (recorded 2026-12-22; the last block of `components/system.css`)

- **Page heads.** The breadcrumb names the section, so a title has no line above it repeating that. Top-level pages'
  titles start at the same height; Accuracy keeps its question ("How accurate is ResearchMap?") above the answer. On result and paper pages the not-advice note follows the title and stays open.
- **Shadows and scrims** are mixed from `--shade` (dark in both themes), never from the text colour, which glows in the dark theme.
- **Home hero.** The contour lines behind it are the home map's own, reused with `<use>` (no extra data), still, and hidden
  from assistive technology.
- **Map names** have a paper-coloured outline and are placed off marks and off each other (`placeRegions`, `Terrain.tsx`).
- **"On this page"** lists share one scroll-spy (`lib/scrollSpy.ts`), worked out from positions, right in both directions.
- **One shape scale** (owner request, 2026-12-22; it replaces the 8 px control). `--r-sm` 6 px labels, `--r-md` 10 px every button, pill,
  chip and field, `--r-lg` 14 px cards and the 56 px main button, `--r-xl` 20 px panels; a part inside another takes the outer radius
  less the inset. Every 44 px button has the same label (15 px, 500) and 18 px sides. No new radius in px.
- **Say it once.** A count, list or explanation appears once per page. Fine print (library notes, source descriptions, privacy) is
  one tap away in the footer, in full in the HTML. Never behind a tap: "Research preview", "Not yet validated", labels and caveats on
  a result, the not-advice notes on the pages they belong to, and the line for a reader who is struggling.
- **Where a gap comes from.** The gap trace (`GapTrace.tsx`, data from `gapTrace()` in `lib/survey.ts`) draws how one open
  question was found: the paper that raised it, every later paper in the library by year (dots), the question still
  open; it draws with the scroll on the home page only. The tallest column stays 14 dots high: columns widen, then a dot stands for several papers and the label says so. It is in the home page's window and on each open question's result page, server-rendered. Rules: the question is
  labelled "as extracted", never quoted; no dot is marked as a related paper (which ones they are is not published); the
  library's size and "someone outside may have answered it" stay beside it; a record whose numbers are missing or do not
  agree draws nothing. The home page's "Four kinds of gap" links open
  the Questions list filtered to the count shown; methods, which have no records, open their library's results.
- **Footer:** links in three groups, then the libraries, then sources and privacy.
- **Recent changes:** each event is named for what happened; the same change to many records of one library on one day is
  one line with its count.
- **Phone masthead:** one row; the badge shows "Preview" and is read aloud as "Research preview".
