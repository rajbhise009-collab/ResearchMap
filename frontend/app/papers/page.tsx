import "../components/pages.css";   // styles for every page except home (first paint)
import { getLanguage, getLibraries, readFromLibrary } from "../../lib/data";
import PapersPageClient from "./PapersPageClient";
import { pageMeta } from "../../lib/meta";
import { doiUrl, bareDoi } from "../../lib/doi";
import type { PaperSummary } from "../../lib/types";

export const metadata = pageMeta({
  title: "Papers",
  description: "Every paper in the selected library, with what each one claims, the limits it states and what it suggests should be studied next.",
  path: "/papers/",
});

type PapersFile = { total: number; items: PaperSummary[] };

// The default library's paper list is rendered here at build time (complete
// without JavaScript, nothing "loading"); the page then switches to the
// reader's own library if it is another one. The other libraries' lists are
// in the page too, inside <noscript>, so a reader without JavaScript (and a
// crawler reading the raw HTML) can see every paper, each under its library's
// name and, where it has one, its note (not advice) first.
export default function PapersPage() {
  const manifest = getLibraries();
  const libs = manifest.libraries;
  const def = libs.find((l) => l.slug === manifest.default_slug) ?? libs[0];
  // The list rows do not show the abstract excerpt (search rows do), so it is left out of the page's own copy.
  const file = readFromLibrary<PapersFile>(def, "papers.json");
  const initial = { data: { ...file, items: file.items.map(({ excerpt: _e, ...p }) => p) }, library: def };
  const others = libs.filter((l) => l.slug !== def.slug)
    .map((l) => ({ lib: l, papers: readFromLibrary<PapersFile>(l, "papers.json").items }));
  return (
    <>
      <PapersPageClient lang={getLanguage()} initial={initial} />
      <noscript>
        <section aria-label="The other libraries">
          <h2>The papers in the other libraries</h2>
          {others.map(({ lib, papers }) => (
            <div key={lib.slug}>
              <h3><a href={`/library/${lib.slug}/`}>{lib.name}</a> ({papers.length} papers)</h3>
              {lib.not_advice_note && <p className="not-advice" role="note"><strong>Note:</strong> {lib.not_advice_note}</p>}
              <ul>
                {papers.map((p) => (
                  <li key={p.wid}>
                    <a href={`/paper/${p.wid}/?lib=${lib.slug}`}>{p.title}</a>
                    {" "}({[p.year, p.venue, p.abstract_only ? "Summary only" : "Full text read"].filter(Boolean).join(", ")}
                    {doiUrl(p.doi) && <>, <a href={doiUrl(p.doi) ?? undefined}>doi:{bareDoi(p.doi)}</a></>})
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      </noscript>
    </>
  );
}
