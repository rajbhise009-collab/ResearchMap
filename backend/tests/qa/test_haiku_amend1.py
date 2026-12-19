"""Amendment 1 scorer (tools/qa/haiku_ab_amend1.py) on synthetic data only.

Nothing here reads data/qa/haiku/: every plan, stored Gemini output and Haiku
answer is built in a temp directory."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("haiku_ab_amend1", REPO / "tools" / "qa" / "haiku_ab_amend1.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

from backend.app.studydesign import extract as SD  # noqa: E402

TEXT = ("We recruited 120 participants (students) for a randomized controlled trial. "
        "Participants completed a Stroop task as the manipulation. "
        "Persistence on anagrams was the outcome, measured in seconds. "
        "Persistence was measured using a timed anagram task. "
        "Data are available at osf.io/abcde for everyone. "
        "Depletion significantly reduced persistence compared with control. "
        "We used the Student Persistence Panel dataset in this study. "
        "Participants were followed up two weeks later by email. "
        "Analysis code is available on github for reuse. "
        "The study was preregistered on AsPredicted before data collection.")
SENT = {
    "population": ("students", "We recruited 120 participants (students) for a randomized controlled trial."),
    "sample_size": (120, "We recruited 120 participants (students) for a randomized controlled trial."),
    "design": ("randomized controlled trial", "We recruited 120 participants (students) for a randomized controlled trial."),
    "follow_up": ("two weeks", "Participants were followed up two weeks later by email."),
    "exposure_or_intervention": ("Stroop task", "Participants completed a Stroop task as the manipulation."),
    "outcome_definition": ("persistence on anagrams", "Persistence on anagrams was the outcome, measured in seconds."),
    "measurement": ("timed anagram task", "Persistence was measured using a timed anagram task."),
    "datasets": (["Student Persistence Panel"], "We used the Student Persistence Panel dataset in this study."),
    "result_direction": ("negative", "Depletion significantly reduced persistence compared with control."),
    "data_availability": ("osf.io/abcde", "Data are available at osf.io/abcde for everyone."),
    "code_availability": ("github", "Analysis code is available on github for reuse."),
    "preregistration": ("AsPredicted", "The study was preregistered on AsPredicted before data collection."),
}


def _ext(pid, claims, lims, fw=()):
    return {"paper_id": pid,
            "claims": [{"id": f"{pid}:c{i}", "paper_id": pid, "text": t, "type": "finding", "confidence": 0.9}
                       for i, t in enumerate(claims, 1)],
            "evidence": [], "methodologies": [],
            "limitations": [{"id": f"{pid}:l{i}", "paper_id": pid, "text": t, "normalized_category": "other",
                             "source_scope": sc} for i, (t, sc) in enumerate(lims, 1)],
            "future_work": [{"id": f"{pid}:f{i}", "paper_id": pid, "text": t, "addressed_by": None}
                            for i, t in enumerate(fw, 1)],
            "extracted_at": "2026-01-01T00:00:00Z", "extractor": "gemini:gemini-3.6-flash"}


@pytest.fixture
def world(tmp_path):
    reqs, raw = [], {}
    # set A: two papers
    for wid, g_claims, h_claims, lims in (
        ("W1", ["Depletion reduced persistence by 42 percent."], ["Depletion reduced persistence by 42 percent."],
         [("Small student sample.", "this_work")]),
        ("W2", ["Glucose restored self-control in 2019 samples."], ["Glucose restored self-control by 77 percent."],
         [("Prior work used small samples.", "prior_work")]),
    ):
        pid = f"openalex:{wid}"
        gf = tmp_path / f"{wid}_gemini.json"
        gf.write_text(json.dumps({"extraction": _ext(pid, g_claims, lims)}))
        prompt = f"Paper title: T {wid}\nYear: 2019\nAbstract: persistence fell 42 percent in 2019 samples."
        reqs.append({"set": "A", "key": f"A|{pid}", "paper_id": pid, "src": "abstract", "prompt": prompt,
                     "gemini_file": str(gf.relative_to(tmp_path)), "chunk": None})
        raw[f"A|{pid}"] = json.dumps(_ext(pid, h_claims, lims))
    # set B: three papers, every field reported by both; Haiku invents one sample size on paper B3
    for i in range(1, 4):
        pid = f"openalex:B{i}"
        fields = {f: {"value": v, "source_sentence": s, "status": "reported", "note": None} for f, (v, s) in SENT.items()}
        gf = tmp_path / f"B{i}.json"
        gf.write_text(json.dumps({"paper_id": pid, "input_source": "abstract", "fields": fields}))
        answer = {f: {"value": v, "source_sentence": s} for f, (v, s) in SENT.items()}
        if i == 3:
            answer["sample_size"] = {"value": 999, "source_sentence": SENT["sample_size"][1]}
        reqs.append({"set": "B", "key": f"B|B{i}", "paper_id": pid, "src": "abstract", "text": TEXT,
                     "prompt": f"Paper title: Paper B{i}\n{TEXT}", "gemini_file": str(gf.relative_to(tmp_path))})
        raw[f"B|B{i}"] = json.dumps(answer)
    # set C: genuine (H right), artifact (H right: none), duplicate (H wrong: supports), genuine (H invalid)
    for k, (audit, g, h) in enumerate((("genuine", "contradicts", "contradicts"), ("artifact", "contradicts", "none"),
                                       ("duplicate", "contradicts", "supports"), ("genuine", "contradicts", None))):
        reqs.append({"set": "C", "key": f"C|{k}", "audit": audit, "gemini": g, "prompt": "p"})
        raw[f"C|{k}"] = json.dumps({"relationship": h, "explanation": "x"}) if h else "not json"
    return {"plan": {"reqs": reqs}, "raw": raw, "repo": tmp_path}


def test_item3_counts_all_pairs_and_applies_both_conditions(world):
    r = S.item3(world["plan"], world["raw"])
    assert r["pairs"] == 4
    assert r["tally"]["gemini"] == {"correct": 3, "genuine_missed": 0, "invalid": 0}
    assert r["tally"]["haiku"] == {"correct": 2, "genuine_missed": 1, "invalid": 1}
    assert r["met"] is False
    assert S.correct_verdict("duplicate", "contradicts") and not S.correct_verdict("artifact", "contradicts")
    assert not S.correct_verdict("genuine", None)


def test_item2_per_field_agreement_and_disagreement_export(world):
    r = S.item2(world["plan"], world["raw"], world["repo"])
    pf = r["per_field"]
    assert pf["A.limitations"] == 1.0
    assert pf["A.claims"] == 0.5                      # one of two papers' claims differs
    assert pf["B.sample_size.value"] == pytest.approx(2 / 3)
    assert pf["B.population.value"] == 1.0
    assert r["met"] is False                         # 0.5 and 0.67 < 0.80
    d = r["disagreements"]
    assert any(x["field"] == "sample_size" and x["haiku"] == 999 and x["gemini_sentence"] for x in d)
    assert len(d) <= 20


def test_det_checks_quote_numbers_values_and_not_reported_cues():
    ok = {"attempted": True, "value": 120, "sentence": SENT["sample_size"][1]}
    assert not any(S.det_checks("sample_size", ok, TEXT).values())
    assert S.det_checks("sample_size", {**ok, "value": 999}, TEXT)["numbers"]
    assert S.det_checks("sample_size", {**ok, "value": 0, "sentence": "n = 0 total, 0 people in it."}, TEXT + " n = 0 total, 0 people in it.")["value"]
    assert S.det_checks("design", {"attempted": True, "value": "vibes", "sentence": SENT["design"][1]}, TEXT)["value"]
    assert S.det_checks("population", {"attempted": True, "value": "x", "sentence": "not in the paper at all ok"}, TEXT)["quote"]
    nr = {"attempted": False, "value": None, "sentence": None}
    assert S.det_checks("preregistration", nr, TEXT)["nr_flag"]           # paper mentions preregistration
    assert not S.det_checks("preregistration", nr, "Nothing relevant here.")["nr_flag"]
    gem_rejected = {"attempted": True, "value": None, "sentence": None, "note": S.NOTE_QUOTE}
    assert S.det_checks("population", gem_rejected, TEXT)["quote"]


def test_item6a_flags_haiku_invented_sample_size_and_compares_per_field(world):
    r = S.item6a(world["plan"], world["raw"], world["repo"])
    assert r["rates"]["B.sample_size"] == {"haiku": pytest.approx(1 / 3), "gemini": 0.0}
    assert r["per_field_met"]["B.sample_size"] is False
    assert r["per_field_met"]["B.population"] is True
    assert r["rates"]["A.claims_numbers"]["haiku"] == 0.5               # "77" is not in the source
    assert r["rates"]["A.claims_numbers"]["gemini"] == 0.0
    assert r["met"] is False
    assert "not applicable" in r["effect_size_consistency"]


def test_scope_label_mapping():
    assert S.scope_label({"limitations": []}) == "none"
    assert S.scope_label({"limitations": [{"source_scope": "this_work"}]}) == "own"
    assert S.scope_label({"limitations": [{"source_scope": "prior_work"}]}) == "prior"
    assert S.scope_label({"limitations": [{"source_scope": "this_work"}, {"source_scope": "prior_work"}]}) == "both"


def test_item6b_hand_labels(world, tmp_path):
    p = tmp_path / "labels.csv"
    with p.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["openalex_id", "limitation_scope", "has_limitation", "has_future_work"])
        w.writeheader()
        w.writerow({"openalex_id": "https://openalex.org/W1", "limitation_scope": "own", "has_limitation": "yes",
                    "has_future_work": "none"})
        w.writerow({"openalex_id": "https://openalex.org/W2", "limitation_scope": "own", "has_limitation": "yes",
                    "has_future_work": "explicit"})
        w.writerow({"openalex_id": "https://openalex.org/W999", "limitation_scope": "prior", "has_limitation": "no",
                    "has_future_work": "none"})
    r = S.item6b(world["plan"], world["raw"], world["repo"], p)
    assert r["papers_in_set_a"] == 2
    assert r["accuracy"]["haiku"]["scope"] == 0.5 and r["accuracy"]["gemini"]["scope"] == 0.5
    assert r["accuracy"]["haiku"]["has_limitation"] == 1.0
    assert r["accuracy"]["haiku"]["has_future_work"] == 0.5             # explicit -> yes, none extracted
    assert S.item6b(world["plan"], world["raw"], world["repo"], tmp_path / "missing.csv")["available"] is False


def test_blind_sheet_balanced_stratified_hidden_and_deterministic(world, tmp_path):
    sheet, key = S.blind_items(world["plan"], world["raw"], world["repo"])
    assert len(sheet) == 40 and len(key) == 40
    assert sum(k["model"] == "haiku" for k in key) == 20
    assert all("model" not in s for s in sheet)
    for who in ("haiku", "gemini"):
        fields = [k["field"] for k in key if k["model"] == who]
        assert len(set(fields)) == 12                                    # every field represented
    assert [k["model"] for k in key] != sorted(k["model"] for k in key)  # shuffled
    assert S.blind_items(world["plan"], world["raw"], world["repo"]) == (sheet, key)
    md, kp = tmp_path / "sheet.md", tmp_path / "key.json"
    S.write_blind(sheet, key, md, kp)
    text = md.read_text()
    assert "haiku" not in text.lower() and "gemini" not in text.lower()
    assert "| correct | partly | wrong |" in text
    assert json.loads(kp.read_text())["key"][0]["n"] == 1


def test_score_all_withholds_verdict(world, tmp_path):
    r = S.score_all(world["plan"], world["raw"], world["repo"], tmp_path / "none.csv")
    assert "withheld" in r["verdict"]
    assert r["item6c"]["status"] == "pending owner ratings"
    assert set(r["bars_known_so_far"]) == {"item2", "item3", "item6a"}
