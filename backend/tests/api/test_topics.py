"""Topic pages (frontend/lib/topics.ts, /topics/<slug>/): every quote is word for word in the paper's stored abstract, every
quoted paper is in the page's own library and links to its paper page, at least two belong to a record the page links, our own
words are marked as ours, and the page says the check was made by AI. Reads frontend/out (skips without a build)."""
from __future__ import annotations

import functools
import html
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"
DATA = REPO / "frontend" / "public" / "data"
pytestmark = pytest.mark.skipif(not (OUT / "topics" / "index.html").exists(), reason="frontend not built")

SLUGS = sorted(p.parent.name for p in (OUT / "topics").glob("*/index.html"))


@functools.cache
def _page(slug: str) -> str:
    return (OUT / "topics" / slug / "index.html").read_text()


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]*>", "", s))).strip()


def _quotes(slug: str) -> list[tuple[str, str]]:
    return [(re.search(r'href="/paper/(W\d+)/"', f).group(1), _text(re.search(r"<blockquote[^>]*>(.*?)</blockquote>", f, re.S).group(1)))
            for f in re.findall(r"<figure.*?</figure>", _page(slug), re.S)]


@functools.cache
def _abstracts(wid: str) -> tuple[str, ...]:
    return tuple(re.sub(r"\s+", " ", json.loads(f.read_text()).get("abstract") or "")
                 for f in [*DATA.glob(f"library/*/paper/{wid}.json"), *DATA.glob(f"paper/{wid}.json")])


def test_there_are_topic_pages():
    assert SLUGS


@pytest.mark.parametrize("slug", SLUGS)
def test_every_quote_is_in_the_papers_abstract(slug):
    quotes = _quotes(slug)
    assert len(quotes) >= 2
    for wid, q in quotes:
        assert q[0] == "“" and q[-1] == "”", (wid, q)
        assert any(q[1:-1] in a for a in _abstracts(wid)), (wid, q)


@pytest.mark.parametrize("slug", SLUGS)
def test_every_quoted_paper_is_in_the_pages_library_and_two_belong_to_a_linked_record(slug):
    quoted = {w for w, _ in _quotes(slug)}
    library = re.search(r'These papers come from the .*?href="/library/([\w-]+)/"', _page(slug), re.S).group(1)
    for w in quoted:
        assert (DATA / "library" / library / "paper" / f"{w}.json").exists(), (w, library)
        assert (OUT / "paper" / w / "index.html").exists(), w
    qids = set(re.findall(r'href="/q/(Q\w+)/"', _page(slug)))
    assert qids
    papers = {w.upper() for q in qids for w in json.loads((DATA / "questions" / f"{q}.json").read_text())["paper_ids"]}
    assert len(quoted & papers) >= 2


@pytest.mark.parametrize("slug", SLUGS)
def test_our_words_are_marked_and_the_check_is_named(slug):
    body = _text(re.sub(r"<script.*?</script>", "", _page(slug), flags=re.S))
    assert body.count("Our summary") == 3
    assert "checked by AI" in body and "not by a person" in body and "research preview" in body
