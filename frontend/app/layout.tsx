import "./globals.css";
import "./components/launch.css";
import "./records.css";
import "./components/ui.css";
import "./components/controls.css";
import "./components/motion.css";    // motion tokens and the few purposeful animations (docs/design/system.md)   // the one place controls are styled (after the rest, so nothing restyles a control)
import "./components/system.css";   // the design system: semantic roles, type, and the shared components (docs/design/system.md)
import type { Metadata, Viewport } from "next";
import Link from "next/link";
import { site, SITE_URL, IS_PRODUCTION, NON_AFFILIATION } from "../lib/site";
import { ogImageFor } from "../lib/meta";
import { getLanguage, siteTotals } from "../lib/data";
import { DevModeProvider, DevBanner } from "./components/DevMode";
import AppFrame from "./components/AppFrame";
import SiteNav from "./components/SiteNav";
import PaletteLoader from "./components/PaletteLoader";
import { PaletteHint } from "./components/PaletteHint";
import OptionalAnalytics from "./components/OptionalAnalytics";
import FooterLibs from "./components/FooterLibs";
import FooterScope from "./components/FooterScope";
import MenuButton from "./components/MenuButton";
import ThemeSwitch from "./components/ThemeSwitch";
import RubberBand from "./components/RubberBand";
import MaskReveal from "./components/MaskReveal";
import Toaster from "./components/Toaster";
import Crumbs from "./components/Crumbs";
import NextSteps from "./components/NextSteps";
import ClientNav from "./components/ClientNav";
import ChunkGuard from "./components/ChunkGuard";
import { THEME_BOOT } from "../lib/theme";
import { newsreader, jetbrainsMono, inter } from "./fonts";

const lang = getLanguage();

const HOME_TITLE = `${site.siteName} — ${lang.ui.tagline}`;

// Defaults every page inherits; each page sets its own title, description,
// canonical URL and share tags (lib/meta.ts). Non-production builds
// (VERCEL_ENV !== "production") are noindex.
export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: HOME_TITLE,
  description: lang.ui.what_it_does,
  applicationName: site.siteName,
  robots: IS_PRODUCTION ? { index: true, follow: true } : { index: false, follow: false },
  openGraph: {
    title: HOME_TITLE, description: lang.ui.what_it_does, siteName: site.siteName,
    type: "website", url: SITE_URL + "/",
    images: [{ url: ogImageFor(null), width: 1200, height: 630, alt: site.siteName }],
  },
  twitter: { card: "summary_large_image", title: HOME_TITLE, description: lang.ui.what_it_does,
             images: [ogImageFor(null)] },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F7F5EF" },
    { media: "(prefers-color-scheme: dark)", color: "#0F0F0B" },
  ],
};

// The footer's links, in the sidebar's own order and words: the application, how it is checked, the project.
const FOOT_LINKS: Array<[string, Array<[string, string]>]> = [
  ["ResearchMap", [["/overview/", "Product"], ["/gaps/", "What we found"], ["/papers/", "Papers"], ["/saved/", "Saved"]]],
  ["How it is checked", [["/method/", "Methodology"], ["/accuracy/", "Accuracy"], ["/documentation/", "Documentation"]]],
  ["About", [["/about/", "About"], ["/contact/", "Contact · report a problem"], ["/privacy/", "Privacy"], ["/terms/", "Terms"]]],
];
// Next's metadata.icons doesn't apply basePath — it emits the raw URL as
// given. For a subpath deploy that would 404. Compose the correct URL
// once from the build-time env vars and emit the tags in <head> ourselves.
// Read BASE_PATH first (what's actually set during the build); fall back
// to NEXT_PUBLIC_BASE_PATH for anyone who set only that.
const BASE = (
  process.env.BASE_PATH ||
  process.env.NEXT_PUBLIC_BASE_PATH ||
  ""
).replace(/\/$/, "");

// Runs before paint: stamps the saved theme (or ?theme=) on <html>. A static string (lib/theme.ts), never user input.
const themeScript = THEME_BOOT;

// A library note's support sentence ("If you or a young person you know is
// struggling, talk to …") is shown on its own line with real weight. The text
// is split at sentence boundaries only: every word stays as written.
const SUPPORT_SENTENCE = /struggling|support service|helpline/i;
function splitSupport(note: string): { rest: string; support: string } {
  const sentences = note.split(/(?<=[.!?])\s+/);
  return {
    rest: sentences.filter((x) => !SUPPORT_SENTENCE.test(x)).join(" "),
    support: sentences.filter((x) => SUPPORT_SENTENCE.test(x)).join(" "),
  };
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${newsreader.variable} ${jetbrainsMono.variable} ${inter.variable}`}>
      <head>
        <link rel="icon" type="image/svg+xml" href={`${BASE}/favicon.svg`} />
        <link rel="icon" type="image/png" sizes="32x32" href={`${BASE}/favicon-32.png`} />
        <link rel="apple-touch-icon" sizes="180x180" href={`${BASE}/apple-touch-icon.png`} />
        {/* Before paint: the saved theme (or ?theme=) is stamped on <html>, so the page never flashes. */}
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
        {/* Starts the library manifest (and on the home page the search
            index) before the app's own code; see lib/prefetch.ts. */}
        <script src={`${BASE}/prefetch.js`} async />
      </head>
      <body>
        <a href="#main" className="skip">Skip to content</a>
        <noscript>
          <div className="noscript">
            <strong>This site needs JavaScript for search.</strong> Libraries, question records and paper
            pages read without it. Searches and exports stay in your browser. Only anonymous page
            views are counted; there are no cookies or accounts. <a href="/privacy/">Privacy</a>.
          </div>
        </noscript>
        <div className="shell">
          <DevModeProvider>
            {/* The command palette needs the whole library resident on the
                page so ⌘K works from every route without a round trip. It
                stays hidden until the user hits ⌘K or focuses the masthead
                hint. */}
            {/* The palette fetches the active library's gaps and papers when
                it opens; embedding every library's documents here would ship
                them inside every page's HTML (measured ~1 MB per page). */}
            <PaletteLoader lang={lang} gaps={[]} papers={[]} />
            <header className="masthead" role="banner">
              <div className="masthead-in">
                <a className="wordmark" href="/">{site.siteName}</a>
                <a className="preview-badge" href="/accuracy/" title="Not yet validated: see what has and has not been measured">
                  <span className="pb-long">Research preview</span><span className="pb-short" aria-hidden="true">Preview</span></a>
                <span className="grow" />
                <SiteNav />
                <PaletteHint />
                <ThemeSwitch />
                <MenuButton />
              </div>
            </header>

            <AppFrame>
              <Crumbs />
              <main id="main">
                <DevBanner note={lang.dev.on_note} />
                {children}
              </main>
              <NextSteps />
            </AppFrame>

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
                        total={siteTotals().papers}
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
                      rest: splitSupport(lib.note).rest, support: splitSupport(lib.note).support,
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
            <OptionalAnalytics />
            <Toaster />
            <ClientNav />
            <RubberBand />
            <MaskReveal />
            <ChunkGuard />
          </DevModeProvider>
        </div>
      </body>
    </html>
  );
}
