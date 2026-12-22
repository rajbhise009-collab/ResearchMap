"""tools/grow/bulk_all.py: resume, one cap, gate and reserves, nothing paid twice, the artifact pre-sort. Offline."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location("bulk_all", REPO / "tools" / "grow" / "bulk_all.py")
BA = importlib.util.module_from_spec(_s)
_s.loader.exec_module(BA)

from backend.app.quality import artifact_filter as F  # noqa: E402

NEW = list(BA.CFG["new_libraries"])


class World:
    """A fake OpenAlex/Anthropic behind run_library and the pair batches, with a real ledger file."""

    def __init__(self, monkeypatch, tmp_path, per_paper=0.0001, batch_polls=1):
        from backend.app.api import registry
        from backend.app.extraction import anthropic_client as A
        from backend.app.extraction import anthropic_money as M
        self.tmp, self.papers = tmp_path, {s: {f"{s}-old{i}" for i in range(20)} for s in BA.CFG["deepen"]}
        self.submits, self.built, self.kill = [], [], None
        monkeypatch.setenv("RESEARCHMAP_ANTHROPIC_KEY", "test-only")
        monkeypatch.setenv("RM_ANTHROPIC_LEDGER_PATH", str(tmp_path / "ledger.json"))
        monkeypatch.setattr(BA, "STATE_DIR", tmp_path / "all")
        monkeypatch.setattr(BA, "QUEUE", tmp_path / "queue.json")
        monkeypatch.setattr(BA, "REPORT", tmp_path / "r.md")
        monkeypatch.setattr(BA, "REPO", tmp_path)
        monkeypatch.setattr(BA, "POLL_S", 0)
        monkeypatch.setattr(BA.B, "run_dir", lambda run: tmp_path / run)
        monkeypatch.setattr(BA.B, "make_clients", lambda *a: None)
        monkeypatch.setattr(BA.B, "require_openalex_key", lambda: None)
        monkeypatch.setattr(BA, "supply_for", lambda libs: {s: 5000 for s in libs})
        monkeypatch.setattr(BA, "read_wids", lambda s: set(self.papers.get(s, set())))
        monkeypatch.setattr(BA, "audit_ok", lambda s: s in NEW)
        monkeypatch.setattr(BA, "preflight_format", lambda *a: None)
        monkeypatch.setattr(BA.P, "failed_pairs", lambda s: self.pairs(s, 2) if s == "diet-and-mortality" else [])
        monkeypatch.setattr(BA.P, "todo", lambda s, pairs: pairs)
        monkeypatch.setattr(BA, "ranked_pairs", lambda s: self.pairs(s, 100))
        monkeypatch.setattr(registry, "set_status", lambda s, v: self.built.append((s, v)))
        monkeypatch.setattr(M, "remaining_usd", lambda cfg=None: 5.0)
        monkeypatch.setitem(BA.CFG, "target_total", 1500)
        monkeypatch.setitem(BA.CFG, "new_min_papers", 60)
        w = self

        def run_library(slug, need, *, cap_inr, run, report, **k):
            sp = tmp_path / run / f"{slug}.json"
            st = BA.B._read(sp, {"stage": "planned"})
            lib = report["libraries"].setdefault(slug, {"need": need})
            if st["stage"] == "planned":
                committed = sum(report.get("committed_usd", {}).values())
                if (need * per_paper * BA.B.PAD + committed + report["spent_usd"]) * BA.B.FX > cap_inr:
                    lib["status"] = "money rule: over the cap"
                    return
                w.submits.append((run, slug))
                st = {"stage": "submitted", "polls": 0, "projected_usd": need * per_paper}
            elif st["stage"] == "submitted":
                st["polls"] += 1
                if st["polls"] >= batch_polls:
                    M.record_batch({"x": ("", {"input_tokens": 0, "output_tokens": int(need * per_paper / 0.25e-6)})},
                                   stage=f"extract_{slug}", model="m")
                    w.papers.setdefault(slug, set()).update(f"{slug}-{run}-{i}" for i in range(need))
                    st = {"stage": "scored", "added": need}
            BA.B._write(sp, st)
            lib.update(status="scored" if st["stage"] == "scored" else "batches running (re-run to collect)",
                       added=st.get("added", 0), billed_usd=need * per_paper if st["stage"] == "scored" else 0.0)
            if w.kill == (run, slug, st["stage"]):
                w.kill = None
                raise KeyboardInterrupt
        monkeypatch.setattr(BA.B, "run_library", run_library)

        class Batch:
            def __init__(self, **k):
                pass

            def submit(self, prompts, display_name=""):
                w.submits.append(("pairs", display_name))
                w.sent = dict(prompts)
                return f"b{len(w.submits)}"

            def poll(self, bid):
                return SimpleNamespace(done=True)

            def results_with_usage(self, job, key_of):
                return {k: (json.dumps({"relationship": "none", "explanation": "e"}), {"output_tokens": 100}) for k in w.sent}
        monkeypatch.setattr(A, "AnthropicBatchClient", Batch)
        monkeypatch.setattr(BA.P, "append_results", lambda slug, raw, base: {"stats": {"none": len(raw)}} if set(raw) <= set(base)
                            else pytest.fail("a result without its pair"))
        monkeypatch.setattr(BA, "write_queue", lambda slugs: {s: {"flags": 0, "likely_artifact": 0} for s in slugs})

    @staticmethod
    def pairs(slug, n):
        return [{"from": f"{slug}:a{i}", "to": f"{slug}:b{i}", "a_paper_id": f"a{i}", "a_text": "x", "b_paper_id": f"b{i}",
                 "b_text": "y", "shared_terms": 2} for i in range(n)]


def test_runs_to_the_target_and_a_rerun_pays_nothing(monkeypatch, tmp_path, capsys):
    w = World(monkeypatch, tmp_path)
    assert BA.main(["--pay"]) == 0
    out = capsys.readouterr().out
    assert "DONE: 1,500 papers" in out and [s for s, v in w.built if v == "built"] == NEW
    assert len(w.submits) == len(set(w.submits)) == 1 + 10 + 5                   # one retry batch, 10 libraries, 5 pair batches
    spent = BA.spent_inr(BA.load_state())
    n = len(w.submits)
    assert BA.main(["--pay"]) == 0 and len(w.submits) == n and BA.spent_inr(BA.load_state()) == spent


@pytest.mark.parametrize("stage", ["submitted", "scored"])
def test_killed_and_resumed_submits_each_batch_once(monkeypatch, tmp_path, stage):
    w = World(monkeypatch, tmp_path, batch_polls=2)
    w.kill = ("all-p1", "growth-mindset", stage)
    with pytest.raises(KeyboardInterrupt):
        BA.main(["--pay"])
    assert BA.main(["--pay"]) == 0
    assert len(w.submits) == len(set(w.submits)) == 16


def test_stops_at_the_cap_before_submitting(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, per_paper=0.01)                               # 1,287 papers would cost far over ₹450
    with pytest.raises(SystemExit, match="STOPPED at the cap"):
        BA.main(["--pay"])
    assert BA.spent_inr(BA.load_state()) <= BA.ALL["cap_inr"] and not w.built


def test_pair_checks_stay_inside_the_money_left_and_the_share(monkeypatch, tmp_path):
    World(monkeypatch, tmp_path)
    st = {"done": {}, "passes": {}, "exhausted": []}
    sel = BA.select_pairs(st, NEW)
    assert all(len(x["pairs"]) == 30 for x in sel.values())                        # 30% of 100
    (tmp_path / "all" / "pairs.json").unlink()
    monkeypatch.setattr(BA, "left_inr", lambda st: 5.2)
    few = BA.select_pairs(st, NEW)
    cost = sum(BA.pair_cost_inr(BA.P.prompts_for(s, x["pairs"])[0]) for s, x in few.items())
    assert 0 < sum(len(x["pairs"]) for x in few.values()) < 150 and cost <= 0.2


def test_a_failed_audit_is_skipped_and_a_passing_reserve_takes_its_place(monkeypatch):
    ok = {s: True for s in NEW} | {"stereotype-threat": False, "vitamin-d-supplementation": None, "mindfulness-interventions": True}
    monkeypatch.setattr(BA, "audit_ok", lambda s: ok.get(s))
    keep, skipped = BA.gate_new()
    assert "mindfulness-interventions" in keep and len(keep) == 5
    assert set(skipped) == {"stereotype-threat", "vitamin-d-supplementation"}


def test_every_new_library_has_a_passing_audit_a_scope_and_a_registry_entry():
    from backend.app.api import registry
    from backend.app.grow import scope
    keep, skipped = BA.gate_new()
    assert keep == NEW and not skipped
    for s in NEW:
        assert s in scope.QUEUED_SCOPES and registry.get(s)["name"]
        assert registry.get(s)["health_adjacent"] == BA.CFG["new_libraries"][s]["health"]


def test_retry_answers_replace_the_failure(monkeypatch, tmp_path):
    from backend.app.corpus import multi_domain_reason as R
    monkeypatch.setattr(R, "_reason_dir", lambda slug: tmp_path)
    rec = {"from_claim_id": "a", "to_claim_id": "b", "a_paper_id": "p", "a_text": "x", "b_paper_id": "q", "b_text": "y",
           "source": "bulk_grow", "shared_terms": 2}
    R._append_verdict("s", {**rec, "relationship": "fail"})
    assert R.materialize_verdicts("s")["fail"] == 1 and len(BA.P.failed_pairs("s")) == 1
    R._append_verdict("s", {**rec, "relationship": "contradicts", "explanation": "e"})
    n = R.materialize_verdicts("s")
    assert (n["fail"], n["contradicts"]) == (0, 1) and BA.P.failed_pairs("s") == [] and R.materialize_verdicts("s") == n


def test_scorers_read_haiku_extractions():
    from backend.app.corpus.multi_domain_reason import load_extractions
    exts = load_extractions("diet-and-mortality")
    assert {"anthropic:claude-haiku-5-5", "gemini:gemini-3.6-flash"} <= {e.extractor for e in exts}


def test_artifact_presort_is_a_hint_with_a_reason():
    assert F.reasons("Red meat raises risk.", "Red meat is not associated with risk.") == []
    assert F.reasons("The relationship is J-shaped.", "Risk rises linearly.") == []
    assert F.reasons("Use is linked to anxiety.", "Use is linked to depression.")
    a = {"a_paper_id": "p", "b_paper_id": "q", "a_text": "Sugar raised mortality.", "b_text": "Sugar had no effect."}
    r = F.annotate([a, a])
    assert r[0]["filter"] == [] and "same two papers" in r[1]["filter"][0] and "verdict" not in r[1]


def test_new_library_titles_must_be_about_the_subject():
    from backend.app.grow.scope import core_scope
    ab = "Remote work raised productivity. Moderate alcohol consumption lowered mortality."
    assert not core_scope("remote-work-productivity", "Family-friendly benefits and performance", ab)[0]
    assert core_scope("remote-work-productivity", "Does working from home work?", ab)[0]
    assert not core_scope("moderate-drinking-health", "Alcoholism and methadone treatment", ab)[0]
    assert core_scope("moderate-drinking-health", "Alcohol and mortality", ab)[0]


def test_pairs_that_no_longer_fit_are_left_unchecked(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path)
    st = {"done": {}, "passes": {}, "exhausted": [], "started_ts": 1}
    BA.select_pairs(st, NEW)
    monkeypatch.setattr(BA, "left_inr", lambda st: 0.0)
    BA.check_pairs(st, f"pairs-{NEW[0]}", NEW[0], w.pairs(NEW[0], 30))
    assert not w.submits and st["done"][f"pairs-{NEW[0]}"] == {"pairs": 0}


def test_missing_key_stops_with_a_plain_message(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path)
    monkeypatch.delenv("RESEARCHMAP_ANTHROPIC_KEY")
    with pytest.raises(SystemExit, match="is not set in this terminal"):
        BA.main(["--pay"])
    assert not w.submits
