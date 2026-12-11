# Survey: the ResearchMap design spec (repo copy)

Converted from the owner's private design spec (10 December 2026) so a build can follow it
from the repository. The source PDFs stay private. Every figure quoted below is
**illustrative, from the 10 December 2026 build**: pages never copy it, they read their own
numbers from the data files at build time.

## Owner's corrections (these override anything below)

1. **Numbers and accuracy wording come from data.** Nothing is copied from the spec or the
   renders. The follow-up check's precision is the measured figure (about 57%) and its
   wording is made from that number, not "two times in three". Library counts include
   ego depletion once it is live ("6 fields").
2. **The terrain does not reshuffle each week.** Existing papers keep their positions between
   runs; a new paper is placed next to its most similar existing papers. Test: two
   consecutive builds with 5 papers added move no existing paper by more than 1% of the
   width. The caption says how positions are made.
3. **Claims.** The claims list is not confirmed by the owner. Every sentence the claims guard
   checks stays visible on its page (for example the old tagline under the hero). The claims
   list is never edited from here.
4. **Build-time packages only** (scipy, scikit-learn, scikit-image and, if share cards need
   them, satori and resvg). Nothing extra is loaded in visitors' browsers beyond the
   JavaScript budget.

Unchanged rules: add, never remove (every URL keeps working; `/gap/` pages link to `/q/`);
"Research preview" label; the health not-advice note before the first result; no scores,
bars or gauges; extracted claims are labelled "as extracted" and carry no quotation marks;
no pricing, ads, sign-ups or company wording.

## Idea

ResearchMap should look like what its name promises: a live map of a field, where the blank
areas are the product. Each library is drawn as a terrain map of its papers. A flag marks
every open question and a fault line runs through every confirmed disagreement. A visitor
meets a real, checkable open question on the first screen, before typing anything.

Five decisions:

1. The hero is the product: a real map of one library with a real open question pinned to it.
   No illustration, no stock image.
2. Lead with the visitor's question: "Is your research question still open?", and a search box
   answers it.
3. Honesty is the brand. Status is a shape plus a word, never a confidence bar. The accuracy
   page opens with "Not yet validated."
4. Two voices. Archivo speaks for ResearchMap. STIX Two Text, the typeface of scientific
   publishing, is reserved for what papers say.
5. Retention without accounts: watch a question (kept in the browser), see the map redrawn
   weekly, share a card. No sign-up, nothing sent.

Positioning: ResearchMap shows where a field's research stops: questions nobody followed up,
findings that clash and walls teams keep hitting. Each is traced to its papers, tracked week
by week, and free to use. Any tagline must sit next to its scope: open within this library's
papers, never open in the world.

Constraints: until 31 May 2027 no URL, page, library, finding or claim is removed or moved;
no pricing, ads, paid sign-ups or company wording; nothing looks more certain than the
evidence (no score bars, gauges or green ticks); health-adjacent libraries always carry their
not-advice note; v1.research-map.com stays frozen.

Research rules that shaped it: one striking real image on load and one bright accent (50 ms
judgments); hero under 40 words and at most two sentences of prose per section (people read
a fraction of the words); premium craft is a trust signal and citations prove the rest; the
demo is the hero; static SVG maps, no WebGL, self-hosted fonts, a 1.5 s LCP budget; motion is
CSS-only and kept to one moment per page.

## Marks

| Mark | Shape and colour | Meaning |
|---|---|---|
| Open question | yellow flag (circle) | a paper asked for follow-up; no later paper in the library gave it |
| Disagreement | vermilion fault line between two diamonds | two papers' findings conflict, confirmed by a hand check |
| Recurring limit | lilac ridge (triangle) | several independent teams hit the same wall |
| Method that might transfer | teal dashed bridge | a method in one region looks related to a problem in another; unverified |

Each dot is a paper placed by how similar its wording is to the others. Contours show where
papers cluster. Marks sit at the papers that produced them. Mark colours never carry text and
never appear without their shape and word. Flag yellow is also the single primary action on a
view: yellow means "go here next".

## Tokens

| Token | Hex | Used for |
|---|---|---|
| `--chart` survey paper | #EDF1EE | light page ground (Prussian text on it: 12.7:1) |
| `--sheet` | #FBFCFA | raised panels (meta text #4D6676 on it: 5.9:1) |
| `--prussian` ink | #0F2C3F | body text, dark buttons, footer |
| `--field` map room | #0D2738 | hero and dark theme ground (#EEF4F2 text on it 13.8:1; #B4C9D4 secondary 9.0:1) |
| `--contour` | #8FB3C7 | terrain lines only |
| `--flag` | #FFD23F | open questions; the one primary button (Prussian label on it 10.0:1) |
| `--fault` | #F2643D | disagreements (glyph and line only); text version #A93514 (5.7:1) |
| `--ridge` | #C9B8FF | recurring limits (glyph only) |
| `--bridge` | #3CC6B4 | methods that might transfer (glyph only) |
| `--note` | #FFF4CC | caveats and not-advice notes (#5E4A06 text on it 7.8:1) |

