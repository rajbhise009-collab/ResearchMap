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
  /** The site's own accounts elsewhere, for search engines. Only accounts we run. */
  profiles?: string[];
  siteUrl: string;
  vercelHost: string;
  /** A form for asking for a free brief; empty = briefs are by invitation. */
  briefRequestUrl?: string;
  /** Where the email-updates form posts (an https address from the mailing service). Empty = a plain email link instead. */
  updatesFormAction?: string;
  /** The name that service expects for the address field. */
  updatesFormField?: string;
  /** The service's name, shown beside the form and on /privacy. */
  updatesProvider?: string;
  /** Count a few actions (lib/action-events.ts). Needs a hosting plan that takes custom events; the privacy page follows this switch. */
  actionEvents?: boolean;
}

export const site: SiteConfig = config as SiteConfig;

/** Non-affiliation notice, shown verbatim in the footer, /about and /terms
 *  (backend/tests/api/test_disclaimer.py fails if any of them loses it). */
export const NON_AFFILIATION =
  "ResearchMap (research-map.com) is an independent project. It is not affiliated with, endorsed by, or connected to researchmap, the researcher database at researchmap.jp.";

/** The form's address when it is set up and safe to post to; otherwise null. */
export const UPDATES_FORM: string | null =
  /^https:\/\/[^\s"'<>]+$/.test((site.updatesFormAction || "").trim()) ? site.updatesFormAction!.trim() : null;

/** Fallback when NEXT_PUBLIC_SITE_URL is not set at build time. */
export const DEFAULT_SITE_URL = site.siteUrl;

export const SITE_URL: string = (process.env.NEXT_PUBLIC_SITE_URL || DEFAULT_SITE_URL)
  .replace(/\/+$/, "");

/** True only for Vercel production builds; every other build is noindex. */
export const IS_PRODUCTION: boolean = process.env.VERCEL_ENV === "production";

/** Absolute URL for a site path (always trailing-slash, like the export). */
export function absUrl(path: string, lib?: string | null): string {
  let p = path.startsWith("/") ? path : `/${path}`;
  if (!/\.[a-z0-9]+$/i.test(p) && !p.endsWith("/")) p += "/";
  const q = lib ? `?lib=${encodeURIComponent(lib)}` : "";
  return `${SITE_URL}${p}${q}`;
}
