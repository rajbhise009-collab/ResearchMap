"""/debate/: each question has two sides with at least two papers quoted on both, in the topic page's own words, and links to
that page and its class sheet; the page is linked from the topics page and the footer. Topic pages carry one button that opens
the phone's share sheet, with the page's own address and nothing added. Reads frontend/out (skips without a build)."""
from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

from backend.tests.api.test_page_address import OUT, site  # noqa: F401  (the fixture serves the build)

pytestmark = pytest.mark.skipif(not (OUT / "topics" / "index.html").exists(), reason="frontend not built")
SEND = "Send this to someone who disagrees"


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]*>", "", s))).strip()


def _page(path: str) -> str:
    return (OUT / path / "index.html").read_text()


def test_every_question_has_two_sides_from_its_topic_page():
    found = re.findall(r'<section class="debate-q".*?</section>', _page("debate"), re.S)
    assert len(found) >= 10
    for part in found:
        slug = re.search(r'href="/topics/([\w-]+)/"', part)[1]
        topic = _page(f"topics/{slug}")
        sides = re.findall(r"<li>(.*?)</li>", part, re.S)
        assert len(sides) == 2, slug
        for side in sides:
            says, n = re.fullmatch(r"(.*) \((\d+) papers quoted\)", _text(side)).groups()
            block = next(b for b in re.findall(r"<div><h3>.*?</div>", topic, re.S) if _text(re.search(r"<h3>(.*?)</h3>", b, re.S)[1]) == says)
            assert block.count("<figure") == int(n) >= 2, (slug, says)
        assert f'href="/topics/{slug}/class-sheet/"' in part and f'href="/topics/{slug}/#sides"' in part and 'id="sides"' in topic
        assert ("Not medical advice." in part) == bool(re.search(r"not (dietary or )?medical", _text(re.search(r"<article.*?</article>", topic, re.S)[0]))), slug


def test_it_says_what_it_is_and_is_easy_to_find():
    page = _text(re.search(r"<article.*?</article>", _page("debate"), re.S)[0])
    assert "Research preview, not yet validated." in page and "not by a person" in page
    for path in ("topics", "about"):
        assert 'href="/debate/"' in _page(path), path
    for f in ("sitemap-main.xml", "sitemap.xml"):
        assert "/debate/</loc>" in (OUT / f).read_text(), f


def test_the_share_button_opens_the_phones_own_share_sheet(site):  # noqa: F811
    br, base = site
    slug = sorted(p.parent.name for p in (OUT / "topics").glob("*/index.html"))[0]
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.add_init_script("window.sent = []; navigator.share = async (x) => { window.sent.push(x); if (window.closed_it) throw new DOMException('no', 'AbortError'); }")
    page.goto(f"{base}/topics/{slug}/", wait_until="networkidle")
    button = page.get_by_role("button", name=SEND)
    assert button.bounding_box()["height"] >= 44
    button.click()
    sent = page.evaluate("window.sent")
    assert len(sent) == 1 and sent[0]["url"].endswith(f"/topics/{slug}/") and "?" not in sent[0]["url"]
    page.evaluate("window.closed_it = true")
    button.click()
    assert page.locator(".phone-send [role=status]").inner_text() == ""      # closing the sheet is not an error
    assert page.evaluate("document.documentElement.scrollWidth") == 390
    ctx.close()
    wide = br.new_page(viewport={"width": 1280, "height": 900})
    wide.goto(f"{base}/topics/{slug}/", wait_until="load")
    assert not wide.get_by_text(SEND).is_visible()
    wide.close()
