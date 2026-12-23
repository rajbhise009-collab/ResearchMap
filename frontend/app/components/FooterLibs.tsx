"use client";
// The footer's libraries, and its fine print.
//
// Always in view: each library's name and paper count, any "if you are struggling" line, and where the papers come from.
// One tap away, in full and in the page's HTML: each library's own note, the sources and privacy. (The not-advice and care
// notes also stand open on the library, question and paper pages they belong to.)
// Pages that show no library's results (About, Method, Accuracy, Privacy, Terms, Contact) leave the library notes out.
// Decided from the address, which is known when the page is built, so the HTML never changes after load.

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

export interface FooterLibItem { slug: string; name: string; n_papers: number; rest: string; support: string }

// Only real, statically known routes: a not-found page is prerendered once but shown at any address, so the address the
// browser has (/gap/no-such-gap) never equals the one it was built for, and choosing a variant from it would make the
// server and client HTML differ (React error 418). Unknown addresses therefore get the full variant on both sides.
const COMPACT = new Set(["/about", "/method", "/accuracy", "/privacy", "/terms", "/contact"]);

export default function FooterLibs({ label, intro, items, sources, children }: {
  label: string; intro: string; items: FooterLibItem[]; sources: string[]; children: ReactNode;
}) {
  // Lower-cased: some hosts and local servers answer /About/ with the About page, and the browser then has a different
  // address from the one the page was built for.
  const path = (usePathname() || "/").toLowerCase().replace(/\/+$/, "") || "/";
  const compact = COMPACT.has(path);
  const name = (lib: FooterLibItem) => (
    <><Link prefetch={false} href={`/library/${lib.slug}/`}>{lib.name}</Link> <span className="foot-sources-note">({lib.n_papers} papers)</span></>
  );
  return (
    <>
      <section className="foot-libs-now">
        <h2 className="foot-h">{label}</h2>
        <ul className="foot-sources-list foot-libs-compact">{items.map((lib) => <li key={lib.slug}>{name(lib)}</li>)}</ul>
        {!compact && items.filter((l) => l.support).map((l) => <p key={l.slug} className="foot-support">{l.support}</p>)}
        <p className="foot-srcline">Paper data from {sources.slice(0, -1).join(", ")} and {sources[sources.length - 1]}.</p>
      </section>
      <details className="foot-more">
        <summary>{compact ? "Sources and privacy" : "About the libraries, sources and privacy"}</summary>
        <div className="foot-cols">
          {!compact && (
            <section className="foot-col foot-sources foot-libs-col">
              <p className="foot-sources-intro foot-libs-intro">{intro}</p>
              <ul className="foot-sources-list foot-libs">
                {items.map((lib) => <li key={lib.slug}><strong>{lib.name}</strong> <span className="foot-sources-note foot-lib-note">{lib.rest}</span></li>)}
              </ul>
            </section>
          )}
          {children}
        </div>
      </details>
    </>
  );
}
