"""Study-design batch runner: dry run is free; --pay needs a cap that covers
the padded projection; one batch, billed once; results validated by code."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from backend.app.studydesign import extract as SD
from backend.app.studydesign import run as R
from backend.tests.studydesign.test_extract import TEXT, _ans


class FakeBatch:
    def __init__(self):
        self.submitted = []

    def submit(self, prompts, display_name):
        self.submitted.append(dict(prompts))
        return "batches/1"

    def wait(self, bid, poll_interval_s, timeout_s):
        return SimpleNamespace(done=True, succeeded=True, state="SUCCEEDED")

    def results_with_usage(self, job):
        return {pid: (_ans(), {}) for pid in self.submitted[-1]}


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "OUT", tmp_path / "sd")
    entries = [{"wid": "W1", "title": "t1"}, {"wid": "W2", "title": "t2"}]
    monkeypatch.setattr(R, "papers_for", lambda step: ("lib", entries))
    monkeypatch.setattr(SD, "_paper_text", lambda e: (TEXT, "fulltext"))
    billed = []
    monkeypatch.setattr("backend.app.extraction.batch_client.record_batch_usage",
                        lambda wu, stage, model: billed.append(stage) or 1.23)
    monkeypatch.setattr("backend.app.extraction.spend_gate.preflight", lambda **kw: {"allowed": True})

    class L:
        @staticmethod
        def load():
            return SimpleNamespace(snapshot=lambda: {"cumulative_inr": 100.0})
    monkeypatch.setattr("backend.app.extraction.spend_ledger.SpendLedger", L)
    monkeypatch.delenv("RUN_CAP_LEDGER_INR", raising=False)
    return tmp_path, billed


def test_dry_run_spends_nothing(world):
    fb = FakeBatch()
    r = R.run("x", cap=100, pay=False, client=fb)
    assert r["status"].startswith("dry run") and r["to_extract"] == 2 and not fb.submitted


def test_pay_is_refused_when_the_padded_projection_exceeds_the_cap(world):
    fb = FakeBatch()
    r = R.run("x", cap=0.000001, pay=True, client=fb)
    assert r["status"].startswith("refused") and not fb.submitted


def test_one_batch_billed_once_and_validated_then_skipped_next_time(world, monkeypatch):
    import os
    tmp, billed = world
    fb = FakeBatch()
    r = R.run("x", cap=100, pay=True, client=fb)
    assert r["status"] == "collected" and r["extracted"] == 2 and billed == ["studydesign_lib"]
    assert os.environ["RUN_CAP_LEDGER_INR"] == "200.0"
    d = json.loads((tmp / "sd" / "lib" / "W1.json").read_text())
    assert d["schema_version"] == "study-design-v1" and d["fields"]["design"]["value"] == "randomized controlled trial"
    assert not (tmp / "sd" / "lib" / "_batch_state.json").exists()
    r2 = R.run("x", cap=100, pay=True, client=fb)
    assert r2["to_extract"] == 0 and len(fb.submitted) == 1 and billed == ["studydesign_lib"]
