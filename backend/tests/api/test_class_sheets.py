"""Class sheets (/topics/<slug>/class-sheet/): each prints on one page, on A4 and on US Letter, with the question, every side,
visible links to the papers, four questions and the honest lines. Prints them in a browser from frontend/out."""
from __future__ import annotations

import functools
import html
import re
from pathlib import Path

import pytest

from backend.tests.api.test_page_address import OUT, site  # noqa: F401  (the fixture serves the build)

SLUGS = sorted(p.parent.parent.name for p in (OUT / "topics").glob("*/class-sheet/index.html"))


@functools.cache
def _page(slug: str, sheet: bool) -> str:
    return (OUT / "topics" / slug / ("class-sheet/index.html" if sheet else "index.html")).read_text()


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]*>", "", s))).strip()


@pytest.mark.parametrize("slug", SLUGS)
def test_a_sheet_says_only_what_its_topic_page_says(slug):
    sheet, topic = _page(slug, True), _page(slug, False)
    quotes = lambda p: [_text(q) for q in re.findall(r"<blockquote[^>]*>(.*?)</blockquote>", p, re.S)]  # noqa: E731
    assert quotes(sheet) and set(quotes(sheet)) <= set(quotes(topic))
    sides = [_text(h) for h in re.findall(r"<section><h3>(.*?)</h3>", sheet, re.S)]
    assert len(sides) >= 2 and all(s in _text(topic) for s in sides)
    body = _text(re.sub(r"<script.*?</script>", "", sheet, flags=re.S))
    assert "Research preview, not yet validated." in body and "not by a person" in body
    assert len(re.findall(r"<li>", re.search(r"<h2>Discuss</h2><ol>(.*?)</ol>", sheet, re.S).group(1))) == 4
    assert "noindex" in re.search(r'<meta name="robots" content="([^"]*)"', sheet).group(1)
    if "Not medical advice." not in body:
        assert "not_advice" not in topic and "medical advice" not in _text(re.search(r"<article.*?</article>", topic, re.S).group(0))


def test_every_sheet_prints_on_one_page(site):  # noqa: F811
    if not SLUGS:
        pytest.skip("frontend not built")
    br, base = site
    page = br.new_page()
    bad = []
    for slug in SLUGS:
        page.goto(f"{base}/topics/{slug}/class-sheet/", wait_until="load")
        page.evaluate("document.fonts.ready")
        for paper in ("A4", "Letter"):
            pdf = page.pdf(format=paper, prefer_css_page_size=False)
            n = len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf))
            if n != 1:
                bad.append((slug, paper, n))
    page.emulate_media(media="print")
    shown = page.evaluate("[...document.querySelectorAll('.foot, nav, .sheet-do')].filter((e) => e.getClientRects().length).length")
    page.close()
    assert not bad and shown == 0, (bad, shown)


def test_a_sheet_sits_in_the_page_on_a_phone(site):  # noqa: F811
    """Not pinned to the screen: the map's pop-up is styled as .sheet too."""
    if not SLUGS:
        pytest.skip("frontend not built")
    br, base = site
    page = br.new_page(viewport={"width": 390, "height": 844})
    page.goto(f"{base}/topics/{SLUGS[0]}/class-sheet/", wait_until="load")
    got = page.evaluate("(() => { const a = document.querySelector('article'); return [getComputedStyle(a).position, a.getBoundingClientRect().top >= 0, document.documentElement.scrollWidth]; })()")
    page.close()
    assert got == ["static", True, 390]
