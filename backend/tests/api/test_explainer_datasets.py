"""Disagreement explainer labels (code-made, never change the audit verdict)
and shared-data counts (grouped by spelling only)."""
from __future__ import annotations

import json

from backend.app.api import datasets as D
from backend.app.api import explainer as E


def _f(**vals):
    return {k: {"value": v, "source_sentence": "s.", "status": "reported"} for k, v in vals.items()}


BASE = dict(population="adults aged 50 to 70 in Spain", design="randomized controlled trial",
            outcome_definition="death from any cause", measurement="food frequency questionnaire",
            follow_up="median 5 years")


def test_labels_follow_the_rules():
    a = _f(**BASE, result_direction="positive")
    assert E.label(a, _f(**BASE, result_direction="negative"))[0] == "likely genuine contradiction"
    assert E.label(a, _f(**BASE, result_direction="null"))[0] == "likely genuine contradiction"
    assert E.label(a, _f(**BASE, result_direction="positive"))[0] == "possibly compatible"
    assert E.label(a, _f(**{**BASE, "population": "schoolchildren in Ohio"}, result_direction="negative"))[0] \
        == "differs in population"
    assert E.label(a, _f(**{**BASE, "design": "cohort"}, result_direction="negative"))[0] == "differs in design"
    assert E.label(a, _f(**{**BASE, "follow_up": "two weeks"}, result_direction="negative"))[0] == "differs in follow-up"
    assert E.label(a, _f(population="x adults", result_direction="negative"))[0] == "not enough information"
    assert E.label(None, a)[0] == "not enough information"
    assert all(E.label(a, b)[0] in E.LABELS for b in (a, None))
    # a bare head count is not a population: not compared, so too little is left to compare
    thin = _f(population="3,998,626 individuals", design="randomized controlled trial",
              outcome_definition="death from any cause", result_direction="negative")
    lab, why = E.label(a, thin)                          # population not comparable: 2 fields left, needs 3
    assert lab == "not enough information" and "described by both" in why
    head_count = _f(**{**BASE, "population": "3,998,626 individuals"}, result_direction="negative")
    assert E.label(a, head_count)[0] == "likely genuine contradiction"   # not "differs in population"
    assert E.label(a, _f(**{k: v for k, v in BASE.items()}))[1].startswith("a study does not report the direction")


def test_explainer_never_changes_the_audit_verdict_and_every_value_has_its_sentence(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "SD_DIR", tmp_path)
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "W1.json").write_text(json.dumps({"fields": _f(**BASE, result_direction="positive")}))
    (tmp_path / "lib" / "W2.json").write_text(json.dumps({"fields": _f(**BASE, result_direction="negative")}))
    e = E.explain("lib", {"slug": "s", "a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2",
                          "consumer": {"verdict": "artifact"}})
    assert e["label"] == "likely genuine contradiction" and e["audit_verdict"] == "artifact" and e["audit_unchanged"]
    assert all(r["a"]["source_sentence"] and r["b"]["source_sentence"] for r in e["rows"])


def test_committed_explainers_are_one_per_audited_disagreement():
    out = E.PUB / "explainers"
    for f in out.glob("*.json"):
        d = json.loads(f.read_text())
        assert d["label"] in E.LABELS and d["audit_verdict"] in E.AUDITED


def test_dataset_names_group_by_spelling_only_and_search_sources_are_not_counted():
    assert D.key("Nurses' Health Study (NHS)") == D.key("nurses health study")
    assert D.key("Adult dataset") == D.key("Adult") != D.key("Adult Income")
    assert D.key("PubMed") in D.SEARCH_SOURCES
    for slug, d in D._libs():
        got = json.loads((d / "datasets.json").read_text())
        assert got == json.loads(json.dumps(D.library(d, slug))), slug  # current
        assert got["distinct_datasets"] == len(got["datasets"])
        assert not any(r["key"] in D.SEARCH_SOURCES for r in got["datasets"])


def test_study_design_dataset_names_count_only_when_reported(tmp_path):
    lib = tmp_path / "lib"
    (lib / "paper").mkdir(parents=True)
    sd = tmp_path / "sd" / "x"
    sd.mkdir(parents=True)
    for wid, meth in (("W1", ["UK Biobank"]), ("W2", []), ("W3", [])):
        (lib / "paper" / f"{wid}.json").write_text(json.dumps({"wid": wid, "methodologies": [{"datasets": meth}]}))
    (sd / "W2.json").write_text(json.dumps({"fields": {"datasets": {"status": "reported", "value": ["UK Biobank (UKB)"]}}}))
    (sd / "W3.json").write_text(json.dumps({"fields": {"datasets": {"status": "not reported", "value": ["UK Biobank"]}}}))
    got = D.library(lib, "x", sd_root=tmp_path / "sd")
    assert got["shared_datasets"] == 1 and got["datasets"][0]["papers"] == ["W1", "W2"]   # W3 not reported: not counted
    assert D.library(lib)["shared_datasets"] == 0                                         # without study designs
