"""tools/grow/bulk_grow.py, fully mocked: no network, no LLM, no ledger writes."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("bulk_grow", REPO / "tools" / "grow" / "bulk_grow.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


def test_allocate_reaches_target_and_favours_priority():
    sizes = {"llm-calibration": 100, "diet-and-mortality": 100, "ml-fairness": 100, "ego-depletion": 100}
    a = B.allocate(["diet-and-mortality", "ml-fairness", "ego-depletion"], sizes, 1000)
    assert sum(a.values()) == 600
    assert a["diet-and-mortality"] > a["ml-fairness"] and a["ego-depletion"] > a["ml-fairness"]
    assert B.allocate(["ml-fairness"], sizes, 300) == {"ml-fairness": 0}


def test_pair_candidates_new_vs_existing_blocked_by_topic():
    old = [{"id": "o1", "paper_id": "p1", "text": "Sugar intake raised mortality in older adults"},
           {"id": "o2", "paper_id": "p2", "text": "Screen time predicted depressive symptoms"}]
    new = [{"id": "n1", "paper_id": "p3", "text": "Sugar intake did not change mortality in adults"},
           {"id": "n2", "paper_id": "p3", "text": "Sugar intake lowered mortality overall"}]
    pairs = B.pair_candidates(new, old)
    ids = {(p["from"], p["to"]) for p in pairs}
    assert ("n1", "o1") in ids and ("n2", "o1") in ids
    assert not any("o2" in k for k in ids)                       # different topic: blocked
    assert not any(set(k) == {"n1", "n2"} for k in ids)          # same paper: never paired
    assert not any(set(k) == {"o1", "o2"} for k in ids)          # existing pairs were already considered
    assert all(p["status"] == "awaiting paid check" for p in pairs)


def test_caching_openalex_resumes_for_free(tmp_path):
    class OA:
        n = 0

        def get(self, path, params):
            OA.n += 1
            return {"path": path, "n": OA.n}
    c = B.CachingOA(OA(), tmp_path)
    assert c.get("works", {"filter": "x", "api_key": "k"}) == c.get("works", {"filter": "x", "api_key": "other"})
    assert OA.n == 1 and c.hits == 1
    assert B.CachingOA(OA(), tmp_path).get("works", {"filter": "x"})["n"] == 1     # new process, still cached


def test_batches_respect_limits(monkeypatch):
    monkeypatch.setattr(B, "HAIKU_MAX_PER_BATCH", 2)
    reqs = [{"key": f"k{i}", "prompt": "p"} for i in range(5)]
    assert [len(b) for b in B.batches(reqs, "haiku")] == [2, 2, 1]
    assert sum(len(b) for b in B.batches(reqs, "gemini")) == 5


def test_requests_for_chunks_long_full_text(monkeypatch):
    monkeypatch.setattr(B, "CHUNK_LIMIT", 2000)
    import backend.app.corpus.multi_domain_extract as MDE
    full = ("Paragraph text. " * 120 + "\n\n") * 6
    monkeypatch.setattr(MDE, "load_cached_fulltext", lambda pid: full)
    entry = {"wid": "W9", "title": "T", "abstract": "A", "year": 2020, "input_source": "fulltext"}
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    from backend.app.corpus.run_batch_corpus import _make_renderer
    prompt = _make_renderer("fulltext")._render(_paper_from_entry(entry))
    rs = B.requests_for({"entry": entry, "prompt": prompt, "src": "fulltext"}, "haiku")
    assert len(rs) > 1 and all(r["tokens"] <= 2000 for r in rs) and rs[0]["key"] == "openalex:W9#0"
    assert all(r["paper_id"] == "openalex:W9" for r in rs)


class FakeBatch:
    def __init__(self):
        self.submitted, self.done = [], False

    def submit(self, prompts, display_name=""):
        self.submitted.append(sorted(prompts))
        return f"batches/b{len(self.submitted)}"

    def poll(self, bid):
        return type("J", (), {"done": self.done, "succeeded": True, "state": "x"})()

    def results_with_usage(self, job, key_of=None):
        keys = [k for grp in self.submitted for k in grp]
        return {(key_of(k) if key_of else k): ("{}", {}) for k in keys}


def _setup(monkeypatch, tmp_path, n=3):
    from backend.app.grow import core
    monkeypatch.setattr(B, "REPO", tmp_path)
    items = [{"entry": {"wid": f"W{i}", "title": "t"}, "record": {}, "prompt": "short prompt", "src": "abstract", "inr": 0.1}
             for i in range(n)]
    calls = {"prepare": 0, "record": 0, "pairs": 0}

    def prepare(slug, cl, **k):
        calls["prepare"] += 1
        return {"items": items, "funnel": {}}
    monkeypatch.setattr(core, "prepare", prepare)
    monkeypatch.setattr(core, "grow_dir", lambda slug: tmp_path / "grow" / slug)
    monkeypatch.setattr(B, "record", lambda res, slug, provider: calls.__setitem__("record", calls["record"] + 1) or 0.05)
    monkeypatch.setattr(B, "validate_and_add", lambda slug, data, raw, provider, ref: ([f"openalex:W{i}" for i in range(n)], []))
    monkeypatch.setattr(B, "incremental_pairs", lambda slug, added: [{"from": "a", "to": "b"}])
    from backend.app.extraction import spend_gate
    monkeypatch.setattr(spend_gate, "preflight", lambda **k: {})
    return calls


def test_run_library_resumes_and_never_pays_twice(monkeypatch, tmp_path):
    calls = _setup(monkeypatch, tmp_path)
    cl = type("C", (), {"openalex": object(), "batch": FakeBatch()})()
    report = {"libraries": {}, "spent_usd": 0.0}
    kw = dict(provider="gemini", cap_inr=500, run="r1", cl=cl, ref=dt.date(2026, 12, 21), report=report)
    B.run_library("ego-depletion", 3, **kw)
    assert report["libraries"]["ego-depletion"]["status"].startswith("batches running")
    B.run_library("ego-depletion", 3, **kw)                       # still running: no resubmit, no bill
    assert len(cl.batch.submitted) == 1 and calls["record"] == 0 and calls["prepare"] == 1
    cl.batch.done = True
    B.run_library("ego-depletion", 3, **kw)
    B.run_library("ego-depletion", 3, **kw)                       # finished: re-run changes nothing
    lib = report["libraries"]["ego-depletion"]
    assert lib["added"] == 3 and lib["pairs_awaiting_check"] == 1 and lib["status"] == "scored"
    assert len(cl.batch.submitted) == 1 and calls["record"] == 1 and calls["prepare"] == 1
    assert json.loads((tmp_path / "grow" / "ego-depletion" / "bulk_pairs_pending.json").read_text())["run"] == "r1"


def test_run_library_money_rule_blocks_submit(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    cl = type("C", (), {"openalex": object(), "batch": FakeBatch()})()
    report = {"libraries": {}, "spent_usd": 0.0}
    B.run_library("ego-depletion", 3, provider="gemini", cap_inr=0.0001, run="r2", cl=cl, ref=dt.date(2026, 12, 21),
                  report=report)
    assert cl.batch.submitted == [] and "money rule" in report["libraries"]["ego-depletion"]["status"]


def test_retrieval_pause_is_checkpointed(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    from backend.app.grow import core

    def boom(*a, **k):
        raise RuntimeError("429 daily credits used")
    monkeypatch.setattr(core, "prepare", boom)
    report = {"libraries": {}, "spent_usd": 0.0}
    cl = type("C", (), {"openalex": object(), "batch": FakeBatch()})()
    B.run_library("ego-depletion", 3, provider="haiku", cap_inr=100, run="r3", cl=cl, ref=dt.date(2026, 12, 21), report=report)
    assert "paused" in report["libraries"]["ego-depletion"]["status"]
    st = json.loads((tmp_path / "data" / "bulk" / "r3" / "ego-depletion.json").read_text())
    assert st["stage"] == "planned" and "429" in st["errors"][0]


def test_dry_run_writes_report_for_both_providers(monkeypatch, tmp_path):
    monkeypatch.setattr(B, "openalex_counts", lambda props: [{**p, "count": 123} for p in props])
    out = REPO / "docs" / "runs" / "bulk-777-dryrun.md"
    try:
        assert B.main(["--libraries", "all", "--target", "777", "--provider", "gemini", "--cap", "1", "--dry-run",
                       "--build-seconds", "16"]) == 0
        t = out.read_text()
        assert "Haiku $ (padded)" in t and "Gemini $ (padded)" in t and "Stereotype threat" in t and "| 123 |" in t
    finally:
        out.unlink(missing_ok=True)


def test_report_lists_failures_by_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "REPO", tmp_path)
    (tmp_path / "docs" / "runs").mkdir(parents=True)
    p = B.write_report("r9", {"libraries": {"x": {"need": 2, "found": 2, "added": 1, "failed": [["a", "parse-fail"]],
                                                  "billed_usd": 0.5, "status": "scored"}}}, "haiku")
    t = p.read_text()
    assert "parse-fail 1" in t and "₹42.00" in t


def test_committed_spend_counts_before_billing(monkeypatch, tmp_path):
    """Cap fits one library's batch but not two: the second is refused while the first is unbilled."""
    _setup(monkeypatch, tmp_path)
    monkeypatch.setattr(B, "cost_usd", lambda r, provider: 1.0)          # 3 requests -> $3, padded $4.5
    cl = type("C", (), {"openalex": object(), "batch": FakeBatch()})()
    report = {"libraries": {}, "spent_usd": 0.0}
    kw = dict(provider="gemini", cap_inr=4.5 * 84 * 1.5, run="r5", cl=cl, ref=dt.date(2026, 12, 21), report=report)
    B.run_library("ego-depletion", 3, **kw)
    B.run_library("diet-and-mortality", 3, **kw)
    assert len(cl.batch.submitted) == 1 and "money rule" in report["libraries"]["diet-and-mortality"]["status"]


