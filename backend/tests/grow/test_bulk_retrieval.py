"""bulk_grow retrieval: empty passes are retried, weekly-grow batches block (never touched), missing key fails loudly."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "grow"))
import bulk_grow as B  # noqa: E402
from backend.app.grow import core  # noqa: E402


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "run_dir", lambda run: tmp_path / run)
    (tmp_path / "r").mkdir()
    monkeypatch.setattr(core, "pending_path", lambda slug: tmp_path / f"{slug}.pending.json")
    calls = []

    def prepare(slug, cl, **k):
        calls.append(slug)
        return {"items": [], "funnel": {"stopped": None, "exhausted": False}}

    monkeypatch.setattr(core, "prepare", prepare)
    cl = type("C", (), {"openalex": None})()
    return {"tmp": tmp_path, "calls": calls, "cl": cl}


def _run(env, slug="lib"):
    rep = {"libraries": {}, "spent_usd": 0.0}
    B.run_library(slug, 10, provider="haiku", cap_inr=600, run="r", cl=env["cl"], ref=dt.date(2026, 12, 21), report=rep)
    return json.loads((env["tmp"] / "r" / f"{slug}.json").read_text()), rep["libraries"][slug]


def test_zero_found_stays_planned_and_scored_empty_is_retried(env):
    st, lib = _run(env)
    assert st["stage"] == "planned" and "found 0" in lib["status"] and env["calls"] == ["lib"]
    (env["tmp"] / "r" / "lib.json").write_text(json.dumps({"slug": "lib", "need": 10, "stage": "scored", "found": 0,
                                                          "batches": [], "errors": []}))
    st, _ = _run(env)
    assert env["calls"] == ["lib", "lib"] and st["stage"] == "planned" and "retry" in st["errors"][0]


def test_uncollected_weekly_batch_blocks_without_searching(env):
    (env["tmp"] / "lib.pending.json").write_text(json.dumps({"submitted_on": "2026-12-14"}))
    st, lib = _run(env)
    assert st["stage"] == "planned" and "2026-12-14" in lib["status"] and env["calls"] == []
    assert (env["tmp"] / "lib.pending.json").exists()


def test_missing_openalex_key_fails_loudly_before_anything(monkeypatch):
    monkeypatch.setattr(B, "openalex_key", lambda: "")
    monkeypatch.setattr(B, "plan_5000", lambda t: (_ for _ in ()).throw(AssertionError("planned without a key")))
    with pytest.raises(SystemExit, match="OPENALEX_API_KEY is missing"):
        B.main(["--pay", "--no-publish"])
    with pytest.raises(SystemExit, match="OPENALEX_API_KEY is missing"):
        B.main(["--dry-run"])
