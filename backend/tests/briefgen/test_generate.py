"""Brief generator: scope, extraction behind LLMClient (mocks only),
deterministic assembly, three outputs, dry run with a spend cap."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from backend.app.briefgen import generate as bg
from backend.app.extraction.llm_client import LLMClient

REPO = Path(__file__).resolve().parents[3]


def _rec(w, title, abstract, year=2022, cites=10):
    return {"id": f"https://openalex.org/{w}", "display_name": title, "title": title, "publication_year": year,
            "cited_by_count": cites, "doi": f"https://doi.org/10.1/{w}", "type": "article",
            "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
            "primary_location": {"source": {"display_name": "J. Tests"}},
            "abstract_inverted_index": {w_: [i] for i, w_ in enumerate(abstract.split())}}


class FakeOA:
    def __init__(self, recs):
        self.recs, self.calls = recs, []

    def raw_works(self, *, filter, sort, limit, per_page):
        self.calls.append((filter, sort))
        return iter(self.recs[:limit])

    def _request(self, *, path, params, endpoint_label):
        self.calls.append((params["filter"], None))
        return {"body": {"meta": {"count": len(self.recs) * 3}}}


class CannedLLM(LLMClient):
    """Builds a valid extraction for whichever paper the prompt names: a
    TEST FIXTURE, never published."""
    name = "programmable-mock"

    def generate(self, prompt, *, validate=None):
        pid = re.search(r"Paper ID:\s*`([^`]+)`", prompt).group(1)
        out = json.dumps({
            "paper_id": pid,
            "claims": [{"id": f"{pid}:c1", "paper_id": pid, "text": f"Finding of {pid}.", "type": "finding",
                        "confidence": 0.5}],
            "evidence": [], "methodologies": [],
            "limitations": [{"id": f"{pid}:l1", "paper_id": pid, "text": "Small sample.",
                             "normalized_category": "small-sample-size", "source_scope": "this_work"}],
            "future_work": [{"id": f"{pid}:f1", "paper_id": pid, "text": f"Next step from {pid}.", "addressed_by": None}],
            "extracted_at": "2026-12-08T00:00:00Z", "extractor": "programmable-mock"})
        if validate:
            validate(out)
        return out


def test_key_terms_and_scope_rule():
    assert bg.key_terms("Does intermittent fasting reduce mortality in adults?") == \
        ["intermittent", "fasting", "reduce", "mortality", "adults"]
    t = ["fasting", "mortality"]
    assert bg.in_scope(_rec("W1", "Fasting and mortality", "x"), t)
    assert not bg.in_scope(_rec("W2", "Fasting and sleep", "nothing else"), t)
    oa = FakeOA([_rec("W1", "Fasting and mortality", "cohort"), _rec("W2", "Sleep", "fasting only")])
    s = bg.scope("fasting mortality", oa)
    assert [r["id"][-2:] for r in s.records] == ["W1"] and s.seen == 2
    assert oa.calls[0] == ("title_and_abstract.search:fasting mortality,type:article,has_abstract:true",
                           "cited_by_count:desc")


def test_brief_from_mocked_extractions_is_deterministic_and_honest(tmp_path):
    recs = [_rec("W1", "Fasting and mortality", "fasting mortality cohort"),
            _rec("W2", "Fasting trial and mortality", "fasting mortality trial", year=2023)]
    papers, exts = bg.extract_all(recs, CannedLLM(), tmp_path / "cache")
    b = bg.assemble("fasting and mortality?", papers, exts, terms=["fasting", "mortality"], seen=2, made_on="2026-12-08")
    assert [f["text"] for f in b["findings"]] == ["Finding of openalex:W1.", "Finding of openalex:W2."]
    assert b["recurring_problems"] == [{"category": "small-sample-size", "papers": ["openalex:W1", "openalex:W2"]}]
    assert b["accuracy"].startswith("Accuracy not yet measured") and len(b["not_checked"]) == 2
    again = bg.assemble("fasting and mortality?", papers, exts, terms=["fasting", "mortality"], seen=2, made_on="2026-12-08")
    assert again == b
    # cached: a second extraction makes no call
    class Boom(LLMClient):
        name = "programmable-mock"
        def generate(self, prompt, *, validate=None):
            raise AssertionError("cache should have answered")
    bg.extract_all(recs, Boom(), tmp_path / "cache")

    out = bg.write_outputs(b, tmp_path / "out")
    h = (tmp_path / "out" / "brief.html").read_text()
    assert "Accuracy not yet measured." in h and "Not checked in this brief" in h and "<script" not in h
    bib = (tmp_path / "out" / "brief.bib").read_text()
    assert bib.count("@article{") == 2 and "doi = {10.1/w1}" in bib and "Lovelace" in bib
    assert out["json"] and out["html"] and out["bib"]


def test_html_escapes_everything():
    b = {"question": "<script>x</script>", "made_on": "d", "scope": {"kept": 0, "seen": 0, "rule": "r"},
         "papers": [], "findings": [{"paper_id": "openalex:W1", "text": "<b>"}], "next_steps": [],
         "recurring_problems": [], "not_checked": [], "accuracy": "Accuracy not yet measured. x"}
    h = bg.render_html(b)
    assert "<script>x" not in h and "&lt;b&gt;" in h


def test_dry_run_projects_cost_against_the_cap_without_any_llm():
    oa = FakeOA([_rec("W1", "a", "b")] * 20)
    r = bg.dry_run("fasting mortality", oa, 250.0)
    assert r["papers_read"] == min(bg.N_PAPERS, 60) and r["batch"]["inr"] < r["interactive"]["inr"]
    assert r["fits_cap"] == {"interactive": r["interactive"]["inr"] <= 250, "batch": True}
    assert bg.dry_run("fasting mortality", oa, 0.01)["fits_cap"]["interactive"] is False
    assert bg.projected(0)["inr"] == 0


def test_nothing_is_spent_without_an_explicit_paid_run():
    """Owner decision 2026-12-09 enabled live (test) briefs. Spending still
    needs --pay with --id, --out and an explicit --cap; anything else spends
    nothing."""
    for argv in (["--question", "x"],
                 ["--question", "x", "--pay"],
                 ["--question", "x", "--pay", "--id", "b1", "--out", "/tmp/x"],          # no explicit cap
                 ["--question", "x", "--pay", "--id", "b1", "--cap", "50"],              # no output folder
                 ["--question", "x", "--pay", "--dry-run", "--id", "b1", "--out", "/tmp/x", "--cap", "5"]):
        with pytest.raises(SystemExit):
            bg.main(argv)


class FakeBatch:
    """A stand-in for GeminiBatchClient: answers with CannedLLM's extraction
    and usage figures (a TEST FIXTURE, never published)."""
    def __init__(self):
        self.submitted = []

    def submit(self, prompts, *, display_name):
        self.submitted.append(dict(prompts))
        return "batches/fake-1"

    def wait(self, bid, *, poll_interval_s, timeout_s):
        class J:
            done, succeeded, state = True, True, "JOB_STATE_SUCCEEDED"
        return J()

    def results_with_usage(self, job):
        llm = CannedLLM()
        return {pid: (llm.generate(pr), {"promptTokenCount": 1000, "candidatesTokenCount": 500,
                                         "thoughtsTokenCount": 2000})
                for pid, pr in self.submitted[-1].items()}


def _money(tmp_path, monkeypatch, brief_cap=250):
    from backend.app.extraction.spend_ledger import SpendLedger
    mp = tmp_path / "money.json"
    mp.write_text(json.dumps({"account_total_inr": 1000, "safety_buffer_inr": 50, "console_spent_inr": None,
                              "console_spent_date": None, "brief_cap_inr": brief_cap}))
    lp = tmp_path / "ledger.json"
    lp.write_text(json.dumps({"cap_inr": 5000, "cap_usd": 5000 / 84, "fx_usd_to_inr": 84.0,
                              "cumulative_usd": 0.0, "cumulative_inr": 0.0, "entries": []}))
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(mp))
    monkeypatch.setenv("SPEND_LEDGER_PATH", str(lp))
    monkeypatch.setenv("SPEND_PROJECTIONS_PATH", str(tmp_path / "proj.jsonl"))
    monkeypatch.setattr(SpendLedger, "_instance", SpendLedger(lp))
    return lp


def test_a_live_brief_is_one_batch_billed_once_as_brief_spend_with_its_true_cost(tmp_path, monkeypatch):
    lp = _money(tmp_path, monkeypatch)
    recs = [_rec("W1", "Fasting and mortality", "fasting mortality cohort"),
            _rec("W2", "Fasting trial and mortality", "fasting mortality trial", year=2023)]
    fb = FakeBatch()
    r = bg.live("fasting and mortality?", "t1", 50.0, tmp_path / "out", FakeOA(recs), fb, model="gemini-test")
    assert r["status"] == "made" and r["extracted"] == 2 and not r["failed"]
    assert len(fb.submitted) == 1 and r["ledger_category"] == "brief"
    entries = json.loads(lp.read_text())["entries"]
    assert len(entries) == 2 and all(e.get("category") == "brief" and e.get("brief_id") == "t1" for e in entries)
    assert all(e["thoughts_tokens"] == 2000 for e in entries)                     # thinking is billed
    b = json.loads((tmp_path / "out" / "brief.json").read_text())
    assert b["cost"]["recorded_inr"] == pytest.approx(sum(e["cost_inr"] for e in entries), abs=1e-3)
    assert b["cost"]["mode"] == "batch" and b["cost"]["papers_extracted"] == 2
    assert not (tmp_path / "out" / "_batch_state.json").exists()
    assert "SPEND_CATEGORY" not in __import__("os").environ                     # budget closed afterwards


def test_a_live_brief_over_its_cap_is_refused_before_anything_is_submitted(tmp_path, monkeypatch):
    _money(tmp_path, monkeypatch)
    fb = FakeBatch()
    r = bg.live("fasting and mortality?", "t2", 0.01, tmp_path / "out",
                FakeOA([_rec("W1", "Fasting and mortality", "fasting mortality")]), fb, model="gemini-test")
    assert r["status"].startswith("refused") and fb.submitted == []


def test_projections_include_thinking_tokens():
    assert bg.OUT_TOKENS_LIVE >= 2500                     # measured mean billed output 2,509 (thinking included)
    p = bg.live_projection({"openalex:W1": "x" * 4000})
    from backend.app.extraction.pricing import cost
    assert p == pytest.approx(cost(1000, bg.OUT_TOKENS_LIVE, batch=True) * 84, rel=0.2)


def test_the_workflow_is_dry_run_only_with_a_cap():
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "brief.yml").read_text())
    on = wf.get("on") or wf.get(True)
    assert set(on) == {"workflow_dispatch"}
    assert {"question", "spend_cap_inr"} <= set(on["workflow_dispatch"]["inputs"])
    assert wf["permissions"] == {"contents": "read"}
    text = (REPO / ".github" / "workflows" / "brief.yml").read_text()
    assert "GEMINI" not in text and "--dry-run" in text
    for step in wf["jobs"]["dry-run"]["steps"]:
        if "uses" in step:
            assert re.search(r"@[0-9a-f]{40}", step["uses"]), step["uses"]       # pinned by SHA
