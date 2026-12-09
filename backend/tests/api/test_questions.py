"""Question records v1: stable ids, every listed open question, disagreement
and limitation has a record, append-only dated history, related questions
are proposals only."""
from __future__ import annotations

import json

from backend.app.api import questions as Q

PUB = Q.PUB


def test_ids_are_stable_hashes_of_what_the_record_is_about():
    a = "fw:openalex:W123:f1"
    assert Q.qid(a) == Q.qid(a) and Q.qid(a).startswith("Q") and len(Q.qid(a)) == 8
    assert Q.qid(a) != Q.qid("fw:openalex:W123:f2")
    assert Q.anchor_of("lib", {"gap_type": "unfollowed_future_work",
                               "slug": "opp-lib-orphan-openalex-w123-f1"}) == a
    assert Q.anchor_of("lib", {"gap_type": "unaddressed_limitation",
                               "slug": "opp-lib-persist-small-sample-size"}) == "lim:lib:small-sample-size"
    d = {"gap_type": "disagreement", "slug": "opp-contra-lib-03-x", "a_paper_id": "openalex:W1",
         "b_paper_id": "openalex:W2", "a_text": "x", "b_text": "y"}
    assert Q.anchor_of("lib", d) == Q.anchor_of("lib", {**d, "slug": "opp-contra-lib-07-x"})   # re-ranked: same record


def test_history_events():
    s1 = {"library": "lib", "kind": "open question", "slug": "s", "title": "t", "papers": ["W1"], "verdict": None}
    assert [e["event"] for e in Q.diff_events("d1", None, s1, source="x")] == ["first listed"]
    s2 = {**s1, "papers": ["W1", "W2"]}
    ev = Q.diff_events("d2", {**s1, "listed": True}, s2, source="x")
    assert ev[0]["event"] == "evidence added" and ev[0]["paper_ids"] == ["W2"] and ev[0]["date"] == "d2"
    assert [e["event"] for e in Q.diff_events("d3", {**s2, "listed": True}, None, source="x")] == ["no longer listed"]
    assert [e["event"] for e in Q.diff_events("d4", {**s2, "listed": False}, s2, source="x")] == ["listed again"]
    dis = {**s1, "kind": "disagreement", "verdict": "unaudited"}
    ev = Q.diff_events("d5", {**dis, "listed": True}, {**dis, "verdict": "genuine"}, source="x")
    assert [e["event"] for e in ev] == ["audited"] and "genuine" in ev[0]["detail"]


def test_every_listed_question_disagreement_and_limitation_has_a_record_and_a_link():
    reg = json.loads((Q.DIR / "registry.json").read_text())["records"]
    by_result = json.loads((PUB / "questions" / "by-result.json").read_text())
    cur = Q.snapshot_state(Q._working_reader(PUB))
    assert cur and set(cur) <= set(reg)
    for a, s in cur.items():
        r = reg[a]
        assert r["qid"] == Q.qid(a) and r["state"]["listed"] is True
        assert by_result[f"/gap/{s['slug']}/"] == r["qid"]
        doc = json.loads((PUB / "questions" / f"{r['qid']}.json").read_text())
        own = [e for e in doc["history"] if e.get("source") not in ("Crossref", "OpenAlex")]
        # the record's own history starts with "first listed" (a paper's earlier correction may precede it)
        assert own and own[0]["event"] == "first listed" and own[0]["date"]
        assert all(e["paper_ids"] is not None for e in doc["history"])


def test_history_is_append_only_unique_and_related_links_are_proposals():
    hist = [json.loads(l) for l in (Q.DIR / "history.jsonl").read_text().splitlines() if l.strip()]
    keys = [Q._ekey(e) for e in hist]
    assert len(keys) == len(set(keys))
    ids = [r["qid"] for r in json.loads((Q.DIR / "registry.json").read_text())["records"].values()]
    assert len(ids) == len(set(ids))
    for f in list((PUB / "questions").glob("Q*.json"))[:50]:
        d = json.loads(f.read_text())
        assert "never merged" in d["related_note"]
        assert all(x["qid"] != d["qid"] and x["why"] for x in d["related_proposals"])


def test_how_we_know_comes_from_the_provenance_ledger():
    import pytest
    led = Q.REPO_ROOT / "data" / "provenance" / "ledger.jsonl"
    if not led.exists():
        pytest.skip("no provenance ledger on this branch")
    pdir = PUB / "questions" / "provenance"
    idx = json.loads((PUB / "questions" / "index.json").read_text())["items"]
    for r in idx:
        if r["status"] != "listed":
            continue
        doc = json.loads((pdir / f"{r['qid']}.json").read_text())
        assert doc["items"] and doc["items"][0]["id"].startswith("result:"), r["qid"]
        assert all(it["version"] >= 1 for it in doc["items"])
