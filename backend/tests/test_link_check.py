"""tools/qa/link_check.py: only a clear "not there" counts as broken; a refusal or a timeout never does."""
from __future__ import annotations

import importlib.util
import json
import re
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("link_check", REPO / "tools" / "qa" / "link_check.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)


def test_a_doi_is_broken_only_when_doi_org_says_it_does_not_exist():
    assert L.doi_state(200, '{"responseCode": 1}') == L.OK
    assert L.doi_state(404, '{"responseCode": 100}') == L.BROKEN
    assert L.doi_state(500, '{"responseCode": 2}') == L.doi_state(429, "slow down") == L.doi_state(0, "") == L.UNKNOWN


def test_a_refused_link_is_not_a_broken_link():
    assert {L.link_state(s) for s in (404, 410)} == {L.BROKEN}
    assert {L.link_state(s) for s in (0, 401, 403, 429, 500, 503)} == {L.UNKNOWN}
    assert L.link_state(200) == L.OK


def test_every_paper_is_read_once_and_dois_are_bare(tmp_path):
    for lib in ("a", "b"):
        d = tmp_path / "library" / lib / "paper"
        d.mkdir(parents=True)
        (d / "W1.json").write_text(json.dumps({"wid": "W1", "doi": "https://doi.org/10.1/X", "oa_url": None}))
    (tmp_path / "libraries.json").write_text(json.dumps({"libraries": [{"snapshot_path": f"/data/library/{x}"} for x in "ab"]}))
    assert L.papers(tmp_path) == {"W1": {"doi": "10.1/X", "url": None}}
    assert L.bare_doi("doi: 10.1/x") == "10.1/x"


def test_hosts_are_asked_slowly():
    pace, t = L.Pace(0.05), time.monotonic()
    for _ in range(4):
        pace.wait("h")
    assert time.monotonic() - t >= 0.14


def test_no_connection_is_not_a_page_full_of_dead_hosts(monkeypatch):
    monkeypatch.setattr(L, "get", lambda url, timeout=15: (-1, ""))
    assert L.check_links({"W1": {"doi": None, "url": "https://x.test/a"}}) == {"W1": (L.UNKNOWN, "https://x.test/a")}


def test_a_host_that_shows_programs_a_robot_check_is_never_called_broken(monkeypatch):
    monkeypatch.setattr(L, "get", lambda url, timeout=15: (200, "") if "doi.org" in url else (404, ""))
    got = L.check_links({"W1": {"doi": None, "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC1/pdf/a.pdf"}, "W2": {"doi": None, "url": "https://x.test/a"}})
    assert got["W1"][0] == L.UNKNOWN and got["W2"][0] == L.BROKEN


def test_the_dead_links_that_were_found_are_not_published():
    fixes = json.loads((REPO / "data" / "link_fixes.json").read_text())
    papers = L.papers()
    for wid, fix in fixes["links"].items():
        assert papers[wid]["url"] != fix["was"], wid            # the paper itself is still there
    code = (REPO / "frontend" / "lib" / "doi.ts").read_text()
    listed = set(re.findall(r'"(10\.[^"]+)"', code.split("UNREGISTERED_DOIS = new Set([")[1].split("]")[0]))
    assert listed == set(fixes["unregistered_dois"].values())


def test_a_replacement_link_is_used_only_while_openalex_gives_the_dead_one(monkeypatch):
    from backend.app.corpus import paper_meta as M
    monkeypatch.setattr(M, "_link_fixes", lambda: {"W1": {"was": "dead", "now": "alive"}, "W2": {"was": "dead", "now": None}})
    oa = lambda url: {"open_access": {"is_oa": True, "oa_status": "gold", "oa_url": url}}
    got = lambda w, url: M.for_paper(w, store={w: oa(url)})["oa_url"]
    assert [got("W1", "dead"), got("W1", "new"), got("W2", "dead"), got("W3", "dead")] == ["alive", "new", None, "dead"]
