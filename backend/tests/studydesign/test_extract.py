"""Study-design extraction v1: the model only extracts; code checks every
field and every quoted sentence; unknown means "not reported"."""
from __future__ import annotations

import json

from backend.app.extraction.llm_client import ProgrammableMockLLMClient
from backend.app.studydesign import extract as SD

TEXT = ("We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years. "
        "Participants were randomly assigned to a Mediterranean diet or a control diet. "
        "The primary outcome was death from any cause, ascertained through national registries. "
        "Diet was measured with a validated 110-item food frequency questionnaire. "
        "The Mediterranean diet reduced mortality compared with the control diet. "
        "The trial was registered at ClinicalTrials.gov (NCT01234567).")


def _ans(**over):
    base = {
        "population": {"value": "adults aged 50 to 70", "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."},
        "design": {"value": "Randomized controlled trial", "source_sentence": "Participants were randomly assigned to a Mediterranean diet or a control diet."},
        "sample_size": {"value": 1204, "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."},
        "follow_up": {"value": "median 8 years", "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."},
        "exposure_or_intervention": {"value": "Mediterranean diet", "source_sentence": "Participants were randomly assigned to a Mediterranean diet or a control diet."},
        "outcome_definition": {"value": "all-cause death", "source_sentence": "The primary outcome was death from any cause, ascertained through national registries."},
        "measurement": {"value": "110-item FFQ", "source_sentence": "Diet was measured with a validated 110-item food frequency questionnaire."},
        "datasets": {"value": ["Lifelines"], "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."},
        "result_direction": {"value": "positive", "source_sentence": "The Mediterranean diet reduced mortality compared with the control diet."},
        "data_availability": {"value": "not reported", "source_sentence": "not reported"},
        "code_availability": {"value": "not reported", "source_sentence": "not reported"},
        "preregistration": {"value": "NCT01234567", "source_sentence": "The trial was registered at ClinicalTrials.gov (NCT01234567)."},
    }
    base.update(over)
    return json.dumps(base)


def test_every_field_keeps_its_source_sentence_or_says_not_reported():
    sd = SD.extract("openalex:W1", "t", TEXT, "fulltext", ProgrammableMockLLMClient([_ans()]))
    assert sd.schema_version == "study-design-v1" and sd.prompt_hash == SD.PROMPT_HASH and len(SD.PROMPT_HASH) == 12
    assert set(sd.fields) == set(SD.FIELDS)
    f = sd.fields
    assert f["design"].value == "randomized controlled trial" and f["sample_size"].value == 1204
    assert f["datasets"].value == ["Lifelines"] and f["result_direction"].value == "positive"
    for name, v in f.items():
        if v.status == "reported":
            assert v.source_sentence.rstrip(".").lower() in TEXT.lower(), name
        else:
            assert v.value in ("not reported", []) and v.source_sentence == "not reported", name
    assert f["data_availability"].status == "not reported" and f["code_availability"].status == "not reported"


def test_code_rejects_a_quote_not_in_the_paper_and_values_outside_the_schema():
    bad = _ans(population={"value": "children", "source_sentence": "We studied 400 children in Ohio schools."},
               design={"value": "a great trial", "source_sentence": "Participants were randomly assigned to a Mediterranean diet or a control diet."},
               sample_size={"value": "about a thousand", "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."},
               result_direction={"value": "promising", "source_sentence": "The Mediterranean diet reduced mortality compared with the control diet."})
    f = SD.extract("openalex:W1", "t", TEXT, "abstract", ProgrammableMockLLMClient([bad])).fields
    assert f["population"].status == "not reported" and "not found in the paper text" in f["population"].note
    assert f["design"].status == "not reported" and "allowed designs" in f["design"].note
    assert f["sample_size"].status == "not reported" and "whole number" in f["sample_size"].note
    assert f["result_direction"].status == "not reported"
    assert f["outcome_definition"].status == "reported"          # the rest still stands


def test_a_missing_field_is_not_reported_never_guessed():
    raw = json.dumps({"design": {"value": "cohort", "source_sentence": "We followed 1,204 adults aged 50 to 70 years in the Lifelines cohort for a median of 8 years."}})
    f = SD.extract("openalex:W1", "t", TEXT, "fulltext", ProgrammableMockLLMClient([raw])).fields
    assert f["design"].status == "reported"
    assert all(v.status == "not reported" for k, v in f.items() if k != "design")


def test_prompt_asks_for_verbatim_sentences_and_no_judgement():
    p = SD.render("A title", TEXT, "fulltext")
    assert "word for word" in p and "Do not judge" in p and TEXT in p and "full text" in p
