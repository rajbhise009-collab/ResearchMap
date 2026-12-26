#!/usr/bin/env python3
"""Check a deployed ResearchMap site from the outside. Standard library only.

  python3 tools/live-check.py                       # the configured site (frontend/site.config.json)
  python3 tools/live-check.py https://www.research-map.com --vercel-host researchmap-one.vercel.app

Checks (FAIL exits non-zero; WARN and SKIP do not):
  - https works (when the base URL is https)
  - the four security headers on / and on a gap page (taken from the sitemap)
  - robots.txt, sitemap.xml and sitemap-main.xml are served; their hosts match
    the base URL; robots.txt names both and does not block everything
  - no noindex on / (header or tag): FAIL on the live site, WARN elsewhere
  - canonical and og:url hosts match the base URL (on / and the gap page)
  - every og:image URL returns 200
  - the Vercel analytics script (WARN only: it 404s until Web Analytics is
    enabled in the Vercel dashboard)
  - redirects to the base URL, when the host resolves (else SKIP):
    http -> https and www <-> apex
  - the old *.vercel.app host (--vercel-host): it either redirects to the
    base URL, or serves the site with its canonical URL on the base host
    (search engines then credit the domain); anything else FAILs
Network errors are retried with backoff before a check fails.
"""
from __future__ import annotations

import argparse
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HEADERS = ["X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy", "X-Frame-Options"]
UA = {"User-Agent": "ResearchMap-live-check/1.0"}
results: list[tuple[str, str, str]] = []


def note(status: str, label: str, detail: str = "") -> None:
    results.append((status, label, detail))
    print(f"{status:<4}  {label}" + (f"  — {detail}" if detail else ""), flush=True)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_noredir = urllib.request.build_opener(_NoRedirect)


def fetch(url: str, follow: bool = True, timeout: float = 20.0, tries: int = 3):
    """(status, headers, body, final_url); status -1 on network error, after
    `tries` attempts with backoff (transient errors do not fail a check)."""
    for k in range(tries):
        r = _fetch_once(url, follow, timeout)
        if r[0] != -1 and r[0] < 500:
            return r
        if k < tries - 1:
            time.sleep(float(os.environ.get("LIVE_CHECK_RETRY_S", "3")) * (2 ** k))
    return r


def _fetch_once(url: str, follow: bool, timeout: float):
    """Redirects (301/302/303/307/308) are followed here, up to 5 hops, so the
    result does not depend on the Python version's urllib."""
    for _ in range(6):
        req = urllib.request.Request(url, headers=UA)
        try:
            r = _noredir.open(req, timeout=timeout)
            return r.status, r.headers, r.read().decode("utf-8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location") if e.headers else None
            if follow and e.code in (301, 302, 303, 307, 308) and loc:
                url = urllib.parse.urljoin(url, loc)
                continue
            return e.code, e.headers, "", url
        except Exception as e:  # noqa: BLE001
            return -1, {}, str(e), url
    return -1, {}, "too many redirects", url


def host_of(url: str) -> str:
    return urllib.parse.urlparse(url).netloc.lower()


def is_live(base: str, configured: str) -> bool:
    """The configured site itself, which must be open to crawlers. A preview, or a local copy (the offline weekly test
    configures its own local address), is closed to them on purpose."""
    return host_of(base) == host_of(configured) and host_of(base).split(":")[0] not in ("127.0.0.1", "localhost")


def resolves(host: str) -> bool:
    try:
        socket.getaddrinfo(host.split(":")[0], None)
        return True
    except OSError:
        return False


def meta(html: str, attr: str, name: str) -> list[str]:
    return re.findall(rf'<meta {attr}="{re.escape(name)}" content="([^"]+)"', html)


def check_page(base: str, path: str, label: str) -> None:
    s, h, body, _ = fetch(base + path)
    if s != 200:
        note("FAIL", f"{label} ({path}) served", f"status {s}")
        return
    missing = [k for k in HEADERS if not (h.get(k) if hasattr(h, "get") else None)]
    note("FAIL" if missing else "PASS", f"{label}: security headers",
         f"missing {missing}" if missing else "; ".join(f"{k}: {h.get(k)}" for k in HEADERS))
    want = host_of(base)
    canon = re.findall(r'<link rel="canonical" href="([^"]+)"', body)
    ogurl = meta(body, "property", "og:url")
    bad = [u for u in canon + ogurl if host_of(u) != want]
    note("FAIL" if (bad or not canon or not ogurl) else "PASS", f"{label}: canonical and og:url host = {want}",
         f"bad={bad} canonical={len(canon)} og:url={len(ogurl)}" if (bad or not canon or not ogurl) else "")
    for img in meta(body, "property", "og:image"):
        si, hi, _, _ = fetch(img)
        ok = si == 200
        note("PASS" if ok else "FAIL", f"{label}: og:image returns 200", f"{img} -> {si}")


def _site_defaults() -> tuple[str, str]:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from site_url import site_url, vercel_host   # tools/site_url.py (stdlib only)
    return site_url(), vercel_host()