Old variable names stay as aliases.

## Type: two voices

STIX means the papers are speaking; Archivo means ResearchMap is. Extracted claims are close
to the papers' words but not verbatim, so they are set in STIX without quotation marks and
labelled "Claim, as extracted". Both faces are self-hosted (no request to a third party).

| Role | Face and setting | Size / line height |
|---|---|---|
| Display (home h1 only) | Archivo, width 116, weight 660, tracking -2.8% | 68 / 70 px desktop, 40 / 42 px phone |
| Page title | Archivo, width 106-110, weight 650 | 44-46 / 48 px |
| Section heading | Archivo, width 112, weight 640 | 40 / 43 px |
| Interface and body | Archivo, width 100, weight 400-600 | 16 / 24 px; lead 19 / 28 px |
| Meta | Archivo 400, #4D6676 | 13-14 px |
| The literature (claims, paper titles, future-work items) | STIX Two Text 400 | 17-23 px, line height 1.4 |
| Code and BibTeX only | ui-monospace | 12 px |

## Status vocabulary

One vocabulary on every page, each a glyph plus a word: Open (yellow circle), Partly
addressed (half-filled circle), Addressed (filled circle), Disagreement: real (vermilion
diamond), Set aside (hollow diamond), Not yet checked (dashed circle), Recurring limit
(lilac triangle), No longer listed (dash; page kept with date and reason). Every template uses
the one `Status` component; no page writes its own status wording.

## Layout

- Container 1280 px with 48 px side padding; content starts at 128 px on a 1440 px screen.
- Reading measure 44 rem (about 70 characters) for any STIX block.
- Spacing on a 4 px base: 4, 8, 12, 16, 24, 32, 48, 64; 120 px between home sections, 64 px
  between record sections.
- Radius by hierarchy: 4 px tags, 8 px buttons and notes, 12 px panels, 18 px maps and dialogs,
  full pill for chips.
- Shadows only on things that float: the search box on the hero, the map callout, the palette,
  tooltips.
- Left-aligned everywhere. Nothing centred except the empty-map label.

## Motion

| Moment | Where | What moves | Timing |
|---|---|---|---|
| Survey reveal | home hero | contours draw outward by level, flags plant, the featured flag pings three times, the callout rises | 1.6 s draw, flags at 1.25 s, callout at 1.9 s, then still |
| Evidence trace | question record | the fault line draws between the two claims | 1.2 s, once |
| Terrain morph | library switch | one terrain cross-fades into the next with a view transition | 400 ms |

Everything else moves only in answer to a click or key. Under `prefers-reduced-motion: reduce`
every animation is skipped and the final frame shows.

## Voice and copy rules

Plain verbs, sentence case, active voice. Name things by what users understand. No exclamation
marks, no "AI-powered", no "revolutionary", no all-caps labels, no arrows appended to links.
Write as few words as the page can carry and keep every claim's scope attached. The hero holds
under 50 words; no other home section has more than two sentences of prose. Every "open"
carries its scope ("open within this library", "no later paper here followed it up"), never
"unanswered by science". Extracted text is labelled "as extracted" and never wrapped in
quotation marks. Numbers are figures read from data files. Dates are "9 December 2026" in
prose, "9 Dec 2026" in tight UI. Empty and error states say what happened and what to do:
"Quantum error correction isn't on the map yet" and "Ask for this field"; never "Oops" or "No
results found".

| Internal term | What visitors see |
|---|---|
| Orphaned future work | Open question |
| Unresolved contradiction | Disagreement |
| Persistent limitation | Recurring limit |
| Structural hole, method transfer | Method that might transfer |
| Corpus | Library |
| Abstract-only | Summary only |
| Audit verdict genuine / artifact / duplicate | Disagreement: real / Set aside (different measures) / Set aside (duplicate) |
| Retired | No longer listed |

| Button | After it is used |
|---|---|
| Check it | Results heading "What Diet & mortality holds on 'alcohol'" |
| Watch | Watching (button stays pressed); home shows "Questions you watch" |
| Cite | Copied BibTeX |
| Share | Link copied; the share card is attached automatically |
| Print as a brief | The browser's print dialog with the brief layout |
| Ask for this field | An email draft opens with the topic filled in |

