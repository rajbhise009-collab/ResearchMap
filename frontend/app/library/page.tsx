import "../components/pages.css";   // styles for every page except home (first paint)
import { getLanguage, getSiteFacts } from "../../lib/data";
import LibraryPageClient from "./LibraryPageClient";
import { pageMeta } from "../../lib/meta";
import DocLayout from "../components/DocLayout";
import LibraryMap from "../components/LibraryMap";
import { defaultLibrary, libraryBundle, librarySlugs } from "../../lib/libraryBundle";
import FollowChoice from "./FollowChoice";

export const metadata = pageMeta({
  title: "The library: subjects and their papers",
  description: "What is in each library, how much of each paper was read, and how we checked our own work.",
  path: "/library/",
});

// The static HTML carries the default library in full; ?lib=<slug> (or the
// reader's stored choice) switches to that library once the page runs.
export default function LibraryPage() {
  // The map comes first here too, as on /library/<slug>/: the Libraries tab used to open without it, so the map was
  // only reachable from the home page's "Open the full map". Its pills open each library's own page.
  return (
    <>
      <FollowChoice slugs={librarySlugs()} fallback={defaultLibrary().slug} />
      <div className="lib-wide"><LibraryMap slug={defaultLibrary().slug} /></div>
      <DocLayout>
        <LibraryPageClient lang={getLanguage()} facts={getSiteFacts().libraries}
                           initial={libraryBundle(defaultLibrary())} heroless />
      </DocLayout>
    </>
  );
}
