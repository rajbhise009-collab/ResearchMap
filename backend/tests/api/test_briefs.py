"""Sample briefs and the /briefs page: built from listed results only,
honest about accuracy, health notes as on the libraries, nothing collected."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from backend.app.api import briefs

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"


def _text(p: Path) -> str:
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", p.read_text(), flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))


def test_samples_are_built_from_listed_results_only(tmp_path):
    out = briefs.write(tmp_path)
    assert [b["library"] for b in out] == ["diet-and-mortality", "social-media-teen-mental-health"]
    for b in out:
        assert b["results"] and b["papers"]
        _lib, d = briefs._lib(b["library"])
        listed = {i["slug"]: i for i in json.loads((d / "opportunities.json").read_text())["items"]}
        for r in b["results"]:
            assert r["slug"] in listed and listed[r["slug"]].get("verdict") in briefs.SHOWN
        assert b["accuracy"].startswith("Accuracy not yet measured")
        assert "No language model" in b["method"]
        assert b["not_advice_note"]                                   # health-adjacent libraries
    assert json.loads((tmp_path / "index.json").read_text())["items"][0]["slug"] == out[0]["slug"]


def test_keyword_groups_all_must_match():
    assert briefs._matches("Social media use and depression", [["social media"], ["depress"]])
    assert not briefs._matches("Social media and anxiety", [["social media"], ["depress"]])
    assert not briefs._matches("sociality", [["social media", "sns"]])


def test_committed_briefs_match_the_generator(tmp_path):
    briefs.write(tmp_path)
    for f in tmp_path.glob("*.json"):
        assert json.loads(f.read_text()) == json.loads((briefs.OUT / f.name).read_text()), f.name


@pytest.mark.skipif(not OUT.exists(), reason="needs a built static export (npm run build)")
def test_briefs_pages_are_honest_and_collect_nothing():
    t = _text(OUT / "briefs" / "index.html")
    assert "Accuracy not yet measured." in t and "Privacy" in t
    assert "Free briefs are currently by invitation." in t
    assert "Nothing on this page collects anything." in t
    html = (OUT / "briefs" / "index.html").read_text().lower()
    main = html.split('<main id="main"', 1)[1].split("</main>", 1)[0]          # the page, not the site header
    assert "<form" not in main and "<button" not in main and "request a free brief" not in html   # no request button yet
    for slug in ("red-meat-and-health", "social-media-and-teen-depression"):
        bt = _text(OUT / "briefs" / slug / "index.html")
        assert "Accuracy not yet measured." in bt and "No language model was used" in bt
        assert "not dietary or medical advice" in bt or "not medical, parenting or mental-health advice" in bt
        assert f"/briefs/{slug}/" in (OUT / "sitemap.xml").read_text()
    low = (_text(OUT / "briefs" / "index.html")).lower()
    for word in ("pricing", "price", "subscribe", "₹", "$", "plan "):
        assert word not in low, word
