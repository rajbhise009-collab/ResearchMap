import "../../components/pages.css";
import type { Metadata } from "next";
import { getLanguage, getSiteFacts } from "../../../lib/data";
import LibraryPageClient from "../LibraryPageClient";
import { pageMeta, clip } from "../../../lib/meta";
import DocLayout from "../../components/DocLayout";
import LibraryMap from "../../components/LibraryMap";
import RecordLinks from "../../components/RecordLinks";
import { SectionCrumbsLd } from "../../components/CrumbsLd";
import Link from "next/link";
import { firstRecords, leadsWithoutRecord } from "../../../lib/related";
import { libraryBundle, libraryBySlug, librarySlugs } from "../../../lib/libraryBundle";

export function generateStaticParams() {
  return librarySlugs().map((slug) => ({ slug }));
}

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const params = await props.params;
  const lib = libraryBySlug(params.slug);
  if (!lib) return {};
  const tail = lib.not_advice_note ? " Research-literature analysis, not dietary or medical advice." : "";
  return pageMeta({
    title: `${lib.name}: what ${lib.n_papers} papers leave open`, ownWords: true,
    description: clip(`Open questions, disagreements and recurring limits in ${lib.n_papers} papers, each linked to its sources. `
      + "How much of each paper was read.", 158 - tail.length) + tail,
    path: `/library/${lib.slug}/`,
    librarySlug: lib.slug,
  });
}

// One library, rendered in full at build time (readable without JavaScript).
export default async function OneLibraryPage(props: { params: Promise<{ slug: string }> }) {
  const params = await props.params;
  const lib = libraryBySlug(params.slug)!;
  const first = firstRecords(lib.slug), leads = leadsWithoutRecord(lib.slug);
  return (
    <>
      <SectionCrumbsLd section="library" heading={lib.name} path={`/library/${lib.slug}/`} />
      <div className="lib-wide">
        <LibraryMap slug={lib.slug} />
        {first.length > 0 && (
          <section className="block" aria-labelledby="first-h">
            <h2 id="first-h">Records to read first</h2>
            <p className="small muted">Disagreements that stand come first, then open questions and recurring limits.</p>
            <RecordLinks items={first} />
          </section>
        )}
      </div>
      <DocLayout>
        <LibraryPageClient lang={getLanguage()} facts={getSiteFacts().libraries}
                           initial={libraryBundle(lib)} fixed heroless />
        {leads.length > 0 && (
          <section className="block" aria-labelledby="leads-h">
            <h2 id="leads-h">Leads with no question record</h2>
            <p className="small muted">Most are methods that might transfer, which the AI check set aside. They are not counted as results.</p>
            <ul className="small">{leads.map((x) => <li key={x.slug}><Link prefetch={false} href={`/gap/${x.slug}/`}>{x.title}</Link></li>)}</ul>
          </section>
        )}
      </DocLayout>
    </>
  );
}
