"use client";
// The footer's scope line: how many papers, of which part of the site.
//
// It always matches the page it stands on, in the static HTML too:
//  - on a library's own pages (/library/<slug>/, /papers/<slug>/): that library's count and name, known from the address;
//  - on the pages that show whichever library was chosen (/library/, /gaps/, /matrix/): the chosen library, once the
//    browser knows it;
//  - on /papers/: the library picked there (?lib= in the address), if one is; not a remembered one;
//  - everywhere else: the whole site ("N papers in M libraries"), whatever library was looked at before.
//
// The prefix/suffix strings come from the language pack; the numbers come from the library list the layout passes
// in (read from the data files at build time).

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { libParam, LIBRARY_EVENT } from "../../lib/activeLibrary";
import { useLibraries, useCurrentLibrary } from "./LibrarySwitcher";

export interface FooterLib { slug: string; name: string; n_papers: number }

export default function FooterScope({ prefix, suffix, libs, total }: {
  prefix: string;
  suffix: string;
  libs: FooterLib[];
  /** different papers on the whole site (one in two libraries counts once) */
  total: number;
}) {
  const path = usePathname() || "/";   // as it is: /Library/<slug>/ is a not-found page (see FooterLibs.tsx)
  const follows = /^\/(library|gaps|matrix)\/?$/.test(path);
  const chosen = useCurrentLibrary(useLibraries(follows));   // the only pages whose footer needs the list
  const [picked, setPicked] = useState<string | null>(null);
  useEffect(() => {
    const on = () => setPicked(libParam());
    on();
    window.addEventListener(LIBRARY_EVENT, on);
    return () => window.removeEventListener(LIBRARY_EVENT, on);
  }, [path]);
  const slug = path.match(/^\/(?:library|papers)\/([^/]+)/)?.[1] ?? (/^\/papers\/?$/.test(path) ? picked : null);
  const current = slug ? libs.find((l) => l.slug === slug) : follows ? chosen : null;
  if (!current) {
    return <>{`The whole site: ${total.toLocaleString("en")} papers in ${libs.length} libraries. ${suffix}`}</>;
  }
  return <>{`${prefix}: ${current.n_papers} papers on ${current.name.toLowerCase()}. ${suffix}`}</>;
}
