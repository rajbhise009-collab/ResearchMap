import "../components/pages.css";   // styles for every page except home (first paint)
import { getLanguage, getLibraries, readFromLibrary } from "../../lib/data";
import PapersPageClient from "./PapersPageClient";
import { pageMeta } from "../../lib/meta";
import { FIRST_ROWS, mergePapers, pickPapers } from "../../lib/papersList";
import type { PaperSummary } from "../../lib/types";

export const metadata = pageMeta({
  title: "All papers, and how much of each was read",
  description: "Every paper in every library, newest first, with what was read of each one. Filter by library, by what was read, or by words in the title.",
  path: "/papers/",
});

// Every paper on the site, newest first. The first rows and the true totals are drawn at build time; the browser reads
// the libraries' own lists (papers.json, one file each) only when the reader asks for more, filters, sorts or picks a
// library. Without JavaScript: the first rows, and a link to each library's full list (/papers/<slug>/).
export default function PapersPage() {
  const libs = getLibraries().libraries;
  const lists = libs.map((l) => ({ slug: l.slug, items: readFromLibrary<{ items: PaperSummary[] }>(l, "papers.json").items }));
  const all = mergePapers(lists);
  const first = pickPapers(all, { source: "all", sort: "listed", find: "", all: true }).slice(0, FIRST_ROWS);
  return (
    <>
      <PapersPageClient lang={getLanguage()} first={first} total={all.length} abstractOnly={all.filter((p) => p.abstract_only).length}
        libs={libs.map((l, i) => ({ slug: l.slug, name: l.name, short_name: l.short_name, n_papers: l.n_papers,
                                 n_summary: lists[i].items.filter((p) => p.abstract_only).length,
                                 snapshot_path: l.snapshot_path, not_advice_note: l.not_advice_note ?? null }))} />
      <section className="block papers-by-lib" aria-labelledby="papers-by-lib">
        <h2 id="papers-by-lib">Each library&apos;s full list</h2>
        <ul>{libs.map((l) => <li key={l.slug}><a href={`/papers/${l.slug}/`}>{l.name}</a> <span className="small muted">{l.n_papers} papers</span></li>)}</ul>
        <p className="small muted">A paper in two libraries is in both lists, and counts once in the total above.</p>
      </section>
    </>
  );
}
