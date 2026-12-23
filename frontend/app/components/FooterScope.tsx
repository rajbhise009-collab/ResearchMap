"use client";
// Footer "Currently shown: N papers on <library>. Not a comprehensive …"
//
// What the static HTML says is always true, so nothing flashes the wrong library:
//  - on a library's own page: THAT library's count and name (known from the address at build time);
//  - everywhere else: the whole collection ("N papers in M libraries"), because which library is shown there
//    (a ?lib= or a remembered choice) is only known in the browser.
// After hydration, away from a library page, the line follows the active library (?lib= or the remembered choice).
//
// The prefix/suffix strings come from the language pack; the numbers come from the library list the layout passes
// in (read from the data files at build time).

import { usePathname } from "next/navigation";
import { useLibraries, useCurrentLibrary } from "./LibrarySwitcher";

export interface FooterLib { slug: string; name: string; n_papers: number }

export default function FooterScope({ prefix, suffix, libs, total }: {
  prefix: string;
  suffix: string;
  libs: FooterLib[];
  /** different papers on the whole site (one in two libraries counts once) */
  total: number;
}) {
  const manifest = useLibraries();
  const chosen = useCurrentLibrary(manifest);
  const onPage = (usePathname() || "").toLowerCase().match(/^\/library\/([^/]+)\//)?.[1];
  const pageLib = onPage ? libs.find((l) => l.slug === onPage) : undefined;
  const current = pageLib ?? chosen;
  if (!current) {
    return <>{`${prefix}: ${total.toLocaleString("en")} papers in ${libs.length} libraries. ${suffix}`}</>;
  }
  return <>{`${prefix}: ${current.n_papers} papers on ${current.name.toLowerCase()}. ${suffix}`}</>;
}
