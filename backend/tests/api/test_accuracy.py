"""/accuracy: every figure comes from committed data; 'not yet validated'
stays; nothing unmeasured is presented as measured."""
from __future__ import annotations

import json

from backend.app.api import accuracy as A


def test_the_committed_accuracy_data_is_current():
    assert json.loads((A.PUB / "accuracy.json").read_text()) == json.loads(json.dumps(A.build()))


def test_figures_match_their_sources():
    d = A.build()
    v = json.loads((A.PUB / "validation.json").read_text())
    assert d["status_line"] == "Not yet validated."
    assert d["validation_v1"]["verdict"] == v["verdict"] and d["validation_v1"]["rows"][0]["auc"] == v["engine_auc"]
    au = d["disagreement_audit"]
    assert au["audited"] == sum(au["by_verdict"].values()) and au["not_expert_review"] is True
    mt = d["method_transfer_confirmations"]
    assert mt["checked"] == sum(mt["by_verdict"].values())
    assert d["benchmark"]["registration_commit"] == "726ed9938c6fe113519230a0073e192bf2840d7a"
    assert d["benchmark"]["status"].endswith("not yet run")
    assert all(m["source"] and m["measured_on"] for m in d["measurements"])
    assert any("benchmark" in x for x in d["not_yet_measured"])


def test_brief_costs_come_from_the_ledger_entries_tagged_brief(tmp_path, monkeypatch):
    led = {"entries": [
        {"ts": 1796800000.0, "cost_inr": 1.5, "category": "brief", "brief_id": "b1", "batch": True},
        {"ts": 1796800001.0, "cost_inr": 2.5, "category": "brief", "brief_id": "b1", "batch": True},
        {"ts": 1796800002.0, "cost_inr": 9.0, "stage": "grow_extract_x"},                 # growth: not a brief
        {"ts": 1796800003.0, "cost_inr": 3.0, "category": "brief", "brief_id": "b2", "batch": True}]}
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "spend_ledger.json").write_text(json.dumps(led))
    (tmp_path / "data" / "spend_projections.jsonl").write_text(
        json.dumps({"stage": "brief_extract_b1", "projected_inr": 5.0, "padded_inr": 7.5}) + "\n")
    monkeypatch.setattr(A, "REPO_ROOT", tmp_path)
    got = A.brief_costs()
    assert [b["brief"] for b in got] == ["b1", "b2"]
    assert got[0]["papers_read"] == 2 and got[0]["actual_inr"] == 4.0 and got[0]["per_paper_inr"] == 2.0
    assert got[0]["projected_inr"] == 5.0 and got[1]["projected_inr"] is None and got[0]["mode"] == "batch"


def test_the_library_sizes_in_the_limitations_come_from_the_data():
    """The page once said "tens to about a hundred papers each" long after the libraries had grown past 500."""
    sizes = [r["papers"] for r in A.coverage()["libraries"]]
    first = A.build()["known_limitations"][0]
    assert f"({min(sizes)} to {max(sizes)} papers each)" in first
    assert not any("tens to about" in x for x in A.build()["known_limitations"])
