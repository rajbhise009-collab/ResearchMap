"""Phase-4 scorers on the multi-domain libraries: cards, plan, and the
paid runner's save-as-you-go / no-re-pay behaviour (fake batch client,
temp ledger — no network)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from backend.app.api.contradiction_titles import VERDICT_WORDS
from backend.app.api.library_cards import scorer_cards, scorer_plan
from backend.app.reasoning import library_corpus as LC
from backend.app.reasoning import run_library_scorers as RS

REPO = Path(__file__).resolve().parents[3]
LIBS = ("diet-and-mortality", "ml-fairness")


@pytest.mark.parametrize("slug", LIBS)
def test_cards_unique_topic_titles_no_verdict_words(slug):
    cards, yields, skipped = scorer_cards(slug)
    heads = [c["consumer"]["headline"] for c in cards]
    assert len(heads) == len(set(heads))
    for h in heads:
        assert len(h) > 20 and "another line of work" not in h
        assert not any(re.search(rf"\b{w}\b", h.lower()) for w in VERDICT_WORDS), h
    for c in cards:
        assert c["slug"].startswith(f"opp-{slug}-")
        assert c["consumer"]["strength"] in ("Strong", "Worth a look", "Unverified lead")
    assert sum(v for k, v in yields.items() if k != "structural_holes_substantive") == len(cards)
    for reason in skipped.values():
        assert reason and reason[0].islower()


def test_orphaned_future_work_runs_only_with_matcher_output(tmp_path, monkeypatch):
    from backend.app.api import library_cards
    monkeypatch.setattr(library_cards, "DOMAINS", tmp_path)
    (tmp_path / "x" / "reasoning").mkdir(parents=True)
    run, skipped = scorer_plan("x")
    assert "orphaned_future_work" not in run and "orphaned_future_work" in skipped
    (tmp_path / "x" / "reasoning" / "fw_addressals.jsonl").write_text('{"id": "fwa:1"}\n')
    run, skipped = scorer_plan("x")
    assert "orphaned_future_work" in run and not skipped


def test_rejected_method_leads_are_set_aside_not_results():
    from backend.app.api.language import consumer_card, is_visible
    for status, visible in [("substantive", True), (None, True),
                            ("not_addressing", False), ("trivial", False)]:
        card = {"scorer": "structural_holes", "confirm_status": status, "title": "t",
                "component_scores": {}, "evidence_trail": [], "supporting_papers": []}
        c = consumer_card(card)
        assert is_visible({"consumer": c}) is visible, status
        if not visible:
            assert c["verdict_label"] == "Set aside after checking" and c["verdict_reason"]


def test_diet_disagreement_cards_unchanged_by_new_scorers():
    o = json.loads((REPO / "frontend/public/data/library/diet-and-mortality/opportunities.json").read_text())
    contra = [i for i in o["items"] if i["slug"].startswith("opp-contra-")]
    raw = json.loads((REPO / "data/domains/diet-and-mortality/reasoning/contradictions.json").read_text())["items"]
    assert len(contra) == len(raw) >= 10
    assert all(i.get("verdict") for i in contra)
    assert o["audit"]["confirmed"] == sum(i["verdict"] == "genuine" for i in contra) >= 5


def test_hole_confirm_k_scales_with_n():
    assert RS.n_clusters_for(100) == 10 and RS.n_clusters_for(9) == 3


class _FakeBatch:
    def __init__(self):
        self.submits = 0

    def submit(self, prompts, display_name):
        self.submits += 1
        self.keys = list(prompts)
        return "batches/fake"

    def wait(self, bid, poll_interval_s=0, timeout_s=0):
        class J:
            done = True
            succeeded = True
        return J()

    def results_with_usage(self, job):
        usage = {"promptTokenCount": 300, "candidatesTokenCount": 50, "thoughtsTokenCount": 200}
        return {k: (json.dumps({"verdict": "trivial", "reason": "x"}), usage) for k in self.keys}


def test_batch_driver_saves_state_and_never_repays(tmp_path, monkeypatch):
    from backend.app.extraction.spend_ledger import SpendLedger
    monkeypatch.setattr(RS, "_state", lambda slug, stage: tmp_path / f"{stage}.json")
    fake = _FakeBatch()
    prompts = {"a": "prompt one", "b": "prompt two"}
    raw, money = RS._run_batch("x", "hole_confirm", prompts, client=fake)
    assert fake.submits == 1 and set(raw) == {"a", "b"}
    n_entries = len(SpendLedger.load()._read().entries)
    assert n_entries == 2 and money["calls"] == 2 and not money["overrun"]
    # restart with the saved state: no new submit, no new billing
    raw2, _ = RS._run_batch("x", "hole_confirm", prompts, client=fake)
    assert fake.submits == 1 and len(SpendLedger.load()._read().entries) == n_entries


# ---- limits named in several ways, and the two uncounted lists ----------------

def _synonyms():
    return json.loads((REPO / "config" / "limitation-synonyms.json").read_text())


def test_a_name_belongs_to_one_group_and_published_names_are_never_merged_away():
    d = _synonyms()
    names = [n for g, others in d["groups"].items() for n in (g, *others)]
    assert len(names) == len(set(names))
    for slug, live in d["published_names"].items():
        m = LC.limitation_names(slug)
        assert live and not set(live) & set(m), slug          # its page keeps its own papers
        assert not set(m.values()) & set(m), slug             # one step: no chains
    assert LC.limitation_names("llm-calibration") == {}
    m = LC.limitation_names("ultra-processed-foods-health")   # the published name stands for the group
    assert m["sample-representativeness"] == "sampling-representativeness"
    assert LC.limitation_names("a-new-library")["sampling-representativeness"] == "sample-representativeness"


def test_merging_names_changes_no_stored_extraction_and_keeps_every_published_limit():
    from backend.app.reasoning.scorers import score_persistent_limitations
    slug = "stereotype-threat"
    rc = LC.load_library_corpus(slug)
    raw = {l.id: l.normalized_category for e in rc._loaded.extractions.values() for l in e.limitations}
    m = LC.limitation_names(slug)
    assert all(l.normalized_category == m.get(raw[l.id], raw[l.id]) for l, _p in rc.own_limitations)
    assert any(l.normalized_category != raw[l.id] for l, _p in rc.own_limitations)
    for o in score_persistent_limitations(rc):
        assert len(o.supporting_paper_ids) >= 3               # the three-paper rule is unchanged


def test_uncounted_leads_are_neither_results_nor_called_open():
    from backend.app.api.clues import next_step_clues
    from backend.app.reasoning.scorers import orphan_evaluation
    slug = "stereotype-threat"
    rc = LC.load_library_corpus(slug)
    c, ev = next_step_clues(rc), orphan_evaluation(rc)
    ids = [r["id"] for r in c["partly"] + c["too_few"]]
    assert ids and len(ids) == len(set(ids))
    assert not [i for i in ids if ev[i]["shown"]]             # never also an open question
    assert not set(ids) & LC.fw_unclear(slug)
    assert all(r["near"] < 5 for r in c["too_few"]) and all(b["found"] for r in c["partly"] for b in r["by"])
    pub = REPO / "frontend/public/data/library" / slug
    o = json.loads((pub / "opportunities.json").read_text())
    assert o["total"] == len(o["items"]) and o["clues"] == {k: len(c[k]) for k in ("partly", "too_few")}
