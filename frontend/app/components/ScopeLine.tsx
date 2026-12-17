"use client";
// The scope line under search results: which library was searched, and how many results each other library holds for
// the same words, each a link that switches library in place and runs the same words there (the words never go into
// the address). Counts come from the other libraries' own indexes, read in this browser.
import { useEffect, useState } from "react";
import { getLibraries } from "../../lib/prefetch";
import { otherLibraryCounts, type OtherLib } from "../../lib/otherLibraries";
import { handOffQuery } from "../../lib/handoff";
import { LIBRARY_EVENT } from "../../lib/activeLibrary";
import { storageSet, LIBRARY_KEY } from "../../lib/storage";

/** Switch library in place (no reload): the search box hears the event and runs the same words in the new library. */
function switchTo(e: React.MouseEvent, slug: string, query: string) {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) { handOffQuery(query); return; }
  e.preventDefault();
  storageSet(LIBRARY_KEY, slug);
  const u = new URL(location.href); u.searchParams.set("lib", slug);
  history.pushState(history.state, "", u.pathname + u.search + u.hash);
  window.dispatchEvent(new CustomEvent(LIBRARY_EVENT, { detail: { slug } }));
}

export default function ScopeLine({ query, libSlug, libName }: { query: string; libSlug: string | null; libName: string }) {
  const [rows, setRows] = useState<Array<{ lib: OtherLib; n: number }> | null>(null);
  useEffect(() => {
    let live = true;
    setRows(null);
    getLibraries().then((m) => {
      if (!m || !live) return;
      const others = m.libraries.filter((l) => l.slug !== libSlug) as OtherLib[];
      return otherLibraryCounts(others, query).then((r) => { if (live) setRows(r); });
    }).catch(() => { if (live) setRows([]); });
    return () => { live = false; };
  }, [query, libSlug]);
  return (
    <p className="scope-line small muted" aria-live="polite">
      Searched only the {libName} library.{" "}
      {rows === null ? null
        : rows.length === 0 ? <span className="scope-counts">No other library has results for these words.</span>
        : <span className="scope-counts">Also in{" "}{rows.map((r, i) => (
            <span key={r.lib.slug}>{i ? ", " : ""}<a href={`?lib=${encodeURIComponent(r.lib.slug)}`}
              onClick={(e) => switchTo(e, r.lib.slug, query)}>{r.lib.name} ({r.n} {r.n === 1 ? "result" : "results"})</a></span>))}.</span>}
    </p>
  );
}
