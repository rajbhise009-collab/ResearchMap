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


def test_live_runs_are_refused_on_this_branch():
    with pytest.raises(NotImplementedError):
        bg.main(["--question", "x"])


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
