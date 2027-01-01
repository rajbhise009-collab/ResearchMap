import "./globals.css";
import "./components/launch.css";
import "./records.css";
import "./components/ui.css";
import "./components/controls.css";
import "./components/motion.css";    // motion tokens and the few purposeful animations (docs/design/system.md)   // the one place controls are styled (after the rest, so nothing restyles a control)
import "./components/system.css";   // the design system: semantic roles, type, and the shared components (docs/design/system.md)
import type { Metadata, Viewport } from "next";
import { site, SITE_URL, IS_PRODUCTION } from "../lib/site";
import { ogImageFor } from "../lib/meta";
import { getLanguage, siteTotals } from "../lib/data";
import { DevModeProvider, DevBanner } from "./components/DevMode";
import AppFrame from "./components/AppFrame";
import SiteNav from "./components/SiteNav";
import PaletteLoader from "./components/PaletteLoader";
import { PaletteHint } from "./components/PaletteHint";
import OptionalAnalytics from "./components/OptionalAnalytics";
import LangProvider from "./components/LangProvider";
import SiteFooter from "./components/SiteFooter";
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
import { DATA_VERSION } from "../lib/basePath";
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

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${newsreader.variable} ${jetbrainsMono.variable} ${inter.variable}`}>
      <head>
        <link rel="icon" type="image/svg+xml" href={`${BASE}/favicon.svg`} />
        <link rel="icon" type="image/png" sizes="32x32" href={`${BASE}/favicon-32.png`} />
        {/* Google's result icon: a square PNG over 48 px (it does not list SVG) */}
        <link rel="icon" type="image/png" sizes="192x192" href={`${BASE}/icon-192.png`} />
        <link rel="alternate" type="application/rss+xml" title="New disagreements and topic pages" href={`${BASE}/feed.xml`} />
        <link rel="apple-touch-icon" sizes="180x180" href={`${BASE}/apple-touch-icon.png`} />
        {/* Before paint: the saved theme (or ?theme=) is stamped on <html>, so the page never flashes. */}
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
        {/* Starts the library manifest (and on the home page the search
            index) before the app's own code; see lib/prefetch.ts. */}
        <script src={`${BASE}/prefetch.js${DATA_VERSION ? `?v=${DATA_VERSION}` : ""}`} async />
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
          <LangProvider><DevModeProvider>
            {/* The command palette needs the whole library resident on the
                page so ⌘K works from every route without a round trip. It
                stays hidden until the user hits ⌘K or focuses the masthead
                hint. */}
            {/* The palette fetches the active library's gaps and papers when
                it opens; embedding every library's documents here would ship
                them inside every page's HTML (measured ~1 MB per page). */}
            <PaletteLoader />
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

            <SiteFooter totalPapers={siteTotals().papers} />
            <OptionalAnalytics />
            <Toaster />
            <ClientNav />
            <RubberBand />
            <MaskReveal />
            <ChunkGuard />
          </DevModeProvider></LangProvider>
        </div>
      </body>
    </html>
  );
}
