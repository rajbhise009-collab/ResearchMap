// Site identity and canonical URLs — the one place a host or the site
// name lives: site.config.json (siteUrl is the production domain; the
// weekly run, the daily health check and tools/live-check.py read the same
// file). NEXT_PUBLIC_SITE_URL at build time overrides it.
import config from "../site.config.json";

export interface SiteConfig {
  siteName: string;
  authorName: string;
  /** Copyright holder named in the footer, /terms and LICENSE. */
  copyrightOwner: string;
  copyrightYear: number;
  contactEmail: string;
  affiliation: string;
  repoUrl: string;
  repoIsPublic: boolean;
  siteUrl: string;
  vercelHost: string;
}

export const site: SiteConfig = config as SiteConfig;

/** Non-affiliation notice, shown verbatim in the footer, /about and /terms
 *  (backend/tests/api/test_disclaimer.py fails if any of them loses it). */
export const NON_AFFILIATION =
  "ResearchMap (research-map.com) is an independent project. It is not affiliated with, endorsed by, or connected to researchmap, the researcher database at researchmap.jp.";

/** Fallback when NEXT_PUBLIC_SITE_URL is not set at build time. */
export const DEFAULT_SITE_URL = site.siteUrl;

export const SITE_URL: string = (process.env.NEXT_PUBLIC_SITE_URL || DEFAULT_SITE_URL)
  .replace(/\/+$/, "");

/** FROZEN COPY (branch snapshot/2026-12, tag application-snapshot-2026-12):
 *  this build is never indexed, whatever VERCEL_ENV says. Canonical links
 *  still point at SITE_URL (www.research-map.com), the live site. */
export const FROZEN_COPY = true;
export const FROZEN_DATE = "7 December 2026";

/** Never true on the frozen copy, so every page is noindex. */
export const IS_PRODUCTION: boolean = false;

/** Absolute URL for a site path (always trailing-slash, like the export). */
export function absUrl(path: string, lib?: string | null): string {
  let p = path.startsWith("/") ? path : `/${path}`;
  if (!/\.[a-z0-9]+$/i.test(p) && !p.endsWith("/")) p += "/";
  const q = lib ? `?lib=${encodeURIComponent(lib)}` : "";
  return `${SITE_URL}${p}${q}`;
}
