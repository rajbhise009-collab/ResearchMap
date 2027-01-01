"""What search engines need: a production build that may be indexed, both sitemaps, and a short list of pages
(sitemap-main.xml) that home reaches by plain links, each with its own title, description and address.

Reads frontend/out. An ordinary build is noindex on purpose, so the indexing rules are checked twice: `problems()` on
small made-up builds (always), and on a real production build in CI (job search-engines, VERCEL_ENV=production)."""
from __future__ import annotations

import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
FE = REPO / "frontend"
OUT = FE / "out"
SITE = json.loads((FE / "site.config.json").read_text())["siteUrl"].rstrip("/")
PRODUCTION = os.environ.get("VERCEL_ENV") == "production"
built = pytest.mark.skipif(not (OUT / "index.html").exists(), reason="frontend not built")


class Page(HTMLParser):
    def __init__(self, text: str):
        super().__init__()
        self.links, self.title, self.meta, self.canonical, self.icons, self._t = [], "", {}, None, [], False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "title" and not self.title:
            self._t = True
        elif tag == "meta" and a.get("name"):
            self.meta.setdefault(a["name"].lower(), a.get("content") or "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "link" and a.get("rel") == "icon":
            self.icons.append(a)

    def handle_endtag(self, tag):
        self._t = self._t and tag != "title"

    def handle_data(self, data):
        self.title += data if self._t else ""


def _page(out: Path, path: str) -> Page | None:
    f = out / path.strip("/") / "index.html"
    return Page(f.read_text()) if f.exists() else None


def _locs(out: Path, name: str) -> list[str]:
    f = out / name
    return re.findall(r"<loc>([^<]+)</loc>", f.read_text()) if f.exists() else []


def problems(out: Path, site: str) -> list[str]:
    """Why a search engine could not index this production build."""
    bad = []
    f = out / "robots.txt"
    robots = f.read_text() if f.exists() else ""
    if not robots:
        bad.append("no robots.txt")
    if re.search(r"(?im)^\s*disallow:\s*/", robots):
        bad.append("robots.txt blocks crawlers")
    for name in ("sitemap.xml", "sitemap-main.xml"):
        if f"{site}/{name}" not in re.findall(r"(?im)^sitemap:\s*(\S+)", robots):
            bad.append(f"robots.txt does not name {name}")
        if not _locs(out, name):
            bad.append(f"{name} missing or empty")
    for u in _locs(out, "sitemap-main.xml"):
        p = _page(out, u.removeprefix(site))
        if p is None:
            bad.append(f"{u} is not built")
        elif "noindex" in (p.meta.get("robots", "") + p.meta.get("googlebot", "")).lower():
            bad.append(f"{u} is noindex")
        elif p.canonical != u:
            bad.append(f"{u} names {p.canonical} as canonical")
    return bad


def _mini(tmp: Path) -> Path:
    (tmp / "index.html").write_text(f'<title>T</title><meta name="robots" content="index, follow"/><link rel="canonical" href="{SITE}/"/>')
    (tmp / "robots.txt").write_text(f"User-Agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/sitemap-main.xml\n")
    for n in ("sitemap.xml", "sitemap-main.xml"):
        (tmp / n).write_text(f"<urlset><url><loc>{SITE}/</loc></url></urlset>")
    return tmp


def test_a_healthy_production_build_has_no_problems(tmp_path):
    assert problems(_mini(tmp_path), SITE) == []


@pytest.mark.parametrize("name,old,new,why", [
    ("index.html", "index, follow", "noindex, nofollow", "is noindex"),
    ("robots.txt", "Allow: /", "Disallow: /", "blocks crawlers"),
    ("robots.txt", f"Sitemap: {SITE}/sitemap.xml\n", "", "does not name sitemap.xml"),
    ("robots.txt", f"Sitemap: {SITE}/sitemap-main.xml\n", "", "does not name sitemap-main.xml"),
    ("sitemap.xml", None, None, "sitemap.xml missing"),
    ("sitemap-main.xml", None, None, "sitemap-main.xml missing"),
])
def test_each_way_to_vanish_from_search_is_caught(tmp_path, name, old, new, why):
    f = _mini(tmp_path) / name
    if old is None:
        f.unlink()
    else:
        assert old in f.read_text()
        f.write_text(f.read_text().replace(old, new))
    assert any(why in p for p in problems(tmp_path, SITE)), problems(tmp_path, SITE)


def test_ci_builds_in_production_mode_and_runs_this_file():
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text()
    job = ci.split("\n  search-engines:", 1)[1].split("\n  firefox:", 1)[0]
    assert "VERCEL_ENV: production" in job and "npm run build" in job and "test_search_engines.py" in job


def test_no_header_hides_the_site():
    assert "x-robots-tag" not in (REPO / "vercel.json").read_text().lower()


@built
@pytest.mark.skipif(not PRODUCTION, reason="an ordinary build is noindex on purpose; CI job search-engines builds for production")
def test_the_production_build_can_be_indexed():
    assert problems(OUT, SITE) == []


@built
def test_the_main_sitemap_lists_the_right_records_and_nothing_sitemap_xml_lacks():
    main = [re.sub(r"^https?://[^/]+", "", u) for u in _locs(OUT, "sitemap-main.xml")]
    every = {re.sub(r"^https?://[^/]+", "", u) for u in _locs(OUT, "sitemap.xml")}
    assert len(main) == len(set(main)) and not set(main) - every
    recs = json.loads((FE / "public" / "data" / "questions" / "index.json").read_text())["items"]
    want = {f"/q/{r['qid']}/" for r in recs if r["status"] == "listed" and (r["kind"] != "disagreement" or r["verdict"] == "genuine")}
    assert {p for p in main if p.startswith("/q/")} == want
    libs = json.loads((FE / "public" / "data" / "libraries.json").read_text())["libraries"]
    assert {"/", "/updates/", "/check/", "/questions/"} | {f"/library/{l['slug']}/" for l in libs} <= set(main)


@built
def test_every_date_in_the_main_sitemap_is_a_recorded_one():
    xml = (OUT / "sitemap-main.xml").read_text()
    for qid, day in re.findall(r"/q/([A-Z0-9]+)/</loc><lastmod>([^<]+)</lastmod>", xml):
        dates = [e["date"] for e in json.loads((FE / "public" / "data" / "questions" / f"{qid}.json").read_text())["history"] if e["date"]]
        assert day == max(d[:10] for d in dates), qid


@built
def test_main_pages_are_linked_from_home_and_each_is_its_own():
    """Plain <a href> links in the HTML, as a crawler without JavaScript sees them, at most four clicks from home."""
    want = [re.sub(r"^https?://[^/]+", "", u) for u in _locs(OUT, "sitemap-main.xml")]
    assert want
    pages, seen, todo = {}, {"/"}, ["/"]
    for _ in range(5):
        nxt = []
        for path in todo:
            p = pages[path] = _page(OUT, path)
            for h in (p.links if p else []):
                h = re.split(r"[?#]", h)[0]
                if h.startswith("/") and not h.startswith("//") and h.rstrip("/") + "/" not in seen:
                    h = h.rstrip("/") + "/"
                    seen.add(h)
                    nxt += [h] if h in want else []      # through main pages only: the crawler's shortest way in
        todo = nxt
    assert not set(want) - seen, sorted(set(want) - seen)[:5]
    for what in ("title", "description"):
        got: dict[str, str] = {}
        for path in want:
            p = pages.get(path) or _page(OUT, path)
            v = (p.title if what == "title" else p.meta.get("description", "")).strip()
            assert v, f"{path} has no {what}"
            assert v not in got, f"{path} and {got[v]} share a {what}: {v[:80]}"
            got[v] = path


@built
def test_home_tells_google_the_sites_name_and_icon():
    text = (OUT / "index.html").read_text()
    data = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]
    web = next(d for d in data if d.get("@type") == "WebSite")
    assert web["name"] == "ResearchMap" and web["alternateName"] == ["Research Map", "research-map.com"]
    org = next(d for d in data if d.get("@type") == "Organization")
    config = json.loads((FE / "site.config.json").read_text())
    assert org["name"] == "ResearchMap" and org["sameAs"] == [config["repoUrl"], *config["profiles"]]
    png = [i for i in Page(text).icons if i.get("type") == "image/png" and int(i["sizes"].split("x")[0]) >= 96]
    assert png, "no PNG icon of at least 96 px"
    head = (OUT / png[0]["href"].lstrip("/")).read_bytes()[:24]
    w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    assert head[:8] == b"\x89PNG\r\n\x1a\n" and w == h == int(png[0]["sizes"].split("x")[0])


