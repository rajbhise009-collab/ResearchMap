"""How people and search engines find the right page: titles that start with the question, links between papers and their
questions, breadcrumbs that match the page, and honest dates in the sitemap. Reads frontend/out (skips without a build)."""
from __future__ import annotations

import collections
import functools
import html
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"
DATA = REPO / "frontend" / "public" / "data"
pytestmark = pytest.mark.skipif(not (OUT / "index.html").exists(), reason="frontend not built")
SHOWN = 6          # question records a paper page lists (frontend/app/paper/[wid]/page.tsx)


@functools.cache
def _records() -> list[dict]:
    return json.loads((DATA / "questions" / "index.json").read_text())["items"]


def _counted(r: dict) -> bool:
    return r["status"] == "listed" and (r["kind"] != "disagreement" or r["verdict"] == "genuine")


@functools.cache
def _page(kind: str, name: str) -> str:
    return (OUT / kind / name / "index.html").read_text()


def _title(page: str) -> str:
    return html.unescape(re.search(r"<title>([^<]*)</title>", page).group(1))


def _meta(page: str, name: str) -> str:
    return html.unescape(re.search(rf'<meta (?:name|property)="{re.escape(name)}" content="([^"]*)"', page).group(1))


def _links(page: str) -> set[str]:
    body = re.sub(r"<script.*?</script>", "", page, flags=re.S)
    return {re.sub(r"[?#].*", "", h) for h in re.findall(r'<a [^>]*href="(/[^"]*)"', body)}


def _ld(page: str) -> list[dict]:
    return [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", s))).strip()


def test_a_standing_question_leads_its_title_whole_and_the_id_comes_last():
    rows = [r for r in _records() if _counted(r) and r["verdict"] == "genuine"]
    assert rows
    for r in rows:
        p = _page("q", r["qid"])
        head = _title(p).removesuffix(f" ({r['qid']})")
        assert head != _title(p), r["qid"]
        # whole up to TITLE_MAX (frontend/lib/meta.ts); a longer question is cut at its end and nowhere else
        assert head == r["title"] or (len(r["title"]) > 70 and head[-1] == "…" and len(head) >= 40
                                      and r["title"].startswith(head[:-1])), r["qid"]
        assert _meta(p, "og:title") == r["title"]           # a shared link shows the question, not the id


def test_every_title_in_the_build_is_its_own():
    seen = collections.Counter(_title(f.read_text()) for f in OUT.rglob("index.html") if "404" not in f.parts)
    assert [t for t, n in seen.items() if n > 1] == []


def test_result_and_record_descriptions_are_their_own():
    for kind in ("q", "gap", "paper"):
        seen = collections.Counter(_meta(_page(kind, d.name), "description") for d in (OUT / kind).iterdir() if d.is_dir())
        assert [t for t, n in seen.items() if n > 1] == [], kind


def test_a_paper_links_the_questions_it_is_part_of():
    of: dict[str, set[str]] = collections.defaultdict(set)
    for r in _records():
        if _counted(r):
            for w in json.loads((DATA / "questions" / f"{r['qid']}.json").read_text())["paper_ids"]:
                of[w.upper()].add(f"/q/{r['qid']}/")
    assert of
    for wid, want in of.items():
        got = {h for h in _links(_page("paper", wid)) if h.startswith("/q/")}
        assert len(got & want) >= min(len(want), SHOWN), (wid, want - got)


def test_every_counted_question_is_linked_from_other_questions_and_its_library_starts_with_them():
    n: collections.Counter[str] = collections.Counter()
    for d in (OUT / "q").iterdir():
        if d.is_dir():
            n.update(h for h in _links(_page("q", d.name)) if h.startswith("/q/") and h != f"/q/{d.name}/")
    # the two records before it in the list always link it (frontend/lib/related.ts)
    rows = [r for r in _records() if _counted(r)]
    size = collections.Counter(r["library"] for r in rows)          # a library of two or three records has fewer to link from
    assert [r["qid"] for r in rows if n[f"/q/{r['qid']}/"] < min(2, size[r["library"]] - 1)] == []
    for lib in {r["library"] for r in rows}:
        page = _page("library", lib)
        first = page.split('id="first-h"', 1)[1].split("</section>", 1)[0]
        real = {f"/q/{r['qid']}/" for r in rows if r["library"] == lib and r["verdict"] == "genuine"}
        got = _links(first)
        assert 1 <= len(got) <= 9 and len(got & real) >= min(len(real), 7), lib


def test_breadcrumb_markup_says_what_the_page_shows():
    checked = collections.Counter()
    for kind in ("q", "gap", "paper", "library", "papers"):
        for d in sorted((OUT / kind).iterdir()):
            if not d.is_dir():
                continue
            page = _page(kind, d.name)
            crumbs = [x for x in _ld(page) if x["@type"] == "BreadcrumbList"]
            assert len(crumbs) == 1, d
            items = crumbs[0]["itemListElement"]
            assert [i["position"] for i in items] == list(range(1, len(items) + 1))
            assert all(re.match(r"https://[^/]+/", i["item"]) and i["name"] for i in items), d
            assert items[-1]["item"] == re.search(r'<link rel="canonical" href="([^"]*)"', page).group(1), d
            if kind == "q":      # drawn in the page itself
                nav = re.search(r'<nav class="crumbs[^>]*>(.*?)</nav>', page, re.S).group(1)
                assert [i["name"] for i in items] == [_text(x) for x in re.split(r'<span aria-hidden="true">›</span>', nav)], d
            else:                # drawn in the browser from the heading (components/Crumbs.tsx)
                h1 = _text(re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S).group(1))
                assert items[-1]["name"].strip() == h1[:70].strip(), d
            checked[kind] += 1
    assert min(checked[k] for k in ("q", "gap", "paper", "library", "papers")) > 0


def test_no_markup_claims_papers_as_ours_or_a_download_that_is_not_there():
    for kind in ("q", "gap", "paper", "library"):
        for d in list((OUT / kind).iterdir())[:300]:
            if d.is_dir():
                page = _page(kind, d.name)
                assert 'name="citation_' not in page, d
                assert not [x for x in _ld(page) if x["@type"] == "Dataset"], d


def test_question_dates_in_the_sitemap_are_the_records_own():
    xml = (OUT / "sitemap.xml").read_text()
    got = dict(re.findall(r"/q/([A-Z0-9]+)/</loc>\s*<lastmod>([^<]+)</lastmod>", xml))
    for r in _records():
        dates = [e["date"][:10] for e in json.loads((DATA / "questions" / f"{r['qid']}.json").read_text())["history"] if e["date"]]
        assert got.get(r["qid"], "")[:10] == (max(dates) if dates else ""), r["qid"]


def test_every_page_is_at_most_three_clicks_from_home():
    pages = {"/" + "".join(f"{p}/" for p in f.parent.relative_to(OUT).parts): f for f in OUT.rglob("index.html") if "404" not in f.parts}
    depth, queue = {"/": 0}, collections.deque(["/"])
    while queue:
        at = queue.popleft()
        for to in _links(pages[at].read_text()):
            if to in pages and to not in depth:
                depth[to] = depth[at] + 1
                queue.append(to)
    assert [p for p in pages if depth.get(p, 99) > 3] == []
