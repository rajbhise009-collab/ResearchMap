"""tools/grow/owner_add.py: an owner-approved paper added outside the weekly
run. Dry run by default; --pay needs a hard cap; every step stays inside it."""
from __future__ import annotations

import importlib.util
import os
import sys

import pytest

from backend.app.config import REPO_ROOT


def _tool():
    spec = importlib.util.spec_from_file_location("owner_add", REPO_ROOT / "tools/grow/owner_add.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["owner_add"] = m
    spec.loader.exec_module(m)
    return m


ITEM = {"entry": {"wid": "W1", "title": "t", "year": 2018}, "record": {}, "prompt": "p", "src": "fulltext",
        "inr": 3.0, "inr_sync": 6.0}


def test_pay_needs_a_cap_and_nothing_runs_without_one(monkeypatch):
    t = _tool()
    monkeypatch.setattr("backend.app.grow.clients.make_clients", lambda: pytest.fail("no client without a cap"))
    assert t.main(["--library", "x", "--wid", "W1", "--reason", "r", "--pay"]) == 2
    assert t.main(["--library", "x", "--wid", "W1", "--reason", "r", "--pay", "--cap", "0"]) == 2


def test_projection_pads_like_the_weekly_run():
    p = _tool().projection([ITEM])
    assert p["extraction_batch_padded"] == 4.5 and p["extraction_sync_padded"] == 9.0
    assert p["total_sync_estimate"] == round(9.0 + 4.5 * 0.537, 2)


def _fake(monkeypatch, t, collect_states):
    calls = {"submit": 0, "collect": 0, "followon": 0}
    monkeypatch.setattr(t.core, "submit", lambda *a, **k: calls.__setitem__("submit", calls["submit"] + 1) or {})

    def collect(*a, **k):
        calls["collect"] += 1
        return collect_states.pop(0) if collect_states else {"status": "pending", "added": []}
    monkeypatch.setattr(t.core, "collect", collect)
    monkeypatch.setattr(t.core, "followon", lambda *a, **k: calls.__setitem__("followon", 1) or {"ok": 1})

    class L:
        @staticmethod
        def load():
            class S:
                @staticmethod
                def snapshot():
                    return {"cumulative_inr": 100.0}
            return S
    monkeypatch.setattr("backend.app.extraction.spend_ledger.SpendLedger", L)
    monkeypatch.delenv("RUN_CAP_LEDGER_INR", raising=False)
    return calls


def test_batch_is_collected_in_the_run_then_followon_under_a_hard_ledger_cap(monkeypatch):
    t = _tool()
    calls = _fake(monkeypatch, t, [{"status": "pending", "added": []},
                                   {"status": "collected", "added": ["openalex:W1"]}])
    out = t.pay("lib", [ITEM], object(), cap=10.0, ref=None, poll_s=0)
    assert os.environ["RUN_CAP_LEDGER_INR"] == "110.0"          # ledger now + cap, refused past it
    assert calls == {"submit": 1, "collect": 2, "followon": 1}
    assert out["extraction"]["added"] == ["openalex:W1"] and out["mode"] == "batch"


def test_a_batch_not_done_in_time_stays_pending_and_nothing_else_runs(monkeypatch):
    t = _tool()
    calls = _fake(monkeypatch, t, [])
    out = t.pay("lib", [ITEM], object(), cap=10.0, ref=None, wait_s=0, poll_s=0)
    assert out["extraction"]["status"] == "pending" and calls["followon"] == 0


def test_main_refuses_when_extraction_alone_exceeds_the_cap_or_a_batch_is_pending(monkeypatch, tmp_path):
    t = _tool()
    monkeypatch.setattr("backend.app.grow.clients.make_clients", lambda: object())
    monkeypatch.setattr(t, "check", lambda *a, **k: {"items": [ITEM], "dropped": {}, "missing": []})
    monkeypatch.setattr(t, "pay", lambda *a, **k: pytest.fail("must not pay"))
    args = ["--library", "lib", "--wid", "W1", "--reason", "r", "--pay"]
    assert t.main(args + ["--cap", "4"]) == 2                    # batch padded 4.5 > 4
    assert t.main(args + ["--cap", "8", "--mode", "sync"]) == 2  # sync padded 9.0 > 8
    pend = tmp_path / "pending.json"
    pend.write_text("{}")
    monkeypatch.setattr(t.core, "pending_path", lambda slug: pend)
    assert t.main(args + ["--cap", "10"]) == 2
    assert t.main(["--library", "lib", "--wid", "W1", "--reason", "r"]) == 0     # dry run: fine
