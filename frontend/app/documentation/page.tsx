import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../../lib/meta";
import { getLabelsSummary } from "../../lib/records";
import { STATUS } from "../../lib/status";
import { KINDS, KIND_ORDER } from "../../lib/kinds";
import { Glyph } from "../components/Glyph";
import { PageHeader, StatusLabel, InfoState, ROLE_OF_KIND } from "../components/ui-kit";
import Fold from "../components/Fold";

export const metadata: Metadata = pageMeta({
  title: "Documentation: a guide to every screen",
  description: "How to search a library, read a question record, use the evidence explorer and matrix, save and export, and what every status and label means.",
  path: "/documentation/",
});

export default function Docs() {
  const labels = getLabelsSummary();
  return (
    <div className="docs-page">
      <PageHeader kicker="Documentation" title="How to use ResearchMap"
        lede={<>A short guide to every screen, and what each word on them means. For how results are made, read the{" "}
          <Link prefetch={false} href="/method/">methodology</Link>; for how often they are right, read <Link prefetch={false} href="/accuracy/">accuracy</Link>.</>} />
      <Fold scope=".docs-page" open={0} />
      <section className="pg-sec" aria-labelledby="d-start"><h2 id="d-start" className="fold-open">Getting started</h2>
        <ol className="doc-steps">
          <li><strong>Choose a library.</strong> Each library is one subject. Results come only from its papers; nothing outside it is searched.</li>
          <li><strong>Search it.</strong> Type a question on the <Link prefetch={false} href="/library/">library page</Link> or press <kbd>⌘</kbd> <kbd>K</kbd> (<kbd>Ctrl</kbd> <kbd>K</kbd>) anywhere.
            Small typos are corrected openly, with a link to search exactly what you typed. When the library holds nothing on it, the page says so.</li>
          <li><strong>Open a record.</strong> Each question record shows its status, why it has that status, the papers and claims behind it, and a dated history.</li>
          <li><strong>Save what matters.</strong> Watch a question, save a paper or a search. It stays in this browser; see <Link prefetch={false} href="/saved/">Saved</Link>.</li>
        </ol>
      </section>
      <section className="pg-sec" aria-labelledby="d-screens"><h2 id="d-screens">The screens</h2>
        <dl className="doc-dl">
          <div><dt><Link prefetch={false} href="/overview/">Overview</Link></dt><dd>Where you left off (from this browser), every library, and the newest dated changes.</dd></div>
          <div><dt><Link prefetch={false} href="/library/">Libraries</Link></dt><dd>One library&rsquo;s search, its map of papers and its results.</dd></div>
          <div><dt><Link prefetch={false} href="/explore/">Explore evidence</Link></dt><dd>A coverage map: counts by library of each kind of result, text read, and reported limitations. Empty means none in that library.</dd></div>
          <div><dt><Link prefetch={false} href="/matrix/">Evidence matrix</Link></dt><dd>Papers by findings for one library: which papers a finding rests on and where they disagree. Sort, filter, search; a card list on a phone.</dd></div>
          <div><dt><Link prefetch={false} href="/questions/">Questions</Link></dt><dd>Every question record across all libraries, filterable by library, kind and status. Filters stay in the address; what you type does not.</dd></div>
          <div><dt><Link prefetch={false} href="/papers/">Papers</Link></dt><dd>Every paper in a library, and for each what was extracted, what was not, and the nearest source sentence for each claim.</dd></div>
          <div><dt><Link prefetch={false} href="/briefs/">Proposal check</Link></dt><dd>Describe a research idea; see what in the library is still open, disputed or keeps going wrong near it.</dd></div>
        </dl>
      </section>
      <section className="pg-sec" aria-labelledby="d-kinds"><h2 id="d-kinds">Kinds of result</h2>
        <dl className="doc-dl">
          {KIND_ORDER.map((k) => (
            <div key={k}><dt><StatusLabel role={ROLE_OF_KIND[k]}>{KINDS[k].one}</StatusLabel></dt><dd>{KINDS[k].blurb}</dd></div>
          ))}
        </dl>
      </section>
      <section className="pg-sec" aria-labelledby="d-status"><h2 id="d-status">Statuses</h2>
        <dl className="doc-dl">
          {Object.entries(STATUS).map(([k, s]) => (
            <div key={k}><dt><span className="status"><Glyph shape={s.shape} /> {s.word}</span></dt><dd>{s.explain}</dd></div>
          ))}
        </dl>
      </section>
      <section className="pg-sec" aria-labelledby="d-labels"><h2 id="d-labels">Verification labels</h2>
        <dl className="doc-dl">
          {/* a label that says "validated" is named inside a sentence that says no item has it (the validated-claims rule) */}
          {labels.names.map((n, i) => <div key={i}><dt>{/validated/i.test(n) ? <><strong>Independent validation</strong> (no item has it yet)</> : <strong>{n}</strong>}</dt><dd>{labels.definitions[n]}</dd></div>)}
        </dl>
        {labels.pending_note && <p className="small muted">{labels.pending_note}</p>}
      </section>
      <section className="pg-sec" aria-labelledby="d-info"><h2 id="d-info">What a paper page says about each field</h2>
        <dl className="doc-dl">
          <div><dt><InfoState state="reported" /></dt><dd>Something was extracted for this field.</dd></div>
          <div><dt><InfoState state="missing">Not reported</InfoState></dt><dd>Nothing was extracted. It does not mean the paper never mentions it.</dd></div>
          <div><dt><InfoState state="missing">Not extracted</InfoState></dt><dd>The reading behind this field has not run on this paper yet (the study details: population, exposure, outcomes and the rest).</dd></div>
          <div><dt><InfoState state="unverified">Not accepted</InfoState></dt><dd>The model gave a value, but the sentence it quoted was not found in the text it read, so the value is not shown.</dd></div>
          <div><dt><InfoState state="unverified" /></dt><dd>Extracted by a language model; nobody has checked it against the paper by hand.</dd></div>
        </dl>
        <p className="small">Authors and <strong>Free copy</strong> come from OpenAlex, as it lists them. <strong>Free copy</strong> says a free
          version of the paper exists online; <strong>Text read</strong> says what ResearchMap read (the full text or the abstract only).
          They are different facts. The line under a paper in search results is the opening of its abstract, copied.</p>
      </section>
      <section className="pg-sec" aria-labelledby="d-keys"><h2 id="d-keys">Keyboard</h2>
        <dl className="doc-dl">
          <div><dt><kbd>⌘</kbd> <kbd>K</kbd> or <kbd>Ctrl</kbd> <kbd>K</kbd></dt><dd>Search, or jump to any page, library or record (type a record id such as Q followed by seven characters).</dd></div>
          <div><dt><kbd>↑</kbd> <kbd>↓</kbd> <kbd>Enter</kbd></dt><dd>Move through results and open one.</dd></div>
          <div><dt><kbd>Esc</kbd></dt><dd>Close the search, a menu, or the details panel on a phone.</dd></div>
        </dl>
      </section>
      <section className="pg-sec" aria-labelledby="d-export"><h2 id="d-export">Saving and exporting</h2>
        <p>Saved questions, papers and searches stay in this browser. The <Link prefetch={false} href="/saved/">Saved</Link> page renames, deletes and exports them as JSON or CSV.
          Paper pages export citations (BibTeX, RIS). Every file is made in your browser; nothing is uploaded. See <Link prefetch={false} href="/privacy/">Privacy</Link>.</p>
      </section>
      <section className="pg-sec" aria-labelledby="d-limits"><h2 id="d-limits" className="fold-open">Limits to keep in mind</h2>
        <ul>
          <li>Results come only from the papers in a library; an absence means none in that library, not none anywhere.</li>
          <li>Language models extract the claims; they can misread a paper. Ordinary code decides what is open, disputed or recurring.</li>
          <li>It is not yet validated by anyone outside the project. It is a starting point for reading, not a verdict.</li>
        </ul>
      </section>
    </div>
  );
}
