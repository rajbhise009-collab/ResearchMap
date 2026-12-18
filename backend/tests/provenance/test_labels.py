"""Verification labels: assigned by code from existing records, never by hand; nothing is Independently validated;
pending review is a dated state, not a label; a label change is a new ledger version and a dated history event."""
from __future__ import annotations

import json

from backend.app.api import questions as Q
from backend.app.provenance import labels as L
from backend.app.provenance import ledger as P


def _world(tmp_path, *, audited=True, fw=True, auditor=None):
    pub, dom = tmp_path / "pub", tmp_path / "domains"
    (pub / "opportunity").mkdir(parents=True)
    (pub / "paper").mkdir()
    (pub / "libraries.json").write_text(json.dumps({"libraries": [{"slug": "lib", "snapshot_path": "/data"}]}))
    items = [
        {"id": "d", "slug": "d", "gap_type": "disagreement", "verdict": "genuine" if audited else None, "consumer": {}},
        {"id": "o", "slug": "opp-lib-orphan-openalex-w1-f1", "gap_type": "unfollowed_future_work", "consumer": {}},
        {"id": "l", "slug": "l", "gap_type": "unaddressed_limitation", "consumer": {}},
        {"id": "m", "slug": "m", "gap_type": "method_transfer", "consumer": {}},
    ]
    (pub / "opportunities.json").write_text(json.dumps({"items": items}))
    for it in items:
        (pub / "opportunity" / f"{it['slug']}.json").write_text(json.dumps(
            {**it, "evidence_trail": [{"kind": "future_work", "id": "openalex:W1:f1"}] if it["id"] == "o" else []}))
    (pub / "paper" / "W1.json").write_text(json.dumps({"wid": "W1", "claims": [{"id": "openalex:W1:c1", "text": "x"}]}))
    r = dom / "lib" / "reasoning"
    r.mkdir(parents=True)
    (r / "contradiction_audit.json").write_text(json.dumps({"date": "2026-09-30", "basis": "review against the abstracts",
                                                           "verdicts": [], **({"auditor": auditor} if auditor else {})}))
    if fw:
        (r / "fw_checked.json").write_text(json.dumps({"ids": ["openalex:W1:f1"]}))
    return pub, dom


def _by(snap):
    return {k: v["name"] for k, v in snap["lib"]["items"].items()}


HUMAN = {"kind": "human", "name": "A. Researcher"}


def test_labels_come_from_records_that_exist(tmp_path):
    pub, dom = _world(tmp_path)
    got = _by(L.snapshot(pub, dom, {}))
    # an audit whose record names no human auditor (every audit so far: Claude in a build session) is Machine-checked
    assert got == {"d": L.CHECKED, "opp-lib-orphan-openalex-w1-f1": L.CHECKED, "l": L.GENERATED, "m": L.GENERATED}
    why = L.snapshot(pub, dom, {})["lib"]["items"]["d"]
    assert why["since"] == "2026-09-30" and "Audited by AI during build" in why["why"] and "not Researcher-reviewed" in why["why"]


def test_researcher_reviewed_needs_a_named_human_auditor(tmp_path):
    pub, dom = _world(tmp_path, auditor=HUMAN)
    lab = L.snapshot(pub, dom, {})["lib"]["items"]["d"]
    assert lab["name"] == L.REVIEWED and lab["since"] == "2026-09-30" and "named person" in lab["why"]
    for i, who in enumerate([{"kind": "human"}, {"kind": "human", "name": " "}, {"kind": "human", "name": "Claude"},
                             {"kind": "ai", "name": "Claude Opus"}, "Raj"]):
        p, d = _world(tmp_path / f"w{i}", auditor=who)
        assert L.snapshot(p, d, {})["lib"]["items"]["d"]["name"] == L.CHECKED, who


def test_without_an_audit_or_a_recorded_check_everything_is_machine_generated(tmp_path):
    pub, dom = _world(tmp_path, audited=False, fw=False)
    assert set(_by(L.snapshot(pub, dom, {})).values()) == {L.GENERATED}


def test_nothing_is_independently_validated(tmp_path):
    pub, dom = _world(tmp_path)
    snap = L.snapshot(pub, dom, {})
    assert all(x["name"] != L.VALIDATED for x in snap["lib"]["items"].values())
    assert L.write(pub, dom, {})["counts"]
    idx = json.loads((pub / "labels-index.json").read_text())
    assert idx["names"][3] == L.VALIDATED and all(v[0] != 3 for v in idx["items"].values())
    assert len(idx["definitions"]) == 4 and json.loads((pub / "labels-summary.json").read_text())["validated"] == 0


