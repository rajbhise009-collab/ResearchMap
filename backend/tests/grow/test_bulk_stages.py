"""bulk_pairs (paid disagreement check stage) and bulk_publish (one combined PR), fully mocked."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[3]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / "grow" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = _load("bulk_pairs")
PUB = _load("bulk_publish")
PAIRS = [{"from": "a:c1", "to": "b:c1", "a_paper_id": "a", "a_text": "Sugar raised mortality",
          "b_paper_id": "b", "b_text": "Sugar did not change mortality", "shared_terms": 2},
         {"from": "a:c2", "to": "b:c2", "a_paper_id": "a", "a_text": "x", "b_paper_id": "b", "b_text": "y"}]


@pytest.fixture
def lib(monkeypatch, tmp_path):
    from backend.app.corpus import multi_domain_reason as R
    from backend.app.grow import core
    monkeypatch.setattr(core, "grow_dir", lambda slug: tmp_path / slug)
    (tmp_path / "diet-and-mortality").mkdir()
    (tmp_path / "diet-and-mortality" / "bulk_pairs_pending.json").write_text(json.dumps({"pairs": PAIRS}))
    log = []
    monkeypatch.setattr(R, "load_classified_keys", lambda slug: {R._pair_key("a:c2", "b:c2")})
    monkeypatch.setattr(R, "_append_verdict", lambda slug, rec: log.append(rec))
    monkeypatch.setattr(R, "materialize_verdicts", lambda slug: {})
    return log


def test_dry_run_skips_already_checked_pairs_and_costs_both_providers(lib, tmp_path):
    out = tmp_path / "d.md"
    assert P.main(["--libraries", "diet-and-mortality", "--dry-run", "--out", str(out)]) == 0
    t = out.read_text()
    assert "| diet-and-mortality | 1 |" in t and "Haiku $" in t and "Gemini $" in t


def test_pay_refuses_over_its_own_cap(lib, monkeypatch):
    monkeypatch.setattr(P, "run_gemini", lambda *a: (_ for _ in ()).throw(AssertionError("submitted")))
    with pytest.raises(SystemExit, match="stage cap"):
        P.main(["--libraries", "diet-and-mortality", "--provider", "gemini", "--cap", "0", "--pay"])


def test_haiku_stage_submits_once_bills_once_and_appends_verdicts(lib, monkeypatch, tmp_path):
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    calls = {"submit": 0, "record": 0, "done": False}

    class BC:
        def submit(self, prompts, display_name=""):
            calls["submit"] += 1
            return "b1"

        def poll(self, bid):
            return SimpleNamespace(done=calls["done"])

        def results_with_usage(self, job, key_of):
            return {key_of(A._custom_id("a:c1||b:c1")): (json.dumps({"relationship": "contradicts", "explanation": "e"}), {})}
    monkeypatch.setattr(A, "AnthropicBatchClient", BC)
    monkeypatch.setattr(M, "record_batch", lambda *a, **k: calls.__setitem__("record", calls["record"] + 1) or 0.01)
    prompts, base = P.prompts_for("diet-and-mortality", P.todo("diet-and-mortality", P.pending("diet-and-mortality")))
    st = tmp_path / "s.json"
    assert P.run_haiku("diet-and-mortality", prompts, base, st)["status"].startswith("batch running")
    calls["done"] = True
    r = P.run_haiku("diet-and-mortality", prompts, base, st)
    assert r["status"] == "collected" and calls == {"submit": 1, "record": 1, "done": True}
    assert lib[0]["relationship"] == "contradicts" and lib[0]["source"] == "bulk_grow"


class FakeW:
    PY = "python"

    def __init__(self, branch="main", dirty=" M data/domains/x/prelabelled.json\n", gate_ok=True, e2e=0):
        self.branch, self.dirty, self.gate_ok, self.e2e, self.log = branch, dirty, gate_ok, e2e, []

    def git(self, *a, check=True):
        self.log.append(("git",) + a)
        return {"rev-parse": self.branch, "status": self.dirty}.get(a[0], "")

    def sh(self, cmd, **k):
        self.log.append(("sh", cmd[1] if len(cmd) > 1 else cmd[0]))
        return SimpleNamespace(returncode=self.e2e if "e2e_mock" in " ".join(cmd) else 0, stdout="", stderr="")

    def regenerate(self):
        self.log.append(("regenerate",))

    def gates(self):
        self.log.append(("gates",))
        return [{"gate": "build", "ok": self.gate_ok}]

    def _serve(self, fn):
        return fn("http://x")

    def _gate_result(self, name, r):
        return {"gate": name, "ok": r.returncode == 0}


def _pushed(w):
    return any(e[:2] == ("git", "push") for e in w.log)


def test_publish_one_pr_after_all_gates_and_one_e2e():
    w = FakeW()
    assert PUB.publish("r1", w)["ok"]
    names = [e[0] if e[0] != "git" else e[1] for e in w.log]
    assert names.index("regenerate") < names.index("gates") < names.index("commit") < names.index("push")
    assert sum(1 for e in w.log if e[0] == "sh" and "e2e_mock" in e[1]) == 1
    assert sum(1 for e in w.log if e[0] == "sh" and e[1] == "pr") == 1


@pytest.mark.parametrize("w,why", [(FakeW(branch="haiku-ab"), "from main"), (FakeW(dirty=""), "nothing"),
                                   (FakeW(dirty=" M tools/x.py\n"), "non-data"), (FakeW(gate_ok=False), "gates failed"),
                                   (FakeW(e2e=1), "e2e failed")])
def test_publish_refuses_and_never_pushes(w, why):
    r = PUB.publish("r1", w)
    assert not r["ok"] and why in r["why"] and not _pushed(w)