def main(argv: list[str] | None = None) -> int:
    default_base, default_vercel = _site_defaults()
    ap = argparse.ArgumentParser()
    ap.add_argument("base", nargs="?", default=default_base,
                    help=f"the site to check (default: the configured site, {default_base})")
    ap.add_argument("--vercel-host", default=default_vercel,
                    help="the project's *.vercel.app host; '' to skip that check")
    a = ap.parse_args(argv)
    base = a.base.rstrip("/")
    u = urllib.parse.urlparse(base)
    host = u.netloc.lower()
    results.clear()

    s, _, _, _ = fetch(base + "/")
    if u.scheme == "https":
        note("PASS" if s == 200 else "FAIL", "https works", f"GET {base}/ -> {s}")
    else:
        note("SKIP", "https works", "base URL is not https")

    sm_s, _, sm, _ = fetch(base + "/sitemap.xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    bad = [l for l in locs if host_of(l) != host]
    note("PASS" if sm_s == 200 and locs and not bad else "FAIL", "sitemap.xml served, hosts match",
         f"status {sm_s}, {len(locs)} URLs, {len(bad)} with another host" + (f" e.g. {bad[0]}" if bad else ""))
    rb_s, _, rb, _ = fetch(base + "/robots.txt")
    sm_lines = re.findall(r"(?im)^sitemap:\s*(\S+)", rb)
    rb_bad = [l for l in sm_lines if host_of(l) != host]
    blocks = bool(re.search(r"(?im)^disallow:\s*/\s*$", rb))
    note("PASS" if rb_s == 200 and not rb_bad else "FAIL", "robots.txt served, sitemap host matches",
         f"status {rb_s}, sitemap lines {sm_lines}")
    live = is_live(base, default_base)
    note(("FAIL" if live else "WARN") if blocks else "PASS", "robots.txt allows indexing",
         "Disallow: / (expected only on non-production builds)" if blocks else "")
    mm_s, _, mm, _ = fetch(base + "/sitemap-main.xml")
    main_locs = re.findall(r"<loc>([^<]+)</loc>", mm)
    named = {urllib.parse.urlparse(l).path for l in sm_lines}
    note("PASS" if mm_s == 200 and main_locs and not [l for l in main_locs if host_of(l) != host] else "FAIL",
         "sitemap-main.xml served, hosts match", f"status {mm_s}, {len(main_locs)} URLs")
    note("PASS" if blocks or {"/sitemap.xml", "/sitemap-main.xml"} <= named else "FAIL", "robots.txt names both sitemaps",
         f"names {sorted(named)}")
    s, h, body, _ = fetch(base + "/")
    hidden = "noindex" in (str(h.get("X-Robots-Tag") or "") + " ".join(meta(body, "name", "robots"))).lower()
    note(("FAIL" if live else "WARN") if hidden else "PASS", "home may be indexed", "noindex" if hidden else "")

    check_page(base, "/", "home")
    gap = next((urllib.parse.urlparse(l).path for l in locs if "/gap/" in l), None)
    if gap:
        check_page(base, gap, "gap page")
    else:
        note("FAIL", "gap page found in sitemap")

    an_s, _, _, _ = fetch(base + "/_vercel/insights/script.js")
    note("PASS" if an_s == 200 else "WARN", "analytics script (/_vercel/insights/script.js)",
         "" if an_s == 200 else f"status {an_s} — enable Web Analytics in the Vercel dashboard")

    def redirect_check(src: str, label: str) -> None:
        h = host_of(src)
        if not resolves(h):
            note("SKIP", label, f"{h} does not resolve")
            return
        st, _, _, final = fetch(src)
        ok = st == 200 and final.rstrip("/").startswith(base)
        note("PASS" if ok else "FAIL", label, f"{src} -> {final} ({st})")

    def vercel_check(src: str, base: str) -> None:
        """The old *.vercel.app address: a redirect to the base URL passes;
        so does serving the site whose canonical URL is on the base host."""
        label = "*.vercel.app -> base URL (redirect, or canonical on the base host)"
        h = host_of(src)
        if not resolves(h):
            note("SKIP", label, f"{h} does not resolve")
            return
        st, _, body, final = fetch(src)
        if st == 200 and final.rstrip("/").startswith(base):
            note("PASS", label, f"{src} redirects to {final}")
            return
        canon = re.findall(r'<link rel="canonical" href="([^"]+)"', body)
        if st == 200 and canon and all(host_of(c) == host_of(base) for c in canon):
            note("PASS", label, f"{src} serves the site; canonical {canon[0]}")
            return
        note("FAIL", label, f"{src} -> {final} ({st}); canonical {canon[:1] or 'missing'}")

    if u.scheme == "https":
        redirect_check(f"http://{host}/", "http -> https")
    else:
        note("SKIP", "http -> https", "base URL is not https")
    other = host[4:] if host.startswith("www.") else f"www.{host}"
    if re.fullmatch(r"[\d.:]+|localhost(:\d+)?", host) or host.endswith(".vercel.app"):
        note("SKIP", "www <-> apex redirect", f"not applicable to {host}")
    else:
        redirect_check(f"{u.scheme}://{other}/", "www <-> apex redirect")
    if not a.vercel_host:
        note("SKIP", "*.vercel.app redirect", "no --vercel-host given")
    elif a.vercel_host.lower() == host:
        note("SKIP", "*.vercel.app redirect", "the base URL is the vercel.app host")
    else:
        vercel_check(f"{u.scheme}://{a.vercel_host}/", base)

    fails = sum(1 for s_, _, _ in results if s_ == "FAIL")
    print(f"\n{fails} failed, {sum(1 for s_, _, _ in results if s_ == 'PASS')} passed, "
          f"{sum(1 for s_, _, _ in results if s_ == 'WARN')} warnings, "
          f"{sum(1 for s_, _, _ in results if s_ == 'SKIP')} skipped")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
