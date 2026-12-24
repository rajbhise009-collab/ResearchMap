"""The home page, /check/ and the emails they open: wording and rules that must not slip."""
from __future__ import annotations

import json
import re
from pathlib import Path

FE = Path(__file__).resolve().parents[3] / "frontend"
APP = FE / "app"


def _read(*parts: str) -> str:
    return APP.joinpath(*parts).read_text()


def test_home_leads_with_the_disagreement_and_keeps_the_frozen_sentence_with_its_scope():
    home = _read("page.tsx")
    assert '<h1 id="home-h1" className="lp-h1 fs-h1">See where the research disagrees, and why.</h1>' in home
    assert ("<strong>Find research questions nobody has answered yet.</strong> <span>Within the papers in each library.</span>"
            in home)
    assert "every week" not in home and "each week" not in home.lower()      # a run can be skipped; only dates are claimed


def test_check_page_accepts_only_a_record_id_and_every_real_id():
    src = _read("check", "CheckRecord.tsx")
    pattern = re.search(r"RECORD_ID = /(.+?)/;", src).group(1)
    ids = [r["qid"] for r in json.loads((FE / "public" / "data" / "questions" / "index.json").read_text())["items"]]
    assert ids and all(re.fullmatch(pattern, q) for q in ids)
    for bad in ("", "qgeshm3j", "QGESHM3", "QGESHM3JX", "QGESHM31", "QGESHM3J&cc=a", "<b>QGESHM3J</b>"):
        assert not re.search(pattern, bad), bad
    assert src.count("location") == 1 and src.count(".get(") == 1            # one parameter is read, once
    assert '"/check/"' in _read("sitemap.ts")


def test_every_email_goes_to_the_one_public_address():
    address = json.loads((FE / "site.config.json").read_text())["contactEmail"]
    for f in APP.rglob("*.tsx"):
        for m in re.findall(r"mailto:([^`\"'?]+)", f.read_text()):
            assert m.startswith((" ", "${site.contactEmail}")) or m == address, f"{f}: {m}"      # " ": prose about mailto links
