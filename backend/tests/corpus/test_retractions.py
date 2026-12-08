"""Retraction flags: OpenAlex is_retracted, flags only, never 'not retracted'."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from backend.app.corpus import retractions as rx

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"


class FakeClient:
    def __init__(self, flagged, missing=()):
        self.flagged, self.missing, self.calls = set(flagged), set(missing), []

    def _request(self, *, path, params, endpoint_label):
        assert path == "/works" and params["filter"].startswith("ids.openalex:") and "select" in params
        ids = params["filter"].split(":", 1)[1].split("|")
        assert len(ids) <= rx.BATCH
        self.calls.append(ids)
        return {"body": {"results": [{"id": f"https://openalex.org/{w}", "is_retracted": w in self.flagged,
                                      "title": f"T {w}"} for w in ids if w not in self.missing]}}


def test_check_batches_and_keeps_only_flags():
    papers = {"a": [f"W{i}" for i in range(1, 80)], "b": ["W5", "W200"]}
    c = FakeClient(flagged={"W5"}, missing={"W7"})
    rec = rx.check(c, papers, today="2026-12-08")
    assert len(c.calls) == 2 and rec["calls"] == 2 and rec["n_checked"] == 80
    assert rec["retracted"] == {"W5": {"libraries": ["a", "b"], "title": "T W5"}}
    assert rec["not_found_in_openalex"] == ["W7"]
    assert "W6" not in json.dumps(rec["retracted"])            # no 'not retracted' list


def test_flags_for_papers_and_results():
    rec = {"retracted": {"W5": {}}, "checked_on": "2026-12-08"}
    assert rx.flag_for("openalex:W5", rec) == {"source": "OpenAlex", "checked_on": "2026-12-08"}
    assert rx.flag_for("W6", rec) is None
    assert rx.flag_for_result(["openalex:W1", "openalex:W5"], rec)["papers"] == ["W5"]
    assert rx.flag_for_result(["openalex:W1"], rec) is None


def test_annotate_writes_flags_and_removes_stale_ones(tmp_path):
    pub = tmp_path
    (pub / "library" / "x" / "paper").mkdir(parents=True)
    (pub / "library" / "x" / "opportunity").mkdir()
    (pub / "paper").mkdir()
    (pub / "opportunity").mkdir()
    (pub / "libraries.json").write_text(json.dumps({"libraries": [
        {"slug": "l", "snapshot_path": "/data"}, {"slug": "x", "snapshot_path": "/data/library/x"}]}))
    (pub / "library/x/paper/W5.json").write_text(json.dumps({"wid": "W5"}))
    (pub / "library/x/paper/W6.json").write_text(json.dumps({"wid": "W6", "retraction": {"source": "OpenAlex"}}))
    (pub / "library/x/opportunity/o1.json").write_text(json.dumps({"a_paper_id": "openalex:W5", "b_paper_id": "openalex:W6"}))
    (pub / "library/x/opportunity/o2.json").write_text(json.dumps({"supporting_papers": [{"paper_id": "openalex:W6"}]}))
    n = rx.annotate(pub, {"retracted": {"W5": {}}, "checked_on": "2026-12-08"})
    assert n == {"papers_flagged": 1, "results_flagged": 1}
    assert json.loads((pub / "library/x/paper/W5.json").read_text())["retraction"]["checked_on"] == "2026-12-08"
    assert "retraction" not in json.loads((pub / "library/x/paper/W6.json").read_text())       # stale flag removed
    assert json.loads((pub / "library/x/opportunity/o1.json").read_text())["retraction_flag"]["papers"] == ["W5"]
    assert "retraction_flag" not in json.loads((pub / "library/x/opportunity/o2.json").read_text())


def test_the_committed_record_and_snapshot_agree():
    rec = rx.load()
    assert rec["checked_on"] and set(rec) >= {"retracted", "n_checked", "source"}
    assert not any(k in json.dumps(rec).lower() for k in ('"not_retracted"', "not retracted\""))
    for w, r in rec["retracted"].items():
        for slug in r["libraries"]:
            d = rx.PUB if slug == "llm-calibration" else rx.PUB / "library" / slug
            assert json.loads((d / "paper" / f"{w}.json").read_text()).get("retraction"), (slug, w)


@pytest.mark.skipif(not OUT.exists(), reason="needs a built static export (npm run build)")
def test_built_site_flags_and_never_says_not_retracted():
    rec = rx.load()
    for w in rec["retracted"]:
        page = OUT / "paper" / w / "index.html"
        assert "Retracted." in re.sub(r"<[^>]+>", " ", page.read_text()), w
    for f in list(OUT.rglob("index.html"))[:2000]:
        assert "not retracted" not in f.read_text().lower(), f


def test_missing_ids_are_resolved_through_redirects():
    class C:
        def _request(self, *, path, params, endpoint_label):
            w = path.rsplit("/", 1)[-1]
            if w == "W404":
                raise RuntimeError("404")
            return {"body": {"id": f"https://openalex.org/N{w}", "title": "t", "is_retracted": w == "WR"}}
    rec = {"not_found_in_openalex": ["W1", "WR", "W404"], "retracted": {}, "checked_on": "2026-12-08"}
    r = rx.resolve_missing(C(), rec, {"W1": ["a"]})
    assert r["merged"]["W1"] == {"into": "NW1", "libraries": ["a"], "title": "t", "is_retracted": False}
    assert r["real_gaps"] == [{"wid": "W404", "libraries": [], "why": "RuntimeError"}]
    rec["resolved"] = r
    assert rx.flag_for("WR", rec) and not rx.flag_for("W1", rec)        # a merged id whose target is retracted


def test_the_committed_resolution():
    r = rx.load()["resolved"]
    # every id not found is accounted for: merged, a merge we refuse to follow, or a real gap
    assert (len(r["merged"]) + len(r.get("merge_rejected", {})) + len(r["real_gaps"])
            == len(rx.load()["not_found_in_openalex"]))
