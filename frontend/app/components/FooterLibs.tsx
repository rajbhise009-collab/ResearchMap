"use client";
// The footer's "Libraries in this project" block.
//
// Pages that show a library's results or papers carry every library's own note in full (the not-advice and care
// notes sit in the footer as well as in the page). The pages that show none (About, Method, Accuracy, Privacy,
// Terms, Contact) carry one compact line: each library's name and paper count, linking to its page.
// Decided from the address, which is known when the page is built, so the HTML never changes after load.

import Link from "next/link";
import { usePathname } from "next/navigation";

export interface FooterLibItem { slug: string; name: string; n_papers: number; rest: string; support: string }

// Only real, statically known routes: a not-found page is prerendered once but shown at any address, so the address the
// browser has (/gap/no-such-gap) never equals the one it was built for, and choosing a variant from it would make the
// server and client HTML differ (React error 418). Unknown addresses therefore get the full variant on both sides.
const COMPACT = new Set(["/about", "/method", "/accuracy", "/privacy", "/terms", "/contact"]);

export default function FooterLibs({ label, intro, items }: { label: string; intro: string; items: FooterLibItem[] }) {
  // Lower-cased: some hosts and local servers answer /About/ with the About page, and the browser then has a different
  // address from the one the page was built for.
  const path = (usePathname() || "/").toLowerCase().replace(/\/+$/, "") || "/";
  if (COMPACT.has(path)) {
    return (
      <section className="foot-col foot-sources foot-libs-col">
        <h2 className="foot-h">{label}</h2>
        <ul className="foot-sources-list foot-libs-compact">
          {items.map((lib) => (
            <li key={lib.slug}>
              <Link prefetch={false} href={`/library/${lib.slug}/`}>{lib.name}</Link> <span className="foot-sources-note">({lib.n_papers} papers)</span>
            </li>
          ))}
        </ul>
      </section>
    );
  }
  return (
    <section className="foot-col foot-sources foot-libs-col">
      <h2 className="foot-h">{label}</h2>
      <p className="foot-sources-intro foot-libs-intro">{intro}</p>
      <ul className="foot-sources-list foot-libs">
        {items.map((lib) => (
          <li key={lib.slug}>
            <strong><Link prefetch={false} href={`/library/${lib.slug}/`}>{lib.name}</Link></strong>{" "}
            <span className="foot-sources-note">
              ({lib.n_papers} papers){" "}
              <span className="foot-lib-note">{lib.rest}</span>
              {lib.support && <span className="foot-support">{lib.support}</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
