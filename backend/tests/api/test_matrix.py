"""Evidence matrix: papers against listed findings, from existing data only."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from backend.app.api import matrix as mx

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"


def test_cells_come_from_card_fields():
    d = {"consumer": {"kind_id": "disagreement"}, "a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2"}
    assert mx.cells_for(d, {}) == {"W1": "conflicts", "W2": "conflicts"}
    o = {"consumer": {"kind_id": "unfollowed_future_work"},
         "evidence_trail": [{"kind": "future_work", "paper_id": "openalex:W3", "id": "openalex:W3:f1"},
                            {"kind": "paper", "paper_id": "openalex:W9"}]}
    assert mx.cells_for(o, {}) == {"W3": "supports"}                        # later near papers are not marked
    assert mx.cells_for(o, {"openalex:W3:f1": ["W4"]}) == {"W3": "supports", "W4": "partly addresses"}
    lim = {"consumer": {"kind_id": "unaddressed_limitation"}, "supporting_paper_ids": ["openalex:W5", "openalex:W6"]}
    assert mx.cells_for(lim, {}) == {"W5": "supports", "W6": "supports"}


def test_committed_matrices_cover_listed_findings_only():
    libs = json.loads((mx.PUB / "libraries.json").read_text())["libraries"]
    for lib in libs:
        d = mx.PUB if lib["snapshot_path"] == "/data" else mx.PUB / lib["snapshot_path"].removeprefix("/data/")
        m = json.loads((d / "matrix.json").read_text())
        assert m == mx.build(d, lib["slug"]), lib["slug"]                       # reproducible from the data
        listed = {i["slug"] for i in json.loads((d / "opportunities.json").read_text())["items"]
                  if i.get("verdict") in mx.SHOWN}
        assert {f["slug"] for f in m["findings"]} <= listed
        papers = {p["wid"] for p in json.loads((d / "papers.json").read_text())["items"]}
        assert {c["wid"] for c in m["cells"]} <= papers
        assert {c["mark"] for c in m["cells"]} <= set(m["marks"])


@pytest.mark.skipif(not OUT.exists(), reason="needs a built static export (npm run build)")
def test_brief_pages_show_their_matrix():
    for slug in ("red-meat-and-health", "social-media-and-teen-depression"):
        html = (OUT / "briefs" / slug / "index.html").read_text()
        assert "Evidence matrix" in html and 'role="region"' in html and "tabindex=\"0\"" in html
        assert re.search(r">(supports|conflicts|partly)<", html)
    assert (OUT / "matrix" / "index.html").is_file()