## Pages (every screen keeps its current URL)

**Home.** In five seconds it says what ResearchMap is, proves it with a real result, and gets
a first search.

1. Hero (920 px, map room). Nav: Libraries, Questions, Briefs, Accuracy, Method, the Research
   preview tag (links to Accuracy), the search button with its key hint, a theme switch.
   Headline "Is your research question still open?", one sentence, the search box with a
   sample question as placeholder and a yellow "Check it" button, three topic chips, a scope
   line (papers and fields, "Redrawn weekly, last on <date>").
2. The live map fills the right of the hero: one library's terrain, italic region labels, a
   legend. One flag is featured with a callout: "Open since <year>", the future-work item, how
   many later papers came close and that none followed it up, hollow dots, "See the evidence".
   Library pills along the bottom swap the terrain.
3. What the map marks: the four kinds with their counts across all libraries, and one specimen
   panel (a disagreement shown as two claims split by a fault line).
4. Built to be checked: three proofs, each with a small visual: sentence to rule to mark; an
   abstract sentence with the extracted part highlighted; a big "0" for an empty
   disagreement check where one exists.
5. The map is redrawn every week: the four latest real events from question histories, then
   the Watch bar.
6. Fields mapped so far: terrain tiles drawn from each library, with counts, plus "Your field
   isn't here yet?" as the last tile.

The featured question is drawn by code from `highlights.json` each week and labelled as not a
ranking. Every number is read from `site-facts.json`. On a phone the map becomes a 300 px strip
under the search, the callout sits below it, and the kinds become a swipeable chip row.

**Search results.** Search box with the query; scope line "Searched in your browser: [library,
N papers] - Other libraries: no strong match"; the library pill lists other libraries with
their match counts. Filter pills with counts: All, Disagreements, Open questions, Set aside.
The library's not-advice note when health-adjacent. Results grouped by kind, set-aside items
last and greyed. Matched words get a yellow underline marker. A sticky map on the right rings
the region where matches sit; hovering a result pulses its mark. Keep the existing search
gate (in-domain, borderline, out-of-domain, with the breadth rule).

**Not on the map yet.** An out-of-scope search ends in a request. The headline repeats the
query ("<query> isn't on the map yet"), one sentence says why nothing is guessed, and the
primary button opens a pre-filled email: "Ask for this field". A blank, faded terrain labelled
"unsurveyed" sits beside it. Weak matches from unrelated libraries are never shown.

**Question record, disagreement.** Breadcrumbs with the record id. Status line naming who
checked it and when. Title. Facts strip: first seen, last change, papers in the library,
papers citing both. Actions: Watch (primary), Cite, Share, Print as a brief. Not-advice note
where it applies. Face-off panel: Paper A and Paper B, each with year, "Full text read" or
"Summary only", the claim as extracted in STIX, then the paper title, venue and DOI; the fault
line draws between them on load. How the two studies differ: the explainer table from
`explainers/*.json` (hovering a cell shows the sentence it came from). Two verdicts side by
side, never merged: the hand check and the code label. Where to read next: the most-cited
papers that cite both, with the OpenAlex date. Right rail: dated History (with a dashed "every
week, rechecked" entry), How we know, Possibly related (proposed by code, never merged), Cite
this page with BibTeX and RIS. `/gap/<slug>/` pages stay live and link to `/q/<id>/`.

**Question record, open question (phone-first).** Status "Open: no later paper here followed
it up", the label "Future-work item, as extracted from a <year> paper", the item itself in
STIX as the title, a facts grid (asked in <year>, first seen, later papers that came close,
how many followed it up). The follow-up check panel shows the hollow dots and states the
check's measured precision from the data, linking to the measurement. Then the papers, "Read
this before relying on it" caveats, history, and a bottom bar with Watch, Cite and Share.

**Library map.** Library pills, title, one-line blurb, "Papers as .bib" and "List every
question", the not-advice note. The map takes two-thirds of the width, with toggles per kind
(counts on each), zoom, a tooltip beside the selected fault line, and the caption "Each dot is
one of N papers" plus how positions are made. Side column: what was read (papers, how many in
full text, as figures), marks by kind, recent dated changes.

**Accuracy.** Opens with the verdict in 76 px type: "Not yet validated." A stamp card beside
it summarises four facts. Then four blocks, each headed by a plain question: the ranking test
as a dot plot with 95% intervals; the hand-audited disagreements as a count per verdict; the
registered expert benchmark rules, each "Not yet run"; and the not-yet-measured list from
`accuracy.json`. (No filled bars: this site shows no bars or gauges.)

