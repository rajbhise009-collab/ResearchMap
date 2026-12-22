"""Weekly growth on Haiku: submitted under the Anthropic rule, billed once to its ledger, gated, never on the Gemini
ledger; a batch is collected by the provider that holds it. Offline."""
import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from backend.app.extraction import anthropic_client as A
from backend.app.extraction import anthropic_money as M
from backend.app.extraction import money
from backend.app.grow import core, haiku

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "grow"))
REF = dt.date(2026, 12, 28)
SLUG = "ml-fairness"
E = {"wid": "W999000111", "openalex_id": "https://openalex.org/W999000111", "title": "Fair classifiers compared",
     "abstract": "We compared 12 fair classifiers.", "year": 2026, "doi": None, "authors": [], "venue": None}


class Batch:
    def __init__(self, text=""):
        self.text, self.sent, self.reads = text, [], 0

    def submit(self, prompts, display_name=""):
        self.sent.append(prompts)
        return "msgbatch_1"

    def poll(self, bid):
        return NS(done=True, succeeded=True, state="ended", batch_id=bid)

    def results_with_usage(self, job, key_of):
        self.reads += 1
        cid = A._custom_id(f"openalex:{E['wid']}")
        return {key_of(cid): (self.text, {"input_tokens": 4000, "output_tokens": 2000})}


class NoGemini:
    def __getattr__(self, name):
        raise AssertionError(f"Gemini batch client used: {name}")


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setenv("RM_ANTHROPIC_LEDGER_PATH", str(tmp_path / "anthropic.json"))
    monkeypatch.setattr(core, "grow_dir", lambda slug: tmp_path / slug / "grow")
    monkeypatch.setattr(haiku, "pending_inr", lambda: 0.0)
    return tmp_path


def _submit(batch, budget=25.0):
    cl = core.Clients(openalex=None, batch=NoGemini(), embed=None, llm=None, fulltext=None, haiku=batch)
    item = {"entry": E, "record": {"id": E["openalex_id"]}, "prompt": "p", "src": "abstract", "inr": 0.06}
    return cl, core.submit(SLUG, cl, core.Budget(budget), [item], ref=REF)


def test_round_trip_bills_the_anthropic_ledger_once_and_gates(world, monkeypatch):
    b = Batch('{"claims": []}')
    cl, r = _submit(b)
    assert r["submitted"] == 1 and len(b.sent) == 1
    st = json.loads(core.pending_path(SLUG).read_text())
    assert st["provider"] == "anthropic"
    seen = {}
    monkeypatch.setattr(haiku, "gate_text", lambda slug, text, paper, src: seen.setdefault("gated", text))
    from backend.app.corpus import run_batch_corpus as RB
    monkeypatch.setattr(RB, "_validate_and_cache",
                        lambda paper, text, *, src, model, cache: seen.update(model=model, src=src) or "ok")
    monkeypatch.setattr(core, "add_to_library", lambda slug, pairs, **k: [e["wid"] for e, _ in pairs])
    out = core.collect(SLUG, cl, ref=REF)
    assert out["added"] == [f"openalex:{E['wid']}"] and b.reads == 1
    assert seen == {"gated": '{"claims": []}', "model": A.cache_model_id(), "src": "abstract"}
    assert len(json.loads(M.ledger_path().read_text())["entries"]) == 1
    assert core.collect(SLUG, cl, ref=REF)["status"] == "nothing pending"      # never collected or billed twice


def test_refused_over_the_run_budget_before_any_call(world):
    from backend.app.extraction.spend_gate import SpendGateRefused
    b = Batch()
    with pytest.raises(SpendGateRefused):
        _submit(b, budget=0.01)
    assert not b.sent and not core.pending_path(SLUG).exists()


def test_haiku_batches_are_not_gemini_commitments(monkeypatch, tmp_path):
    p = tmp_path / "data" / "domains" / SLUG / "grow" / "pending.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"provider": "anthropic", "projected_inr": 3.0, "batch_id": "b"}))
    monkeypatch.setattr(money, "_REPO_ROOT", tmp_path)
    monkeypatch.setattr(haiku, "REPO_ROOT", tmp_path)
    assert money.pending_inr() == 0 and haiku.pending_inr() == 3.0


def test_settings_match_the_locked_bulk_config():
    import bulk_grow as B
    assert (haiku.EFFORT, haiku.OUT_TOKENS) == (B.CFG["effort"], B.HAIKU_OUT_PER_REQ)


def test_bulk_backlog_is_left_unchecked_but_new_pairs_are_not(monkeypatch, tmp_path):
    """Pairs among the bulk run's own papers never use a weekly run's budget; a pair with a new paper does."""
    from backend.app.corpus import multi_domain_reason as R
    from backend.app.corpus import multi_domain_reason_incremental as I
    from backend.app.reasoning import library_corpus as L
    from backend.app.reasoning import run_library_scorers as S
    monkeypatch.setattr(core, "grow_dir", lambda slug: tmp_path / slug / "grow")
    ext = lambda p: NS(paper_id=p, claims=[NS(id=f"{p}:c1", text=p)])  # noqa: E731
    exts = [ext("a"), ext("b"), ext("new")]
    monkeypatch.setattr(R, "load_extractions", lambda s: exts[:2])
    assert core.write_backlog(SLUG, ref=REF, published_ids={"openalex:a", "a"}) == 2
    assert json.loads(core.backlog_path(SLUG).read_text())["not_compared_ids"] == ["b"]
    monkeypatch.setattr(R, "load_extractions", lambda s: exts)
    pair = lambda x, y: NS(from_claim_id=f"{x}:c1", to_claim_id=f"{y}:c1")  # noqa: E731
    monkeypatch.setattr(R, "compute_shortlist", lambda *a, **k: [pair("a", "b"), pair("a", "new")])
    monkeypatch.setattr(R, "load_classified_keys", lambda s: set())
    sent = []
    monkeypatch.setattr(R, "classify_pairs", lambda slug, e, todo, llm: sent.extend(todo) or {"stats": {}, "halted": None})
    monkeypatch.setattr(I, "write_coverage", lambda slug, e, pairs, **k: sent.append(len(pairs)))
    monkeypatch.setattr(L, "embed_future_work", lambda s, **k: {"to_embed": 0})
    monkeypatch.setattr(S, "fwmatch", lambda s, **k: {"to_classify": 0, "left_unchecked": 1, "skip": k["skip_among"]})
    monkeypatch.setattr(L, "mark_fw_checked", lambda *a: pytest.fail("an unchecked item was marked checked"))
    monkeypatch.setattr(S, "confirm", lambda s, **k: {"to_confirm": 0})
    out = core.followon(SLUG, NS(embed=None, llm=object(), batch=None), core.Budget(25.0))
    assert [p.to_claim_id for p in sent[:-1]] == ["new:c1"] and sent[-1] == 2      # coverage still counts both
    assert out["backlog_pairs_left_unchecked"] == 1 and out["disagreement_unchecked_pairs"] == 0


def test_money_for_new_papers_is_held_back_from_the_follow_on_checks():
    b = core.Budget(25.0)
    b.held = haiku.reserve_inr(55)
    assert 3 < b.held < 10 and not b.fits(25.0) and b.fits(15.0)
    b.held = 0.0
    assert b.fits(25.0)
