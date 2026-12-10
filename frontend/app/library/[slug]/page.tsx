import "../../components/pages.css";
import type { Metadata } from "next";
import { getLanguage, getSiteFacts } from "../../../lib/data";
import LibraryPageClient from "../LibraryPageClient";
import { pageMeta, clip } from "../../../lib/meta";
import DocLayout from "../../components/DocLayout";
import LibraryMap from "../../components/LibraryMap";
import { libraryBundle, libraryBySlug, librarySlugs } from "../../../lib/libraryBundle";

export function generateStaticParams() {
  return librarySlugs().map((slug) => ({ slug }));
}

export function generateMetadata({ params }: { params: { slug: string } }): Metadata {
  const lib = libraryBySlug(params.slug);
  if (!lib) return {};
  const tail = lib.not_advice_note ? " Research-literature analysis, not dietary or medical advice." : "";
  return pageMeta({
    title: `${lib.name}: the library`,
    description: clip(`What is in the ${lib.name} library (${lib.n_papers} papers), how much of each paper was read, `
      + "and what the tool found.", 158 - tail.length) + tail,
    path: `/library/${lib.slug}/`,
    librarySlug: lib.slug,
  });
}

// One library, rendered in full at build time (readable without JavaScript).
export default function OneLibraryPage({ params }: { params: { slug: string } }) {
  const lib = libraryBySlug(params.slug)!;
  return (
    <>
      <div className="lib-wide"><LibraryMap slug={lib.slug} /></div>
      <DocLayout>
        <LibraryPageClient lang={getLanguage()} facts={getSiteFacts().libraries}
                           initial={libraryBundle(lib)} fixed heroless />
      </DocLayout>
    </>
  );
}
