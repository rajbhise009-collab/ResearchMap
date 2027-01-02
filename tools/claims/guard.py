#!/usr/bin/env python3
"""Application claims guard. Standard library only (daily health installs
nothing else).

The owner keeps a private list of claims made about research-map.com
(~/ResearchMap-private/application-claims.md: claim | URL | expected). The
repo keeps ONLY the URL and the expected text of each one
(config/application-claims.json); never the claim's wording or where it was
made. `sync` derives the repo file from the private one.

  python tools/claims/guard.py sync [--private PATH]      # private .md -> config/application-claims.json
  python tools/claims/guard.py check [BASE] [--issue] [--sitemap]
  python tools/claims/guard.py sitemap [BASE]             # frozen URLs only
  python tools/claims/guard.py check-build [OUT] [--issue] # the static export on disk (weekly gate)

`check` fetches every claim's URL from BASE (default: the configured site;
the claim's own host is replaced, so the same list checks a local build) and
fails when a page does not load or an expectation no longer holds:

  text: <phrase>                     the page's visible text contains the phrase
  <phrase>                           (same as text:)
  element: <selector>                an element is present: tag, #id, .class or tag.class
  count >= N: <pattern with {n}>     the first number matched is at least N (counts may grow,
                                     never shrink or vanish)
  total >= N: <pattern with {n}>     the numbers of ALL matches add up to at least N
  ... : json <path>                  for count/total on a .json URL: a dotted path, [*] for
                                     every list item (e.g. json libraries[*].papers); when the
                                     values are not all numbers (names, ids, empty values),
                                     the items present are counted

Whitespace is flexible: runs of spaces collapse, and spaces just inside
brackets are ignored, so "(113 papers)" matches the page's "( 113 papers)".

`--sitemap` also checks that every URL in the frozen sitemap
(backend/tests/fixtures/sitemap-2026-12.txt) still resolves: 200, or one
redirect to the canonical host that then gives 200. With `--spread` (daily health):
a sixth of them each day from Monday to Saturday and all of them on Sunday, so each
one is checked on the live site twice a week; all of them while the Issue is open.

`check-build` applies the same claims and frozen URLs to a static export on
disk (default frontend/out), read the way Vercel serves it (cleanUrls +
trailingSlash: /x/ is x/index.html); no server and no browser needed.

`--issue`: a failure opens or updates ONE GitHub Issue, "Application claims
check failing", labelled `application`; a full pass closes it.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import html
import html.parser
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "application-claims.json"
PRIVATE = Path(os.environ.get("APPLICATION_CLAIMS_MD",
                              str(Path.home() / "ResearchMap-private" / "application-claims.md")))
SITEMAP_FIXTURE = ROOT / "backend" / "tests" / "fixtures" / "sitemap-2026-12.txt"
CANONICAL_HOST = "www.research-map.com"
ISSUE_TITLE = "Application claims check failing"
ISSUE_LABELS = ["application", "needs-action"]
UA = {"User-Agent": "ResearchMap-claims-guard/1.0"}

# ---------------------------------------------------------------- parsing


@dataclass(frozen=True)
class Expect:
    kind: str            # text | element | count | total
    arg: str             # phrase, selector or pattern
    minimum: int | None = None
    json_path: str | None = None


_NUM = re.compile(r"^(count|total)\s*>=\s*([\d,]+)\s*:\s*(.+)$", re.S)


def parse_expect(raw: str) -> Expect:
    s = raw.strip()
    if not s:
        raise ValueError("empty expectation")
    m = _NUM.match(s)
    if m:
        kind, n, rest = m.group(1), int(m.group(2).replace(",", "")), m.group(3).strip()
        if rest.startswith("json "):
            return Expect(kind, rest, n, json_path=rest[5:].strip())
        if "{n}" not in rest:
            raise ValueError(f"{kind} needs a {{n}} placeholder or 'json <path>': {raw!r}")
        return Expect(kind, rest, n)
    if s.startswith("element:"):
        sel = s[len("element:"):].strip()
        if not re.fullmatch(r"[a-z][a-z0-9-]*(\.[\w-]+)?|[#.][\w-]+", sel):
            raise ValueError(f"unsupported selector {sel!r} (tag, #id, .class or tag.class)")
        return Expect("element", sel)
    if re.match(r"^(count|total)\b", s):
        raise ValueError(f"malformed count/total expectation: {raw!r}")
    return Expect("text", s[len("text:"):].strip() if s.startswith("text:") else s)


def parse_private_md(text: str) -> list[dict]:
    """Rows of the private table -> [{"claim", "url", "expect"}]. The header
    row and the separator are skipped; a row needs all three cells."""
    rows = []
    for line in text.splitlines():
        ln = line.strip()
        if not (ln.startswith("|") and ln.endswith("|")):
            continue
        cells = [c.strip() for c in _split_row(ln[1:-1])]
        if len(cells) != 3 or set("".join(cells)) <= set("-: "):
            continue
        if cells[0].lower() == "claim" and cells[1].lower() == "url":
            continue
        claim, url, expect = cells
        if not url or not expect:
            continue
        rows.append({"claim": claim, "url": url, "expect": expect.replace("\\|", "|")})
    return rows


def _split_row(s: str) -> list[str]:
    """Split on | not escaped as \\|."""
    return [c.replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def to_repo(rows: list[dict]) -> dict:
    """What the repo may hold: URL path and expected text only."""
    claims = []
    for i, r in enumerate(rows, 1):
        parse_expect(r["expect"])          # refuse to write an expectation the guard cannot check
        u = urllib.parse.urlparse(r["url"])
        if u.scheme and u.netloc and u.netloc.lower() not in (CANONICAL_HOST, "research-map.com"):
            raise ValueError(f"row {i}: {r['url']} is not on research-map.com")
        path = (u.path or "/") + (f"?{u.query}" if u.query else "")
        claims.append({"id": f"c{i:02d}", "url": path, "expect": r["expect"]})
    return {"note": "Generated by tools/claims/guard.py sync from the owner's private list. URL and expected "
                    "text only: the claims' wording and where they were made are never kept in the repo. "
                    "Checked daily against the live site (daily-health.yml) and before every weekly "
                    "publish (weekly-grow gate).",
            "claims": claims}


def load_claims(path: Path = CONFIG) -> list[dict]:
    data = json.loads(path.read_text())
    out = data["claims"]
    for c in out:
        if set(c) != {"id", "url", "expect"}:
            raise ValueError(f"{path}: claim {c.get('id')} has fields {sorted(c)}; only id, url, expect allowed")
        parse_expect(c["expect"])
    return out


# ---------------------------------------------------------------- page text


class _Page(html.parser.HTMLParser):
    """Visible text (no script/style) and the elements present."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.tags: list[tuple[str, str, set[str]]] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a.get("id") or "", set((a.get("class") or "").split())))
        if tag in ("script", "style", "template", "noscript"):
            self._skip += 1
        self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "noscript") and self._skip:
            self._skip -= 1
        self.parts.append(" ")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def norm(s: str) -> str:
    s = re.sub(r"\s+", " ", html.unescape(s)).strip()
    s = re.sub(r"([(\[]) ", r"\1", s)
    return re.sub(r" ([)\]])", r"\1", s)


