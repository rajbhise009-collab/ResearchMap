"""Authors, open-access status, excerpts and study-design fields on paper records (paper_meta, the exporters).
No network: OpenAlex is a fake client."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.app.corpus import paper_meta as M
from backend.app.corpus import records

REPO = Path(__file__).resolve().parents[3]
PUB = REPO / "frontend" / "public" / "data"


def _rec(w, names=("Ada Lovelace", "Alan Turing"), oa=True, doi=None):
    return {"id": f"https://openalex.org/{w}", "doi": doi,
            "authorships": [{"author": {"display_name": n}} for n in names],
            "open_access": {"is_oa": oa, "oa_status": "gold" if oa else "closed",
                            "oa_url": "https://example.org/x.pdf" if oa else None}}


def test_entry_keeps_openalex_order_and_caps_names():
    many = [f"Author {i}" for i in range(80)]
    e = M.entry_from_record(_rec("W1", names=many))
    assert e["authors"][:2] == ["Author 0", "Author 1"] and len(e["authors"]) == M.MAX_AUTHORS
    assert e["n_authors"] == 80
    assert e["open_access"] == {"is_oa": True, "oa_status": "gold", "oa_url": "https://example.org/x.pdf"}
    assert M.entry_from_record({"id": "W2"})["open_access"] is None      # not recorded, not guessed


def test_summary_is_three_names_and_the_count():
    s = M.summary({"authors": ["A", "B", "C", "D"], "n_authors": 4, "is_oa": False, "oa_status": "closed"})
    assert s == {"authors": ["A", "B", "C"], "n_authors": 4, "is_oa": False, "oa_status": "closed"}
    assert M.summary({})["authors"] is None


def test_excerpt_copies_whole_sentences_then_cuts_at_a_word():
    a = "Background: Red meat is common. It is eaten often. " + "More words follow here " * 20
    e = M.excerpt(a)
    assert e.startswith("Red meat is common. It is eaten often.") and len(e) <= M.EXCERPT_MAX
    long = "word " * 100
    e2 = M.excerpt(long)
    assert e2.endswith("…") and len(e2) <= M.EXCERPT_MAX + 1 and " wor…" not in e2
    assert M.excerpt(None) is None and M.excerpt("   ") is None
    assert M.excerpt("Potential conflict of interest: Dr. X consults for Y. The study found Z.") is None
    # copied, never rewritten: every excerpt word is in the abstract
    assert all(w in a for w in e.split())


class FakeOA:
    """Answers list calls by id, list calls by DOI, and single-work calls (a merged id answers with the
    record it was merged into); counts calls."""
    def __init__(self, by_id, by_doi=None, merged=None):
        self.by_id, self.by_doi, self.merged, self.calls = by_id, by_doi or {}, merged or {}, []

    def _request(self, *, path, params=None, endpoint_label):
        self.calls.append((path, (params or {}).get("filter")))
        f = (params or {}).get("filter") or ""
        if path == "/works" and f.startswith("openalex_id:"):
            ids = f.split(":", 1)[1].split("|")
            return {"body": {"results": [self.by_id[i] for i in ids if i in self.by_id]}, "headers": {}}
        if path == "/works" and f.startswith("doi:"):
            ds = f.split(":", 1)[1].split("|")
            return {"body": {"results": [self.by_doi[d] for d in ds if d in self.by_doi]}, "headers": {}}
        w = path.rsplit("/", 1)[-1]
        if w in self.merged:
            return {"body": self.merged[w], "headers": {}}
        raise RuntimeError("404")


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "STORE", tmp_path / "openalex_meta.json")
    monkeypatch.setattr(M, "live_papers", lambda: {"W1": "lib", "W2": "lib", "W3": "lib", "W4": "lib", "W5": "lib"})
    monkeypatch.setattr(M, "live_dois", lambda: {"W2": "https://doi.org/10.1/two"})
    full = tmp_path / "full"
    (full / "lib").mkdir(parents=True)
    (full / "lib" / "snowball.json").write_text(json.dumps({"records": [_rec("W1")]}))
    return full


def test_fill_uses_local_records_then_openalex_and_never_asks_twice(store):
    fake = FakeOA(by_id={"W3": _rec("W3", oa=False)},
                  by_doi={"10.1/two": _rec("W9", doi="https://doi.org/10.1/two")},
                  merged={"W4": _rec("W7")})
    r = M.fill(fake, today="2026-12-18", full_root=store)
    assert r == {"live": 5, "already": 0, "from_local": 1, "fetched": 3, "not_found": 1, "openalex_calls": 4}
    w = M.load()
    assert w["W1"]["open_access"]["is_oa"] is True and "fetched" not in w["W1"]          # local, no network
    assert w["W2"]["matched_by"] == "doi" and w["W4"]["matched_by"] == "merged record"
    assert w["W3"]["open_access"]["is_oa"] is False and "matched_by" not in w["W3"]
    assert w["W5"]["not_found"] is True
    again = FakeOA(by_id={})
    assert M.fill(again, full_root=store)["openalex_calls"] == 0 and again.calls == []


def test_for_paper_falls_back_to_the_slim_record(monkeypatch):
    monkeypatch.setattr(M, "_SLIM_CACHE", {"lib": {"W8": records.slim(_rec("W8", oa=False))}})
    got = M.for_paper("W8", "lib", store={})
    assert got["authors"] == ["Ada Lovelace", "Alan Turing"] and got["is_oa"] is False
    none = M.for_paper("W0", "lib", store={})
    assert none == {"authors": None, "n_authors": None, "is_oa": None, "oa_status": None, "oa_url": None}


def test_slim_keeps_open_access_only_when_openalex_gave_it():
    assert records.slim(_rec("W1"))["open_access"]["oa_status"] == "gold"
    assert "open_access" not in records.slim({"id": "W1"})


def test_study_design_publishes_values_and_status_without_bookkeeping(tmp_path):
    d = tmp_path / "lib"
    d.mkdir()
    (d / "W1.json").write_text(json.dumps({
        "schema_version": "study-design-v1", "paper_id": "openalex:W1", "input_source": "abstract",
        "model": "gemini:x", "prompt_hash": "abc", "fields": {
            "population": {"value": "adults", "source_sentence": "We studied adults.", "status": "reported"},
            "design": {"value": "not reported", "source_sentence": "not reported", "status": "not reported",
                       "note": "the quoted sentence was not found in the paper text"},
            "code_availability": {"value": "x", "source_sentence": "y", "status": "reported"}}}))
    sd = M.study_design("lib", "W1", sd_dir=tmp_path)
    assert set(sd) == {"schema_version", "input_source", "fields"}
    assert set(sd["fields"]) == {"population", "design"}            # only the shown fields
    assert sd["fields"]["design"]["note"].startswith("the quoted sentence")
    assert "prompt_hash" not in json.dumps(sd) and "gemini" not in json.dumps(sd)
    assert M.study_design("lib", "W2", sd_dir=tmp_path) is None


# ---- the published snapshot -------------------------------------------------------------------------------

def _libs():
    return json.loads((PUB / "libraries.json").read_text())["libraries"]


def _dir(lib):
    return PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")


def test_every_published_paper_row_carries_authors_open_access_and_excerpt_keys():
    for lib in _libs():
        items = json.loads((_dir(lib) / "papers.json").read_text())["items"]
        for p in items:
            assert {"authors", "n_authors", "is_oa", "oa_status", "excerpt"} <= set(p), (lib["slug"], p["wid"])
            if p["authors"]:
                assert len(p["authors"]) <= 3 and p["n_authors"] >= len(p["authors"])
        # the store covers every live paper: at most a handful have no names in OpenAlex
        assert sum(1 for p in items if not p["authors"]) <= 2, lib["slug"]


def test_published_study_design_matches_the_extraction_files():
    n = 0
    for f in (REPO / "data" / "studydesign").glob("*/W*.json"):
        slug, w = f.parent.name, f.stem
        p = PUB / "library" / slug / "paper" / f"{w}.json"
        if not p.exists():
            continue        # a paper no longer live
        pub = json.loads(p.read_text())["study_design"]
        src = json.loads(f.read_text())["fields"]
        for k, v in pub["fields"].items():
            assert v["value"] == src[k]["value"] and v["status"] == src[k]["status"], (slug, w, k)
        n += 1
    assert n > 0


def test_matrix_counts_text_read_per_finding():
    for lib in _libs():
        m = json.loads((_dir(lib) / "matrix.json").read_text())
        read_full = {p["wid"]: p["abstract_only"] is False for p in m["papers"]}
        for f in m["findings"]:
            ws = {c["wid"] for c in m["cells"] if c["finding"] == f["slug"]}
            assert f["n_papers"] == len(ws), f["slug"]
            assert f["n_fulltext"] == sum(read_full[w] for w in ws), f["slug"]