**Command palette.** Opens on Cmd K, Ctrl K or "/". Searches questions, papers, libraries,
briefs and actions in one list, grouped, with keyboard hints and "Runs in your browser.
Nothing is sent." It includes the theme switch.

**Share card.** A 1200x630 image per question made at build time: its status, the question in
STIX, the follow-up fact, the library scope, the wordmark and the short URL, over a crop of the
library's terrain with its flag lit. Always light.

**Icon.** Two concentric, slightly irregular contour rings like a topographic map, one
off-white (#EEF4F2) stroke on a deep Prussian (#0D2738) rounded square, with one small solid
signal-yellow (#FFD23F) dot on the outer ring at the upper right like a survey flag. No
gradients, no shadows, no text; crisp at 16 px.

## Code the spec gives

### Terrain build step (`tools/terrain/build_terrain.py`, run after the export)

```python
import json, numpy as np
from scipy.stats import gaussian_kde
from skimage import measure
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.manifold import TSNE
from sklearn.cluster import KMeans
W, H = 1000.0, 620.0
def layout(texts):
    X = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2,
                        max_df=0.6, sublinear_tf=True).fit_transform(texts)
    Z = TruncatedSVD(n_components=40, random_state=7).fit_transform(X)
    Y = TSNE(2, perplexity=14, init="pca", random_state=7).fit_transform(Z)
    Y = (Y - Y.min(0)) / (Y.max(0) - Y.min(0))
    # terrain leans right so the hero copy sits on open ground
    return np.column_stack([W * (0.40 + 0.52 * Y[:, 0]), H * (0.12 + 0.76 * Y[:, 1])])
def contours(pos, levels=(.06, .12, .2, .29, .39, .5, .62, .75, .88)):
    kde = gaussian_kde(pos.T, bw_method=0.16)
    gx, gy = np.mgrid[0:W:4, 0:H:4]
    z = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
    z /= z.max()
    out = []
    for i, lv in enumerate(levels):
        for c in measure.find_contours(z, lv):
            if len(c) >= 12:
                out.append({"level": i, "pts": (c[::3] * 4).round(1).tolist()})
    return out  # smoothed to SVG paths with Catmull-Rom in the renderer
def regions(pos, X, terms, k=6):
    km = KMeans(k, n_init=10, random_state=7).fit(pos)
    return [{"x": float(pos[km.labels_ == c, 0].mean()),
             "y": float(pos[km.labels_ == c, 1].mean()),
             "label": " · ".join(terms[np.asarray(X[km.labels_ == c].mean(0)).ravel().argsort()[::-1][:2]])}
            for c in range(k)]
# writes <library>/terrain.json: papers[x,y], contours, regions, marks
```

Region labels are each cluster's top terms, made by code, never hand-written. If per-paper
claim embeddings are available at build time, their mean can replace TF-IDF; either way the
caption says how position was made. Fixed seeds keep the layout stable (and see correction 2:
positions are also persisted, never re-laid-out).

### Terrain component (server-rendered SVG)

An `<svg role="img">` with `viewBox` from the data, one `<path pathLength="1">` per contour
(animation delay by level; stroke opacity and width rise with level), `<circle>` per paper,
`<text>` per region, and one `<a href="/q/<id>/">` per mark with the mark glyph and an
`aria-label` of "<kind>: <title>". The same marks are listed under the map as a plain list for
screen readers and phones.

### Survey reveal (CSS only)

```css
@keyframes draw  { from { stroke-dashoffset: 1 } to { stroke-dashoffset: 0 } }
@keyframes plant { from { transform: scale(0) } to { transform: scale(1) } }
@keyframes ping  { 0% { transform: scale(1); opacity: .9 } 100% { transform: scale(3.4); opacity: 0 } }
@keyframes rise  { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: none } }
@media (prefers-reduced-motion: no-preference) {
  .animate .terrain .draw { stroke-dasharray: 1; stroke-dashoffset: 1;
    animation: draw 1.6s cubic-bezier(.2,0,0,1) forwards; }
  .animate .terrain .flag circle:first-child { transform-box: fill-box; transform-origin: center;
    animation: plant .45s cubic-bezier(.2,0,0,1) 1.25s both; }
  .animate .terrain .ping { transform-box: fill-box; transform-origin: center;
    animation: ping 1.6s ease-out 2s 3 both; }          /* three pings, then still */
  .animate .callout { animation: rise .5s cubic-bezier(.2,0,0,1) 1.9s both; }
}
```

### Fault line and face-off

Claim A, an SVG zigzag, Claim B. The path is drawn once on load.

```html
<svg class="fault" viewBox="0 0 26 300" preserveAspectRatio="none" aria-hidden="true">
  <path class="trace" pathLength="1" fill="none" stroke="var(--fault)" stroke-width="2.2"
    d="M13 0 L13 50 L6 62 L20 76 L6 90 L20 104 L6 118 L20 132 L6 146 L20 160 L6 174 L20 188 L6 202 L13 214 L13 300" />
</svg>
```

A claim shows "Claim, as extracted" above the STIX text (never quotation marks), then the paper
title, venue, year, DOI and a "Full text read" or "Summary only" tag.

### Status component

```ts
export const STATUS = {
  open:      { word: "Open",             glyph: "circle",       fill: "var(--flag)" },
  partly:    { word: "Partly addressed", glyph: "half",         fill: "var(--prussian)" },
  addressed: { word: "Addressed",        glyph: "dot",          fill: "var(--prussian)" },
  real:      { word: "Disagreement: real", glyph: "diamond",    fill: "var(--fault)" },
  setAside:  { word: "Set aside",        glyph: "diamond-open", fill: "none" },
  unchecked: { word: "Not yet checked",  glyph: "circle-dash",  fill: "none" },
  limit:     { word: "Recurring limit",  glyph: "triangle",     fill: "var(--ridge)" },
  retired:   { word: "No longer listed", glyph: "dash",         fill: "none" },
} as const;
```

### Watch a question (no account)

Browser-only; nothing leaves the device. `localStorage` key `rm.watch.v1`, a map from question
id to `{ since: "YYYY-MM-DD" }`; `toggleWatch(qid)` adds or removes; `changesSince()` fetches
each watched question's history and keeps events dated after `since`. The home page's weekly log
leads with "N questions you watch changed" when it applies. Private-mode storage failure is a
no-op.

### Library switch with a view transition

```ts
function showLibrary(slug: string) {
  const swap = () => setLibrary(slug);
  if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) return swap();
  document.startViewTransition(() => flushSync(swap));
}
```

```css
.terrain { view-transition-name: terrain; }
::view-transition-old(terrain), ::view-transition-new(terrain) { animation-duration: 400ms; }
```

### Highlighter marker

```css
mark.hit { background: linear-gradient(transparent 58%, #FFE58A 58%); color: inherit; }
```

Used for search matches and for the extracted part of a source sentence.

## Build plan (in order)

| Step | Done when |
|---|---|
| 1 Tokens and type: Survey tokens in `globals.css` (old names kept as aliases), Archivo and STIX Two Text self-hosted, one Status component | every page renders in the new palette; axe still 0 violations |
| 2 Terrain: `tools/terrain/build_terrain.py` in the weekly-grow workflow after export; Terrain component | one terrain.json per library, each under 60 KB gzipped; same layout on two runs |
| 3 Home rebuilt as specified | Lighthouse mobile LCP under 1.5 s; reduced motion shows the final frame |
| 4 Question record: face-off, explainer table, two verdicts, read next, history, cite | every audit template passes at 390 and 1440 px, light and dark |
| 5 Search, not-on-the-map state, command palette, library map | an out-of-scope query ends at "Ask for this field" |
| 6 Accuracy page, share cards, Watch | share cards render for every question; Watch survives a reload |
| 7 Full QA | every check below passes |

## Checks that must pass before anything ships

- `tools/claims/guard.py`: every claim still appears at its URL. The claims list is never
  edited here; sentences it checks stay on their pages.
- `backend/tests/api/test_frozen_urls.py` and the frozen sitemap: every URL still answers.
- `test_public_surface.py`: terrain files and share images contain no pipeline or money keys.
- `scripts/nojs-check.mjs`: the hero headline, search form and example question read without
  JavaScript.
- `tools/qa/design_audit.py`: 0 axe violations, no horizontal overflow at 390 px.
- No page shows pricing, ads, sign-ups or company wording before 31 May 2027.

## Performance budgets

| Measure | Budget |
|---|---|
| Largest Contentful Paint, mid-range phone on 4G | under 1.5 s (the headline, not the map) |
| JavaScript on the home page | under 120 KB gzipped |
| Each terrain SVG | under 60 KB gzipped |
| Cumulative Layout Shift | under 0.05 |
| Fonts | two latin subsets, preloaded |

## What to measure after launch

Anonymous page views only, no cookies; searches and watches are never measured (they stay in
the browser). Take two weeks as the baseline before setting targets: question records opened
per home view, library requests per week, visits from shared links, accuracy page views, Core
Web Vitals.
