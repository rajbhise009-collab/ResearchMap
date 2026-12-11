"""A disagreement nobody has checked by hand is "Not yet checked", drawn as a dashed circle.

Owner's rule: a not-yet-checked disagreement (verdict "unaudited") is never drawn or worded like a set-aside one
(hollow diamond) or a real one (filled vermilion diamond). This covers the data side (the status written into each
terrain mark) and the two pictures made in Python: the library tile svg and the share-card terrain. The site side
(map, mark list, search, record page) is checked in a browser by tools/qa/status_checks.py.
"""
from __future__ import annotations

import json

import pytest

pytest.importorskip("numpy")

from tools.terrain import build_terrain as bt  # noqa: E402

DIAMOND_RE = "l6 6-6 6-6-6z"      # the diamond path of tile_svg
FAULT_FILL = "#F2643D"             # the filled vermilion of a real disagreement


def test_mark_status_follows_the_hand_audit_only():
    assert bt.mark_status("genuine") == "real"
    assert bt.mark_status("artifact") == "set-aside"
    assert bt.mark_status("duplicate") == "set-aside"
    for v in ("unaudited", None, "", "something-new"):
        assert bt.mark_status(v) == "unchecked", v


def _library(tmp_path, monkeypatch, verdicts: list[str | None]):
    """A tiny public data folder: one library, one disagreement record per verdict, each on two papers."""
    q = tmp_path / "questions"
    q.mkdir()
    items, pos = [], {}
    for i, v in enumerate(verdicts):
        qid = f"QT{i}"
        wa, wb = f"W{i}a", f"W{i}b"
        pos[wa], pos[wb] = [10.0 * i, 5.0], [10.0 * i + 4, 9.0]
        items.append({"qid": qid, "kind": "disagreement", "library": "lib", "title": f"pair {i}", "status": "listed",
                      "verdict": v})
        (q / f"{qid}.json").write_text(json.dumps({"paper_ids": [wa, wb]}))
    (q / "index.json").write_text(json.dumps({"items": items}))
    monkeypatch.setattr(bt, "PUBLIC", tmp_path)
    return pos


def test_unaudited_disagreement_mark_is_unchecked_never_set_aside_or_real(tmp_path, monkeypatch):
    pos = _library(tmp_path, monkeypatch, ["unaudited", "genuine", "artifact", "duplicate", None])
    got = {m["id"]: m["status"] for m in bt.marks("lib", pos)}
    assert got == {"QT0": "unchecked", "QT1": "real", "QT2": "set-aside", "QT3": "set-aside", "QT4": "unchecked"}


def test_every_unaudited_record_in_the_committed_data_is_an_unchecked_mark():
    idx = json.loads((bt.PUBLIC / "questions" / "index.json").read_text())["items"]
    for slug in sorted({r["library"] for r in idx}):
        mine = [r for r in idx if r["library"] == slug and r["kind"] == "disagreement" and r["status"] == "listed"]
        unaudited = {r["qid"] for r in mine if r["verdict"] == "unaudited"}
        marks = json.loads((bt.PUBLIC / "terrain" / f"{slug}.json").read_text())["marks"]
        drawn = {m["id"]: m["status"] for m in marks if m["kind"] == "disagreement"}
        for qid in unaudited & set(drawn):
            assert drawn[qid] == "unchecked", f"{slug} {qid}: unaudited drawn as {drawn[qid]}"


def _site(status: str) -> dict:
    return {"bbox": [0, 0, 100, 100], "contours": [], "papers": [["W1", 20, 20], ["W2", 60, 60]],
            "marks": [{"id": "Q1", "kind": "disagreement", "status": status, "pts": [[20, 20], [60, 60]]}]}


def test_tile_svg_draws_unchecked_as_dashed_circles():
    svg = bt.tile_svg(_site("unchecked"))
    assert svg.count("<circle") == 2 and svg.count("stroke-dasharray") == 2
    assert DIAMOND_RE not in svg and FAULT_FILL not in svg


def test_tile_svg_keeps_real_filled_and_set_aside_hollow():
    real, aside = bt.tile_svg(_site("real")), bt.tile_svg(_site("set-aside"))
    assert real.count(DIAMOND_RE) == 2 and FAULT_FILL in real and "stroke-dasharray" not in real
    assert aside.count(DIAMOND_RE) == 2 and FAULT_FILL not in aside and "stroke-dasharray" not in aside


def test_share_card_terrain_draws_unchecked_as_dashed_circles():
    pytest.importorskip("playwright")
    from tools.og import make_og_images as og
    tr = {"bbox": [0, 0, 100, 100], "contours": [], "papers": [["W1", 20, 20], ["W2", 60, 60]]}
    lit = [[20, 20], [60, 60]]
    unchecked = og.terrain_svg(tr, lit, "disagreement", "unchecked")
    assert unchecked.count("data-shape='circle-dash'") == 2 and "stroke-dasharray='5 5'" in unchecked
    assert "diamond" not in unchecked and og.FAULT not in unchecked
    aside = og.terrain_svg(tr, lit, "disagreement", "set-aside")
    assert aside.count("data-shape='diamond-open'") == 2 and og.FAULT not in aside
    real = og.terrain_svg(tr, lit, "disagreement", "real")
    assert real.count("data-shape='diamond'") == 2 and og.FAULT in real
    with pytest.raises(ValueError):          # a disagreement is never drawn without its status
        og.terrain_svg(tr, lit, "disagreement")
