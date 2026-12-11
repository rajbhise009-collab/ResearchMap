"use client";
// The footer's "Libraries in this project" block.
//
// Pages that show a library's results or papers carry every library's own note in full (the not-advice and care
// notes sit in the footer as well as in the page). The pages that show none (About, Method, Accuracy, Privacy,
// Terms, Contact, not-found) carry one compact line: each library's name and paper count, linking to its page.
// Decided from the address, which is known when the page is built, so the HTML never changes after load.

import Link from "next/link";
import { usePathname } from "next/navigation";

export interface FooterLibItem { slug: string; name: string; n_papers: number; rest: string; support: string }

// The routes that show a library's results or papers (and the home page). Every other address gets the compact line:
// About, Method, Accuracy, Privacy, Terms, Contact and the 404 page. The 404 page is built as "/_not-found" but is
// served at any unknown address, so the choice is "not one of these", never "is one of those": the server's HTML and
// the browser's first render then always agree (a mismatch is a React hydration error in the console).
const FULL = new Set(["", "library", "gaps", "gap", "papers", "paper", "q", "questions", "briefs", "findings", "matrix"]);

export default function FooterLibs({ label, intro, items }: { label: string; intro: string; items: FooterLibItem[] }) {
  const first = (usePathname() || "/").split("/").filter(Boolean)[0] ?? "";
  if (!FULL.has(first)) {
    return (
      <section className="foot-col foot-sources">
        <h2 className="foot-h">{label}</h2>
        <ul className="foot-sources-list foot-libs-compact">
          {items.map((lib) => (
            <li key={lib.slug}>
              <Link href={`/library/${lib.slug}/`}>{lib.name}</Link> <span className="foot-sources-note">({lib.n_papers} papers)</span>
            </li>
          ))}
        </ul>
      </section>
    );
  }
  return (
    <section className="foot-col foot-sources">
      <h2 className="foot-h">{label}</h2>
      <p className="foot-sources-intro foot-libs-intro">{intro}</p>
      <ul className="foot-sources-list foot-libs">
        {items.map((lib) => (
          <li key={lib.slug}>
            <strong><Link href={`/library/${lib.slug}/`}>{lib.name}</Link></strong>{" "}
            <span className="foot-sources-note">
              ({lib.n_papers} papers) — {lib.rest}
              {lib.support && <span className="foot-support">{lib.support}</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
