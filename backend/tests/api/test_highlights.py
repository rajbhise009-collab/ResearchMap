"""Home highlight cards: picked by code, rotated by the weekly run, no ranking."""
from __future__ import annotations

import json

from backend.app.api import highlights as H


def _recs():
    out = []
    for i in range(6):
        out.append({"qid": f"QOPEN{i}", "kind": "open question", "library": f"lib{i % 3}",
                    "title": f"open {i}", "status": "listed", "verdict": None})
    out += [{"qid": "QDIS1", "kind": "disagreement", "library": "lib0", "title": "d1", "status": "listed", "verdict": "genuine"},
            {"qid": "QDIS2", "kind": "disagreement", "library": "lib1", "title": "d2", "status": "listed", "verdict": "artifact"},
            {"qid": "QDIS3", "kind": "disagreement", "library": "lib2", "title": "d3", "status": "listed", "verdict": "unaudited"},
            {"qid": "QLIM1", "kind": "limitation", "library": "lib1", "title": "l1", "status": "listed", "verdict": None},
            {"qid": "QGONE", "kind": "limitation", "library": "lib2", "title": "gone", "status": "no longer listed", "verdict": None}]
    return out


def test_one_card_per_slot_from_its_pool():
    cards = H.pick(_recs(), "2026-12-07")
    kinds = [c["slot"] for c in cards]
    assert kinds == ["open-question", "disagreement", "limitation", "open-question-2"]
    assert cards[1]["qid"] == "QDIS1"                      # only hand-checked real conflicts
    assert cards[2]["qid"] == "QLIM1"                      # never a record no longer listed
    assert len({c["qid"] for c in cards}) == 4


def test_same_data_same_cards_and_rotation_changes_the_draw():
    a = H.pick(_recs(), "2026-12-07")
    assert a == H.pick(_recs(), "2026-12-07")
    draws = {tuple(c["qid"] for c in H.pick(_recs(), f"2026-{w:02d}-01")) for w in range(1, 13)}
    assert len(draws) > 1


def test_empty_pools_are_skipped():
    recs = [r for r in _recs() if r["kind"] == "open question"]
    assert [c["slot"] for c in H.pick(recs, "x")] == ["open-question", "open-question-2"]


def test_rotation_key_is_the_latest_run(tmp_path):
    p = tmp_path / "runs.json"
    p.write_text(json.dumps({"runs": [{"label": "2026-12-07"}, {"label": "2026-11-30"}]}))
    assert H.rotation_key(p) == "2026-12-07"
    assert H.rotation_key(tmp_path / "none.json") == "initial"


def test_published_file_matches_the_data():
    """The published cards are exactly the draw for the rotation they record,
    from the current question records. (A weekly run records its label before
    its own preflight tests and regenerates the cards later in the run, so the
    rotation may be one run behind here; the cards must still match the data.)"""
    pub = json.loads((H.PUB / "highlights.json").read_text())
    recs = json.loads((H.PUB / "questions" / "index.json").read_text())["items"]
    assert pub["items"] and all(c["status"] == "listed" for c in pub["items"])
    assert pub["items"] == H.pick(recs, pub["rotation"]), \
        "frontend/public/data/highlights.json is stale: python -m backend.app.api.highlights"
