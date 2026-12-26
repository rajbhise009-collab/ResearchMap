// Runtime helper for /public/ asset URLs.
//
// Next auto-prefixes routes and imported static assets with basePath, but
// files fetched from /public/ at runtime are on the caller. This helper is
// how the whole client codebase agrees on the prefix — one function, one
// source of truth (next.config.mjs → NEXT_PUBLIC_BASE_PATH).

const BASE = (process.env.NEXT_PUBLIC_BASE_PATH || "").replace(/\/$/, "");

/** Changes when any published data file changes (next.config.mjs). It is part of every data address, so a browser can
 *  keep data files for an hour and still ask for the new ones as soon as a new release is live. */
export const DATA_VERSION = process.env.NEXT_PUBLIC_DATA_VERSION || "";

/**
 * Build a URL for something in /public/. Accepts either a leading-slash
 * absolute path or a bare filename; both resolve to the deployment's
 * correct location whether that's the domain root or a subpath.
 *
 *   asset("data/search-index.json")   → "/ResearchMap/data/search-index.json"
 *   asset("/data/search-index.json")  → same
 *
 * Files under /data/ also get "?v=<release>" (DATA_VERSION).
 */
export function asset(path: string): string {
  const trimmed = path.startsWith("/") ? path : `/${path}`;
  const version = DATA_VERSION && trimmed.startsWith("/data/") ? `?v=${DATA_VERSION}` : "";
  return `${BASE}${trimmed}${version}`;
}
