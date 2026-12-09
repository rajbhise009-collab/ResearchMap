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