def test_findings_are_machine_generated_and_counted(tmp_path):
    pub, dom = _world(tmp_path)
    assert L.snapshot(pub, dom, {})["lib"]["counts"]["finding"] == {L.GENERATED: 1}


def test_pending_review_is_a_dated_state_that_keeps_the_label_and_ends_when_audited(tmp_path):
    pub, dom = _world(tmp_path, audited=False)
    q = {L.result_id("lib", "d"): {"queued": "2026-12-17"}}
    lab = L.snapshot(pub, dom, q)["lib"]["items"]["d"]
    assert lab["name"] == L.GENERATED and lab["pending_since"] == "2026-12-17"
    pub2, dom2 = _world(tmp_path / "b", audited=True)
    ai = L.snapshot(pub2, dom2, q)["lib"]["items"]["d"]
    assert ai["name"] == L.CHECKED and ai["pending_since"] == "2026-12-17"         # an AI audit does not end it
    pub3, dom3 = _world(tmp_path / "c", audited=True, auditor=HUMAN)
    done = L.snapshot(pub3, dom3, q)["lib"]["items"]["d"]
    assert done["name"] == L.REVIEWED and "pending_since" not in done


def test_queue_adds_only_machine_only_items_of_the_kind_once(tmp_path):
    pub, dom = _world(tmp_path, audited=False)
    qp = tmp_path / "queue.json"
    assert L.queue_add("disagreement", pub, dom, "2026-12-17", qp) == 1
    assert L.queue_add("disagreement", pub, dom, "2026-12-18", qp) == 0
    assert json.loads(qp.read_text())["items"][L.result_id("lib", "d")]["queued"] == "2026-12-17"
    pub2, dom2 = _world(tmp_path / "b")
    assert L.queue_add("disagreement", pub2, dom2, "2026-12-17", tmp_path / "q2.json") == 1     # AI-audited: still needs a person
    pub3, dom3 = _world(tmp_path / "c", auditor=HUMAN)
    assert L.queue_add("disagreement", pub3, dom3, "2026-12-17", tmp_path / "q3.json") == 0     # a person reviewed it


def test_a_label_change_is_a_new_ledger_version_with_reason_and_date(tmp_path):
    pub, dom = _world(tmp_path, audited=False)
    led, cache = tmp_path / "ledger.jsonl", tmp_path / "cache"
    # (the ledger reads labels for the real repo's domains; here a library of this name has none, so it adds no label)
    P.sync(led, pub, cache, now="2026-12-17T00:00:00+00:00")
    before = P.latest(P.load(led))["result:lib/d"]
    assert "label" not in before
    rec = {**before, "label": L.REVIEWED, "label_why": "Hand audit", "label_since": "2026-12-18"}
    assert P._content(rec) != P._content(before)


def test_question_history_records_label_changes_and_queueing():
    prev = {"library": "lib", "kind": "disagreement", "papers": ["W1"], "verdict": None}
    cur = {**prev, "verdict": "genuine", "label": L.REVIEWED, "label_why": "Hand audit dated 2026-09-30."}
    ev = Q.diff_events("2026-12-17", prev, cur, source="t")
    labels = [e for e in ev if e["event"] == "label"]
    assert len(labels) == 1 and "Machine-generated → Researcher-reviewed" in labels[0]["detail"]
    assert "2026-09-30" in labels[0]["detail"]
    same = Q.diff_events("2026-12-18", cur, cur, source="t")
    assert not [e for e in same if e["event"] in ("label", "queued for review")]
    q = Q.diff_events("2026-12-17", prev, {**prev, "pending_since": "2026-12-17"}, source="t")
    assert [e["event"] for e in q] == ["queued for review"]
    first = Q.diff_events("2026-12-17", None, {**prev, "library": "lib"}, source="t")
    assert not [e for e in first if e["event"] == "label"]       # a default label on first listing says nothing


def test_the_published_labels_match_a_fresh_computation():
    pub = L.PUB
    for slug, d in L._libs(pub):
        assert json.loads((d / "labels.json").read_text()) == json.loads(json.dumps(L.library_labels(slug, d) | (
            {"counts": {**L.library_labels(slug, d)["counts"], **({"finding": {L.GENERATED: L.claim_counts(d)}}
                                                                    if L.claim_counts(d) else {})}})))
