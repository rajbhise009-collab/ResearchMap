"use client";
// The library a search is limited to: its name, what it covers, the health note where it has one (shown before any
// result) and "how this library was built". Compact, under the search box on the home page. Searching covers every
// library until the reader picks one (Ask.tsx, "Search in"), so without a pick there is no card.
import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useLibraries } from "./LibrarySwitcher";
import { LIBRARY_EVENT } from "../../lib/activeLibrary";
import type { SiteFactsLibrary } from "../../lib/types";
const LibrarySummary = dynamic(() => import("./LibrarySummary"), { ssr: false });

export default function LibraryCard({ facts }: { facts: SiteFactsLibrary[] }) {
  const libraries = useLibraries();
  const [slug, setSlug] = useState<string | null>(null);
  useEffect(() => {
    const read = () => setSlug(new URLSearchParams(window.location.search).get("lib"));
    read();
    window.addEventListener(LIBRARY_EVENT, read);
    window.addEventListener("popstate", read);
    return () => { window.removeEventListener(LIBRARY_EVENT, read); window.removeEventListener("popstate", read); };
  }, []);
  const current = libraries?.libraries.find((l) => l.slug === slug);
  if (!current) return null;
  const fact = facts.find((f) => f.slug === current.slug);
  return (
    <aside className="about-card lib-card" aria-label="About the selected library">
      <div className="lib-card-head">
        <span className="lib-card-label">Searching in</span>
        <span className="lib-card-name">{current.name}</span>
      </div>
      {current.not_advice_note && (
        <p className="not-advice card-note" role="note"><strong>Note:</strong> {current.not_advice_note}</p>
      )}
      {fact ? <LibrarySummary fact={fact} /> : null}
    </aside>
  );
}