def test_credit_limit_keeps_retrieval_resumable(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    from backend.app.grow import core

    class OA:
        def get(self, path, params):
            raise RuntimeError("HTTP 429 daily credit limit")

    def prepare(slug, cl, oa, **k):
        try:
            oa.get("works", {"filter": "x"})
        except core.CallBudget.Spent:
            pass                                                         # core swallows it and returns what it has
        return {"items": [], "funnel": {}}
    monkeypatch.setattr(core, "prepare", prepare)
    report = {"libraries": {}, "spent_usd": 0.0}
    cl = type("C", (), {"openalex": OA(), "batch": FakeBatch()})()
    B.run_library("ego-depletion", 3, provider="gemini", cap_inr=100, run="r6", cl=cl, ref=dt.date(2026, 12, 21), report=report)
    assert "credit limit" in report["libraries"]["ego-depletion"]["status"]
    assert json.loads((tmp_path / "data" / "bulk" / "r6" / "ego-depletion.json").read_text())["stage"] == "planned"


def test_haiku_preflight_runs_once_and_refusal_stops_submit(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    monkeypatch.setattr(M, "guard", lambda *a, **k: {})
    monkeypatch.setattr(M, "record_batch", lambda *a, **k: 0.0)
    seen = []
    monkeypatch.setattr(A, "preflight_formats", lambda sdk, sch: seen.append(1) or {"extraction": ("grammar too large", None)})
    fb = FakeBatch()
    fb._schema, fb._client = {"type": "object"}, (lambda: None)
    cl = type("C", (), {"openalex": object(), "batch": fb})()
    report = {"libraries": {}, "spent_usd": 0.0}
    with pytest.raises(SystemExit, match="REFUSED"):
        B.run_library("ego-depletion", 3, provider="haiku", cap_inr=100, run="r7", cl=cl, ref=dt.date(2026, 12, 21), report=report)
    assert fb.submitted == [] and seen == [1]


def test_pay_refuses_without_no_publish_before_spending(monkeypatch):
    monkeypatch.setattr(B, "make_clients", lambda p: (_ for _ in ()).throw(AssertionError("clients built")))
    with pytest.raises(SystemExit, match="no-publish"):
        B.main(["--target", "5000", "--provider", "gemini", "--cap", "1", "--pay"])