def page_text(body: str) -> tuple[str, list]:
    p = _Page()
    p.feed(body)
    return norm("".join(p.parts)), p.tags


def _has_element(tags, sel: str) -> bool:
    if sel.startswith("#"):
        return any(i == sel[1:] for _, i, _ in tags)
    tag, _, cls = sel.partition(".")
    return any((not tag or t == tag) and (not cls or cls in c) for t, _, c in tags)


def _pattern_re(pat: str) -> re.Pattern:
    out = []
    for piece in re.split(r"(\{n\})", norm(pat)):
        if piece == "{n}":
            out.append(r"(\d[\d,]*)")
        else:
            out.append(r"\s*".join(re.escape(w) for w in piece.split(" ")) if piece.strip() else r"\s*")
    return re.compile("".join(out))


def _json_values(data, path: str) -> list:
    cur = [data]
    for part in re.findall(r"[^.\[\]]+|\[\*\]|\[\d+\]", path):
        nxt = []
        for v in cur:
            if part == "[*]":
                nxt.extend(v if isinstance(v, list) else [])
            elif part.startswith("["):
                i = int(part[1:-1])
                if isinstance(v, list) and i < len(v):
                    nxt.append(v[i])
            elif isinstance(v, dict) and part in v:
                nxt.append(v[part])
        cur = nxt
    return cur


