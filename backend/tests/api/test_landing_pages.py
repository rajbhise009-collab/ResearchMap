"""Pages people land on from a search engine say what this is and offer one thing to open, and end with related places to go.
Also: source papers can be saved from our pages (COinS). Reads frontend/out (skips without a build)."""
from __future__ import annotations

import html
import json
import re
import urllib.parse
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"
DATA = REPO / "frontend" / "public" / "data"
pytestmark = pytest.mark.skipif(not (OUT / "index.html").exists(), reason="frontend not built")


def _pages(kind: str) -> list[Path]:
    return sorted(d / "index.html" for d in (OUT / kind).iterdir() if d.is_dir())


def _body(p: Path) -> str:
    return re.sub(r"<script.*?</script>", "", p.read_text(), flags=re.S)


def _exists(href: str) -> bool:
    path = re.sub(r"[?#].*", "", html.unescape(href)).strip("/")
    return (OUT / path / "index.html").exists()


@pytest.mark.parametrize("kind", ["paper", "topics"])
def test_one_step_near_the_top_and_up_to_three_at_the_end(kind):
    pages = _pages(kind)
    assert pages
    for p in pages:
        b = _body(p)
        first = re.findall(r'<aside class="first-step".*?</aside>', b, re.S)
        assert len(first) == 1, p
        at = b.index('class="first-step"')
        if kind == "paper":
            assert b.index("</h1>") < at < b.index("</h1>") + 200, p                 # directly under the title
        else:
            assert b.index('class="topic-answer"') < at < b.index('id="sides"'), p   # the short answer comes first
        (href,) = re.findall(r'href="([^"]+)"', first[0])
        end = re.search(r'<section class="keep-exploring next-three".*?</section>', b, re.S)
        ends = re.findall(r'class="keep-card" href="([^"]+)"', end[0])
        assert 2 <= len(ends) <= 3 and href not in ends and len(set(ends)) == len(ends), p
        for h in (href, *ends):
            assert _exists(h), (p, h)


def test_a_question_page_offers_a_related_question_under_its_title():
    for p in _pages("q"):
        b = _body(p)
        line = re.search(r'<p class="small muted first-line">.*?</p>', b, re.S)
        href = line and re.search(r'href="(/q/[^"]+)"', line[0])
        assert href and _exists(href[1]) and href[1].strip("/") != f"q/{p.parent.name}", p
        assert b.index("</h1>") < line.start(), p


def _quoted() -> dict[str, set[str]]:
    """{paper: the topic pages that quote it}, from the topic list itself."""
    src = (REPO / "frontend" / "lib" / "topics.ts").read_text()
    out: dict[str, set[str]] = {}
    for part in re.split(r'\n    slug: "', src)[1:]:
        for wid in re.findall(r'\{ wid: "(W\d+)", quote:', part):
            out.setdefault(wid, set()).add(part.split('"', 1)[0])
    return out


def test_a_quoted_paper_leads_to_the_short_answer():
    quoted = _quoted()
    assert len(quoted) > 20
    for wid, slugs in quoted.items():
        b = _body(OUT / "paper" / wid / "index.html")
        first = re.search(r'<aside class="first-step".*?</aside>', b, re.S)[0]
        assert re.search(r'href="/topics/([^/"]+)/"', first)[1] in slugs and "Read the short answer" in first, wid
    for p in _pages("paper"):
        if p.parent.name not in quoted:
            assert 'href="/topics/' not in re.search(r'<aside class="first-step".*?</aside>', _body(p), re.S)[0], p


def test_a_paper_in_a_standing_disagreement_leads_with_it():
    quoted = _quoted()
    items = {r["qid"]: r for r in json.loads((DATA / "questions" / "index.json").read_text())["items"]}
    real = [q for q, r in items.items() if r["kind"] == "disagreement" and r["verdict"] == "genuine" and r["status"] == "listed"]
    assert real
    for q in real:
        for w in json.loads((DATA / "questions" / f"{q}.json").read_text())["paper_ids"]:
            if w.upper() in quoted:
                continue                                   # it leads to the short answer, which comes before the record
            first = re.search(r'<aside class="first-step".*?</aside>', _body(OUT / "paper" / w.upper() / "index.html"), re.S)[0]
            assert items[re.search(r"/q/([^/]+)/", first)[1]]["verdict"] == "genuine", (q, w)


def test_the_email_form_is_where_it_was_promised_and_nowhere_else():
    for kind in ("q", "topics"):
        assert all(_body(p).count('class="updates-form"') + _body(p).count('class="btn request-link"') == 1 for p in _pages(kind)), kind
    assert not any('class="updates-form"' in _body(p) for p in _pages("paper")[:300])


def test_zotero_can_save_the_source_papers():
    def spans(p):
        return [urllib.parse.parse_qs(html.unescape(t)) for t in re.findall(r'<span class="Z3988" title="([^"]+)"', _body(p))]
    for p in _pages("paper"):
        got = spans(p)
        assert len(got) == 1, p
        assert not [v for vs in got[0].values() for v in vs if v in ("undefined", "null", "NaN")], p
    for p in _pages("q")[:400]:
        rec = json.loads((DATA / "questions" / f"{p.parent.name}.json").read_text())
        assert 1 <= len(spans(p)) <= len(rec["paper_ids"]), p
