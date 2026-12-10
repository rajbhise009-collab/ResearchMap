"""The terrain does not reshuffle: positions are fixed once made, and a paper added
later is placed beside its most similar existing papers (tools/terrain/build_terrain.py).

The 1% rule: two consecutive builds with 5 papers added move no existing paper by more
than 1% of the map's width. The test runs the real code path (first layout, then
placement of the newcomers), on a real library's texts.
"""
from __future__ import annotations

import json
import math

import pytest

pytest.importorskip("sklearn")
pytest.importorskip("scipy")
pytest.importorskip("skimage")

from tools.terrain import build_terrain as bt  # noqa: E402

LIBS = json.loads((bt.PUBLIC / "libraries.json").read_text())["libraries"]


def _texts(slug: str) -> dict[str, str]:
    return bt.library_texts(next(l for l in LIBS if l["slug"] == slug))


@pytest.mark.parametrize("slug", [l["slug"] for l in LIBS])
def test_five_new_papers_move_no_existing_paper(slug):
    texts = _texts(slug)
    wids = sorted(texts)
    old = {w: texts[w] for w in wids[:-5]}
    first = bt.first_layout(old)                      # the one-time layout
    second = bt.place_new(texts, first)               # next run: five papers added
    assert set(second) == set(texts)
    moved = max(math.dist(first[w], second[w]) for w in first)
    assert moved <= 0.01 * bt.W, (slug, moved)        # the rule; in practice nothing moves at all
    assert moved == 0.0


def test_new_papers_land_beside_their_most_similar_papers():
    texts = _texts("diet-and-mortality")
    wids = sorted(texts)
    first = bt.first_layout({w: texts[w] for w in wids[:-5]})
    second = bt.place_new(texts, first)
    from sklearn.metrics.pairwise import cosine_similarity
    placed = sorted(first)
    _, X = bt._vectorize([texts[w] for w in placed + wids[-5:]])
    S = cosine_similarity(X[len(placed):], X[:len(placed)])
    for i, w in enumerate(wids[-5:]):
        nearest = placed[int(S[i].argmax())]
        others = sorted(math.dist(first[nearest], first[p]) for p in placed if p != nearest)
        median = others[len(others) // 2]
        # inside the nearer half of the map around its most similar paper
        assert math.dist(second[w], first[nearest]) < median, (w, nearest)


def test_placement_is_deterministic():
    texts = _texts("nudge-effectiveness")
    wids = sorted(texts)
    first = bt.first_layout({w: texts[w] for w in wids[:-5]})
    assert bt.place_new(texts, first) == bt.place_new(texts, first)


def test_a_paper_that_leaves_the_library_keeps_its_place():
    """Retire, never remove: the position file keeps every paper ever placed."""
    lib = next(l for l in LIBS if l["slug"] == "nudge-effectiveness")
    site, keep = bt.build_library(lib)
    assert set(keep["papers"]) >= {p[0] for p in site["papers"]}


def test_the_committed_terrain_matches_the_data():
    """Fails when the data changed and the terrain was not rebuilt (run: python -m tools.terrain.build_terrain).
    Positions, papers and marks are compared exactly; contour lines and region labels are redrawn on every run and
    differ in the last decimals between platforms, so they are not (see _same in tools/terrain/build_terrain.py)."""
    assert bt.main(["--check"]) == 0


def test_each_terrain_file_is_small_and_has_no_pipeline_keys():
    import gzip
    for f in sorted(bt.OUT_DIR.glob("*.json")):
        raw = f.read_bytes()
        assert len(gzip.compress(raw)) < 60_000, f.name
        d = json.loads(raw)
        assert set(d) == {"slug", "W", "H", "n", "bbox", "caption", "papers", "contours", "regions", "marks"}
        keys = set()

        def walk(o):
            if isinstance(o, dict):
                keys.update(o); [walk(v) for v in o.values()]
            elif isinstance(o, list):
                [walk(v) for v in o]
        walk(d)
        assert not {k for k in keys if any(t in k.lower() for t in ("cost", "inr", "prompt", "ledger", "api_key", "model"))}, f.name


def test_the_currency_check_catches_a_stale_paper_but_not_float_drift_in_the_contours():
    p = bt.OUT_DIR / "nudge-effectiveness.json"
    d = json.loads(p.read_text())
    stale = {**d, "papers": d["papers"][:-1], "n": d["n"] - 1}
    assert not bt._same(p, json.dumps(stale), stale)                      # a missing paper is stale
    marks = {**d, "marks": d["marks"][:-1]}
    assert not bt._same(p, json.dumps(marks), marks)                      # a missing mark is stale
    drift = {**d, "contours": [{**d["contours"][0], "d": "M0 0"}] + d["contours"][1:]}
    assert bt._same(p, json.dumps(drift), drift)                          # redrawn lines differ in the last decimals
