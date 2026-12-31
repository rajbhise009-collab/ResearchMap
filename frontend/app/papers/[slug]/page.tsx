import "../../components/pages.css";
import type { Metadata } from "next";
import { getLibraries, readFromLibrary } from "../../../lib/data";
import { pageMeta, clip } from "../../../lib/meta";
import LibraryNote from "../../components/LibraryNote";
import { OA_NOTE } from "../../../lib/authors";
import PaperLine from "../PaperLine";
import { SectionCrumbsLd } from "../../components/CrumbsLd";
import type { PaperSummary } from "../../../lib/types";

const libOf = (slug: string) => getLibraries().libraries.find((l) => l.slug === slug)!;

export function generateStaticParams() { return getLibraries().libraries.map((l) => ({ slug: l.slug })); }

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const params = await props.params;
  const lib = libOf(params.slug);
  return pageMeta({
    title: `Papers: ${lib.name}`, path: `/papers/${lib.slug}/`, librarySlug: lib.slug,
    description: clip(`All ${lib.n_papers} papers in the ${lib.name} library, with authors, year, DOI and whether the full text or only the summary was read.`),
  });
}

// One library's papers, all of them, as plain links: complete without JavaScript.
export default async function LibraryPapersPage(props: { params: Promise<{ slug: string }> }) {
  const params = await props.params;
  const lib = libOf(params.slug);
  const items = readFromLibrary<{ items: PaperSummary[] }>(lib, "papers.json").items;
  const abstractOnly = items.filter((p) => p.abstract_only).length;
  return (
    <>
      <SectionCrumbsLd section="papers" heading={`Papers: ${lib.name}`} path={`/papers/${lib.slug}/`} />
      <div className="hero page-head">
        <h1>Papers: {lib.name}</h1>
        <p className="lede">All {items.length} papers in this library. For {abstractOnly} of them we only had the summary; those are marked.</p>
      </div>
      <LibraryNote note={lib.not_advice_note} />
      <p><a href={`/papers/?lib=${lib.slug}`}>Filter, sort or export this list</a> · <a href={`/library/${lib.slug}/`}>About this library</a> · <a href="/papers/">Papers in every library</a></p>
      <p className="small muted">“Free to read”: {OA_NOTE}</p>
      <div className="page-main">{items.map((p) => <PaperLine key={p.wid} p={p} lib={lib.slug} note={false} />)}</div>
    </>
  );
}
