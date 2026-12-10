"use client";
// The library being searched: its name, what it covers, the health note where it has one (shown before any
// result) and "how this library was built". Compact, under the search box on the home page.
import { useLibraries, useCurrentLibrary, LibrarySwitcher } from "./LibrarySwitcher";
import dynamic from "next/dynamic";
const LibrarySummary = dynamic(() => import("./LibrarySummary"), { ssr: false });
import type { SiteFactsLibrary } from "../../lib/types";

export default function LibraryCard({ facts }: { facts: SiteFactsLibrary[] }) {
  const libraries = useLibraries();
  const current = useCurrentLibrary(libraries);
  const fact = current ? facts.find((f) => f.slug === current.slug) : undefined;
  return (
    <aside className="about-card lib-card" aria-label="About the selected library">
      <dl>
        <div><dt>Searching the library on</dt><dd>{current?.name ?? "…"}</dd></div>
      </dl>
      <LibrarySwitcher />
      {current?.not_advice_note && (
        <p className="not-advice card-note" role="note"><strong>Note:</strong> {current.not_advice_note}</p>
      )}
      {fact ? <LibrarySummary fact={fact} /> : null}
    </aside>
  );
}
