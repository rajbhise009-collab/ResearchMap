"use client";
// The footer of every page. A client component so that its text and links come from the shared scripts and the page's
// HTML, and are not written a second time into every page's data (lib/lang.ts). The HTML is the same either way.
import Link from "next/link";
import { site, NON_AFFILIATION } from "../../lib/site";
import { splitSupport } from "../../lib/support";
import { useLang } from "../../lib/lang";
import FooterLibs from "./FooterLibs";
import FooterScope from "./FooterScope";

// The footer's links, in the sidebar's own order and words: the application, how it is checked, the project.
const FOOT_LINKS: Array<[string, Array<[string, string]>]> = [
  ["ResearchMap", [["/overview/", "Product"], ["/gaps/", "What we found"], ["/papers/", "Papers"], ["/debate/", "For debates"], ["/saved/", "Saved"]]],
  ["How it is checked", [["/method/", "Methodology"], ["/accuracy/", "Accuracy"], ["/check/", "Check a record"], ["/documentation/", "Documentation"], ["/dataset/", "Data file"]]],
  ["About", [["/about/", "About"], ["/contact/", "Contact · report a problem"], ["/updates/", "Email updates"], ["/privacy/", "Privacy"], ["/terms/", "Terms"]]],
];

export default function SiteFooter({ totalPapers }: { totalPapers: number }) {
  const lang = useLang();
  return (
    <footer className="foot" role="contentinfo">
      <div className="foot-wrap">
        <div className="foot-top">
          <div className="foot-id">
            <span className="foot-brand">{site.siteName}</span>
            <p className="foot-scope">
              <FooterScope
                prefix={lang.ui.footer_scope_prefix ?? "Currently shown"}
                suffix={lang.ui.footer_scope_suffix ?? "Not a comprehensive research tool."}
                libs={lang.libraries_note.items.map((l) => ({ slug: l.slug, name: l.name, n_papers: l.n_papers }))}
                total={totalPapers}
              />
            </p>
            {site.contactEmail && <a className="foot-mail" href={`mailto:${site.contactEmail}`}>{site.contactEmail}</a>}
          </div>
          <nav className="foot-links" aria-label="About this site">
            {FOOT_LINKS.map(([group, links]) => (
              <div className="foot-group" key={group}>
                <h2 className="foot-h">{group}</h2>
                <ul>
                  {links.map(([href, label]) => (
                    <li key={href}><Link prefetch={false} href={href}>{label}</Link></li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <FooterLibs label={lang.libraries_note.label} intro={lang.libraries_note.intro} sources={lang.attribution.items.map(([name]) => name)}
            items={lang.libraries_note.items.map((lib) => ({
              slug: lib.slug, name: lib.name, n_papers: lib.n_papers,
              rest: splitSupport(lib.note).rest,
            }))}>
          <section className="foot-col foot-sources">
            <h2 className="foot-h">{lang.attribution.label}</h2>
            <p className="foot-sources-intro">{lang.attribution.intro}</p>
            <ul className="foot-sources-list foot-srcs">
              {lang.attribution.items.map(([name, url, note]) => (
                <li key={name}>
                  <a href={url} target="_blank" rel="noopener noreferrer">{name}</a>
                  <span className="foot-sources-note"> — {note}</span>
                </li>
              ))}
            </ul>
          </section>
          <section className="foot-col foot-sources">
            <h2 className="foot-h">{lang.privacy_note.label}</h2>
            <p className="foot-sources-intro">{lang.privacy_note.body}</p>
          </section>
        </FooterLibs>
        <p className="foot-legal">
          &copy; {site.copyrightYear} {site.copyrightOwner}. Code and original text: all rights
          reserved. Paper metadata and abstracts belong to their sources.{" "}
          <Link prefetch={false} href="/terms/">Terms</Link>
        </p>
        <p className="foot-disclaimer">{NON_AFFILIATION}</p>
      </div>
    </footer>
  );
}