def evaluate(e: Expect, body: str) -> tuple[bool, str]:
    """(ok, detail) for one expectation against one response body."""
    if e.json_path is not None:
        try:
            found = _json_values(json.loads(body), e.json_path)
        except ValueError:
            return False, "not JSON"
        if not found:
            return False, f"json {e.json_path}: nothing found (vanished)"
        nums = [v for v in found if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(nums) != len(found):      # not all numbers (names, ids, empty values): count the items
            got = len(found)
        else:
            got = nums[0] if e.kind == "count" else sum(nums)
        return got >= (e.minimum or 0), f"json {e.json_path} = {got:g} (needs >= {e.minimum})"
    text, tags = page_text(body)
    if e.kind == "text":
        ok = norm(e.arg) in text
        return ok, "present" if ok else f"text not found: {e.arg!r}"
    if e.kind == "element":
        ok = _has_element(tags, e.arg)
        return ok, "present" if ok else f"element not found: {e.arg}"
    nums = [int(m.group(1).replace(",", "")) for m in _pattern_re(e.arg).finditer(text)]
    if not nums:
        return False, f"pattern not found (vanished): {e.arg!r}"
    got = nums[0] if e.kind == "count" else sum(nums)
    return got >= (e.minimum or 0), (f"{got} (needs >= {e.minimum})" if e.kind == "count"
                              else f"{len(nums)} matches add up to {got} (needs >= {e.minimum})")


# ---------------------------------------------------------------- fetching


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_noredir = urllib.request.build_opener(_NoRedirect)


def fetch(url: str, *, follow: bool = True, tries: int = 3, timeout: float = 25.0):
    """(status, body, location); status -1 on a network error after retries."""
    last = (-1, "", "")
    for k in range(tries):
        req = urllib.request.Request(url, headers=UA)
        try:
            opener = urllib.request.urlopen if follow else _noredir.open
            with opener(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace"), r.headers.get("Location") or ""
        except urllib.error.HTTPError as ex:
            last = (ex.code, "", ex.headers.get("Location") or "")
            if ex.code < 500:
                return last
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as ex:
            last = (-1, "", str(ex))
        if k < tries - 1:
            time.sleep(2 * (k + 1))
    return last


def rebase(url_or_path: str, base: str) -> str:
    u = urllib.parse.urlparse(url_or_path)
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    return base.rstrip("/") + path


def check_claims(base: str, claims: list[dict]) -> list[dict]:
    res, cache = [], {}
    for c in claims:
        url = rebase(c["url"], base)
        if url not in cache:
            cache[url] = fetch(url)
        status, body, _ = cache[url]
        e = parse_expect(c["expect"])
        if status != 200:
            res.append({**c, "ok": False, "detail": f"page did not load: HTTP {status}"})
            continue
        ok, detail = evaluate(e, body)
        res.append({**c, "ok": ok, "detail": detail})
    return res


def check_url(url: str, base: str) -> tuple[bool, str]:
    """200, or one redirect to the canonical host (whatever base is checked)
    that then gives 200."""
    target = rebase(url, base)
    s, _, loc = fetch(target, follow=False)
    if s == 200:
        return True, "200"
    if s in (301, 302, 307, 308) and loc:
        nxt = urllib.parse.urljoin(target, loc)
        host = urllib.parse.urlparse(nxt).netloc.lower()
        if host not in (CANONICAL_HOST, urllib.parse.urlparse(base).netloc.lower()):
            return False, f"{s} to another host: {nxt}"
        s2, _, _ = fetch(nxt, follow=False)
        return s2 == 200, f"{s} -> {nxt} -> {s2}"
    return False, f"HTTP {s}"


def check_sitemap(base: str, urls: list[str], workers: int = 8) -> list[dict]:
    with cf.ThreadPoolExecutor(workers) as ex:
        out = list(ex.map(lambda u: (u, *check_url(u, base)), urls))
    return [{"url": u, "ok": ok, "detail": d} for u, ok, d in out]


def frozen_urls(path: Path = SITEMAP_FIXTURE) -> list[str]:
    return [ln.strip() for ln in path.read_text().splitlines() if ln.strip() and not ln.startswith("#")]


def todays(urls: list[str], weekday: int) -> list[str]:
    """Monday (0) to Saturday (5): every sixth URL, a different sixth each day. Sunday: all."""
    return urls if weekday == 6 else urls[weekday::6]


def built_file(out: Path, url: str) -> Path:
    path = urllib.parse.unquote(urllib.parse.urlparse(url).path or "/")
    f = out / path.lstrip("/")
    return f / "index.html" if path.endswith("/") else f


def check_build(out: Path, claims: list[dict], urls: list[str]) -> tuple[list[dict], list[dict]]:
    cr = []
    for c in claims:
        f = built_file(out, c["url"])
        if not f.is_file():
            cr.append({**c, "ok": False, "detail": "page missing from the build"})
            continue
        ok, detail = evaluate(parse_expect(c["expect"]), f.read_text(errors="replace"))
        cr.append({**c, "ok": ok, "detail": detail})
    sm = [{"url": u, "ok": built_file(out, u).is_file(), "detail": "missing from the build"} for u in urls]
    return cr, sm


# ---------------------------------------------------------------- report


def report(base: str, claims_res: list[dict], sitemap_res: list[dict] | None) -> tuple[bool, str]:
    bad = [r for r in claims_res if not r["ok"]]
    sbad = [r for r in (sitemap_res or []) if not r["ok"]]
    L = [f"Application claims against {base}: {len(claims_res) - len(bad)}/{len(claims_res)} hold"]
    for r in claims_res:
        L.append(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['id']}  {r['url']}  {r['expect']}  — {r['detail']}")
    if sitemap_res is not None:
        L.append(f"Frozen sitemap URLs: {len(sitemap_res) - len(sbad)}/{len(sitemap_res)} resolve")
        L += [f"  FAIL  {r['url']}  — {r['detail']}" for r in sbad[:50]]
        if len(sbad) > 50:
            L.append(f"  … and {len(sbad) - 50} more")
    return not bad and not sbad, "\n".join(L)


def failing_claims(text: str) -> list[str]:
    """The claims that no longer hold, from a report: 'c02 /about/ total >= 500: ...'."""
    return [ln.strip()[len("FAIL"):].strip() for ln in text.splitlines()
            if ln.strip().startswith("FAIL") and re.match(r"FAIL\s+c\d+", ln.strip())]


def issue_body(base: str, text: str, where: str) -> str:
    bad = failing_claims(text)
    which = (["**Claims that no longer hold** (cNN = row NN of the private list):", ""]
             + [f"- {b}" for b in bad] + [""]) if bad else []
    return "\n".join(which + [
        f"**Application claims check failed** ({where}) against {base}.", "",
        "Something a reviewer could check on research-map.com no longer matches the "
        "owner's list (config/application-claims.json, from the private list), or a URL from the "
        "frozen December 2026 sitemap no longer resolves. Until 31 May 2027 no URL, page, library, "
        "finding or claim may be removed or moved (CLAUDE.md).", "",
        "If the live site broke: Vercel → the project → Deployments → the last good deployment → ⋯ → "
        "**Promote to Production**. If a weekly run's build failed this check, the site was not changed. "
        "If a claim is out of date on purpose, edit the private list and run "
        "`python tools/claims/guard.py sync`, then commit. This Issue closes itself on the next daily "
        "pass.", "", "```", text[-6000:], "```"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync")
    s.add_argument("--private", default=str(PRIVATE))
    s.add_argument("--check", action="store_true", help="exit 1 if the repo file is out of date")
    c = sub.add_parser("check")
    c.add_argument("base", nargs="?")
    c.add_argument("--issue", action="store_true")
    c.add_argument("--sitemap", action="store_true")
    c.add_argument("--spread", action="store_true", help="with --sitemap: a sixth of the frozen URLs a day, all on Sunday")
    c.add_argument("--where", default="daily health, live site")
    c.add_argument("--no-close", action="store_true",
                   help="never close the Issue on a pass (the weekly gate checks a build, not the live site)")
    m = sub.add_parser("sitemap")
    m.add_argument("base", nargs="?")
    b = sub.add_parser("check-build")
    b.add_argument("out", nargs="?", default=str(ROOT / "frontend" / "out"))
    b.add_argument("--issue", action="store_true", help="open or update the Issue on a failure (never closes it)")
    b.add_argument("--where", default="weekly-grow publish gate, the build about to be published; "
                                      "the site was not changed")
    a = ap.parse_args(argv)

    if a.cmd == "sync":
        src = Path(a.private).expanduser()
        if not src.exists():
            print(f"no private list at {src}")
            return 2
        new = json.dumps(to_repo(parse_private_md(src.read_text())), indent=1, ensure_ascii=False) + "\n"
        if a.check:
            same = CONFIG.exists() and CONFIG.read_text() == new
            print("config/application-claims.json is " + ("up to date" if same else "OUT OF DATE: run sync"))
            return 0 if same else 1
        CONFIG.write_text(new)
        print(f"wrote {CONFIG} ({len(json.loads(new)['claims'])} claims, URL + expected only)")
        return 0

    if a.cmd == "check-build":
        out = Path(a.out)
        if not (out / "index.html").is_file():
            print(f"no static export at {out} (run npm run build)")
            return 1
        cr, sm = check_build(out, load_claims(), frozen_urls())
        ok, text = report(f"the build in {out}", cr, sm)
        print(text, flush=True)
        if a.issue and not ok:
            sys.path.insert(0, str(ROOT / "tools" / "grow"))
            import issues  # noqa: E402
            print(f"application issue: {issues.upsert(ISSUE_TITLE, issue_body(str(out), text, a.where), ISSUE_LABELS)}")
        return 0 if ok else 1

    sys.path.insert(0, str(ROOT / "tools"))
    from site_url import site_url  # noqa: E402
    base = (a.base or site_url()).rstrip("/")
    if a.cmd == "sitemap":
        sm = check_sitemap(base, frozen_urls())
        ok, text = report(base, [], sm)
        print(text)
        return 0 if ok else 1
    cr = check_claims(base, load_claims())
    sm = None
    if a.sitemap:
        home, _, _ = fetch(base + "/")
        urls = frozen_urls()
        if a.spread:
            sys.path.insert(0, str(ROOT / "tools" / "grow"))
            import issues  # noqa: E402
            # while it is failing, only a full pass may close the Issue
            if not issues.is_open(ISSUE_TITLE):
                urls = todays(urls, time.gmtime().tm_wday)
        sm = (check_sitemap(base, urls) if home == 200 else
              [{"url": base + "/", "ok": False, "detail": f"site did not load (HTTP {home}); "
                                                           "the frozen URLs were not checked"}])
    ok, text = report(base, cr, sm)
    print(text, flush=True)
    if a.issue:
        sys.path.insert(0, str(ROOT / "tools" / "grow"))
        import issues  # noqa: E402
        if ok and a.no_close:
            pass
        elif ok:
            print(f"application issue: {issues.close(ISSUE_TITLE, f'Every claim holds again on {base}. Closing.') or 'none open'}")
        else:
            print(f"application issue: {issues.upsert(ISSUE_TITLE, issue_body(base, text, a.where), ISSUE_LABELS)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