@built
def test_only_the_chosen_empty_paper_pages_are_hidden_and_none_is_frozen():
    """They stay open, leave the sitemap and ask not to be listed. A page that now has something to read is listed again."""
    chosen = set(re.findall(r"\bW\d+\b", (FE / "lib" / "emptyPapers.ts").read_text()))
    frozen = set(re.findall(r"/paper/(W\d+)/", (REPO / "backend" / "tests" / "fixtures" / "sitemap-2026-12.txt").read_text()))
    assert chosen and not chosen & frozen
    hidden = {d.name for d in (OUT / "paper").iterdir() if (_page(OUT, f"/paper/{d.name}/") or Page("")).meta.get("robots") == "noindex, follow"}
    listed = {u.rstrip("/").rsplit("/", 1)[1] for u in _locs(OUT, "sitemap.xml") if "/paper/" in u}
    every = {d.name for d in (OUT / "paper").iterdir() if (d / "index.html").exists()}
    assert hidden <= chosen <= every                                          # every page is still there
    assert every - listed == hidden
    for lib in json.loads((FE / "public" / "data" / "libraries.json").read_text())["libraries"]:
        for w in chosen:
            f = FE / "public" / lib["snapshot_path"].strip("/") / "paper" / f"{w}.json"
            if f.exists():
                p = json.loads(f.read_text())
                assert (w in hidden) == (not p.get("abstract") and not p.get("claims")), w
