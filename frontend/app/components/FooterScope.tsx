"use client";
// Footer "Currently shown: N papers on <library>. Not a comprehensive …"
// Follows the active library (via ?lib= or localStorage).
//
// The prefix/suffix strings come from the language pack so copy still
// lives in one place; only the dynamic middle (n_papers + name) is
// computed here from the live library manifest.

import { usePathname } from "next/navigation";
import { useLibraries, useCurrentLibrary } from "./LibrarySwitcher";

export default function FooterScope({ prefix, suffix, fallback }: {
  prefix: string;
  suffix: string;
  fallback: string;
}) {
  const libraries = useLibraries();
  const chosen = useCurrentLibrary(libraries);
  // On a library's own page the footer is about THAT library, whatever was chosen elsewhere.
  const onPage = (usePathname() || "").match(/^\/library\/([^/]+)\//)?.[1];
  const current = (onPage && libraries?.libraries.find((l) => l.slug === onPage)) || chosen;
  if (!current) {
    // Pre-hydration or missing manifest → render the server-side fallback
    // (the hardcoded 113-paper LLM-cal string) so there's no layout jump.
    return <>{fallback}</>;
  }
  const n = current.n_papers;
  const name = current.name;
  return <>{`${prefix}: ${n} papers on ${name.toLowerCase()}. ${suffix}`}</>;
}
