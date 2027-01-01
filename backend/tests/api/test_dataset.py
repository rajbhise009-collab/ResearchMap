"""/dataset/: the CSV holds every disagreement that stands and nothing else, in our own words: no cell but a paper's title
shares a long run of words with an abstract. The page describes it for search engines. Reads frontend/out."""
from __future__ import annotations

import csv
import functools
import io
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT, DATA = REPO / "frontend" / "out", REPO / "frontend" / "public" / "data"
pytestmark = pytest.mark.skipif(not (OUT / "dataset" / "index.html").exists(), reason="frontend not built")
RUN = 8


@functools.cache
def _rows() -> list[dict]:
    return list(csv.DictReader(io.StringIO((OUT / "dataset" / "disagreements.csv").read_text())))


def _words(s: str) -> list[str]:
    return re.findall(r"[^\W_]+", s.lower())


def test_it_holds_every_standing_disagreement_and_nothing_else():
    items = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    standing = {i["qid"] for i in items if i["kind"] == "disagreement" and i["status"] == "listed" and i["verdict"] == "genuine"}
    assert {r["record_id"] for r in _rows()} == standing and len(_rows()) == len(standing)
    for r in _rows():
        assert (OUT / "q" / r["record_id"] / "index.html").exists()
        assert r["paper_1_title"] and r["paper_2_title"] and r["checked_by"] == "AI"


def test_no_cell_of_ours_repeats_an_abstract():
    for r in _rows():
        for wid in (r["paper_1_openalex"], r["paper_2_openalex"]):
            for f in [*DATA.glob(f"library/*/paper/{wid}.json"), *DATA.glob(f"paper/{wid}.json")]:
                abstract = f" {' '.join(_words(json.loads(f.read_text()).get('abstract') or ''))} "
                for col, cell in r.items():
                    if col in ("paper_1_title", "paper_2_title"):
                        continue
                    w = _words(cell)
                    assert not [1 for i in range(len(w) - RUN + 1) if f" {' '.join(w[i:i + RUN])} " in abstract], (r["record_id"], col)


def test_most_rows_keep_their_summary():
    assert sum(bool(r["summary"]) for r in _rows()) >= 0.9 * len(_rows()) and all(r["question"] for r in _rows())


def test_the_page_describes_the_file():
    page = (OUT / "dataset" / "index.html").read_text()
    data = next(d for d in (json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)) if d["@type"] == "Dataset")
    assert 50 <= len(data["description"]) <= 5000
    assert data["distribution"][0]["contentUrl"].endswith("/dataset/disagreements.csv")
    assert data["variableMeasured"] == list(_rows()[0])
    assert "not yet validated" in page and "checked by AI, not by a person" in page
