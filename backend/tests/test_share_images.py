"""Share images: a record's card carries its whole title and the site's own status word, and nothing on it is cut."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "og"))
pytest.importorskip("playwright")
import make_og_images as og  # noqa: E402
import make_record_images as rec  # noqa: E402
import make_topic_images as topic  # noqa: E402

DATA = ROOT / "frontend" / "public" / "data"
RECORDS = json.loads((DATA / "questions" / "index.json").read_text())["items"]
LIBS = {l["slug"]: l for l in json.loads((DATA / "libraries.json").read_text())["libraries"]}


def _what(r: dict) -> dict:
    return rec.what(r, LIBS, {}, rec.status_words())


def test_the_default_card_says_what_the_home_page_says():
    assert og.LEAD in (ROOT / "frontend" / "app" / "page.tsx").read_text()


def test_every_topic_page_has_a_share_image_that_asks_its_question():
    """Fails when a topic's question changes or a topic is added: run tools/og/make_topic_images.py."""
    want = {x["slug"]: x["question"] for x in topic.topics()}
    assert want == json.loads((topic.OUT / "manifest.json").read_text())
    for slug in want:
        assert 10_000 < (topic.OUT / f"{slug}.jpg").stat().st_size < topic.MAX_BYTES, slug


def test_every_record_card_carries_the_whole_title():
    for r in RECORDS:
        t = _what(r)["title"]
        if r["kind"] == "disagreement":
            assert t and "…" not in t, r["qid"]
        elif "…" in t:                      # an open question the data itself holds cut short: shown as published, not cut further
            assert t == " ".join(r["title"].split()) and not r.get("title_full"), r["qid"]


def test_status_words_are_the_sites_own_and_never_overstate():
    words = rec.status_words()
    r = next(x for x in RECORDS if x["kind"] == "disagreement")
    say = lambda verdict, title="A question": _what({**r, "status": "listed", "verdict": verdict, "title": title})  # noqa: E731
    assert say("genuine")["status"] == ("real", words["real"])
    assert say("artifact")["status"] == ("set-aside", words["set-aside"])
    for title in ("Less sure: two papers may disagree", "Possible disagreement (less sure): two papers may disagree"):
        assert say("artifact", title)["status"] == ("set-aside", words["less-sure"])
    assert say("duplicate")["status"] == ("set-aside", words["duplicate"])
    assert say("unaudited")["status"] == say(None)["status"] == ("unchecked", words["unchecked"])
    plain = {**r, "status": "listed", "library": "none"}          # no library note: the kind's own note shows
    for v in ("artifact", "duplicate", "unaudited"):
        assert "conflicting findings" not in _what({**plain, "verdict": v})["note"]


def test_the_longest_titles_fit_and_an_impossible_one_is_refused():
    from playwright.sync_api import sync_playwright
    t, longest = og.tokens(), sorted((r for r in RECORDS if r["status"] == "listed"), key=lambda r: -len(rec.whole_title(r)))[:5]
    terrain = {p.stem: json.loads(p.read_text()) for p in (DATA / "terrain").glob("*.json")}
    with sync_playwright() as p:
        try:
            br = p.chromium.launch()
        except Exception as e:
            pytest.skip(f"no browser here: {e}")
        pg = br.new_page(viewport={"width": 1200, "height": 630})

        def draw(title: str, w: dict, library: str) -> int:
            pg.set_content(og.card(t, "ResearchMap", w["eyebrow"], title, w["lines"], w["note"], terrain=terrain.get(library),
                                   status=w["status"], url="research-map.com/q/QAAAAAAA/"))
            return og.fit_title(pg)

        for r in longest:
            w = _what(r)
            assert draw(w["title"], w, r["library"]) >= og.SMALLEST_TITLE
            bottom = pg.evaluate("document.querySelector('.url').getBoundingClientRect().bottom")
            assert bottom <= 630, r["qid"]
        with pytest.raises(ValueError):
            draw("far too long " * 200, w, r["library"])
        br.close()


def test_a_shrunk_card_is_smaller_and_keeps_its_rare_colours(tmp_path):
    """Drawn on Linux, library cards were over the size limit and stopped the weekly run; the palette must not cost the
    small orange dot in the mark."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(1)
    px = np.full((630, 1200, 3), (250, 246, 236), dtype=np.uint8)
    px[100:500, 100:1100] = rng.integers(200, 216, (400, 1000, 1), dtype=np.uint8)      # the soft edges Linux draws
    px[40:46, 60:66] = (232, 119, 34)
    f = tmp_path / "card.png"
    Image.fromarray(px).save(f)
    before = f.stat().st_size
    og.shrink(f)
    after = np.asarray(Image.open(f).convert("RGB")).astype(int)
    assert f.stat().st_size < before and after.shape == px.shape
    assert abs(after - px.astype(int)).max() <= 8
