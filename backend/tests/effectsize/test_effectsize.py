"""Effect sizes: the model extracts, code checks. Failures are 'not yet verified' (kept, never dropped); a missing value
is 'not reported' (never inferred); no pooling anywhere. A programmable mock stands in for the model: no network."""
from __future__ import annotations

import json

import pytest

from backend.app.effectsize import extract as E
from backend.app.effectsize import run as R

TEXT = ("Participants (n = 4,521) were followed for 8 years. The hazard ratio for all-cause mortality was 0.82 "
        "(95% CI 0.71 to 0.95) in the highest versus lowest intake. Mean difference was -2.5 points.")
S_HR = "The hazard ratio for all-cause mortality was 0.82 (95% CI 0.71 to 0.95) in the highest versus lowest intake."
S_N = "Participants (n = 4,521) were followed for 8 years."


def _answer(**over):
    base = {"effect_measure": {"value": "hazard ratio", "source_sentence": S_HR},
            "effect_value": {"value": 0.82, "source_sentence": S_HR},
            "ci": {"value": [0.71, 0.95], "source_sentence": S_HR},
            "ci_level": {"value": 95, "source_sentence": S_HR},
            "standard_error": {"value": "not reported", "source_sentence": "not reported"},
            "n": {"value": 4521, "source_sentence": S_N},
            "direction": {"value": "decrease", "source_sentence": S_HR}}
    base.update(over)
    return json.dumps(base)


def _v(raw, text=TEXT):
    return E.validate(raw, paper_id="openalex:W1", claim_text="c", text=text, source="abstract", model="mock")


class _Mock:
    model_name = "programmable-mock"

    def __init__(self, answer):
        self.answer, self.seen = answer, []

    def generate(self, prompt):
        self.seen.append(prompt)
        return self.answer


def test_a_clean_extraction_passes_every_check_and_keeps_its_sentences():
    r = _v(_answer())
    assert r.verification == "verified" and all(c.ok for c in r.checks)
    assert r.fields["effect_value"].value == 0.82 and r.fields["n"].value == 4521        # "4,521" read as 4521
    assert r.fields["ci"].value == [0.71, 0.95] and r.fields["effect_value"].source_sentence == S_HR
    assert r.fields["standard_error"].status == "not reported"


def test_the_model_is_given_the_claim_and_the_paper_text_and_asked_for_extraction_only():
    m = _Mock(_answer())
    E.extract("openalex:W1", "T", "Red meat and mortality", TEXT, "abstract", m)
    p = m.seen[0]
    assert "Red meat and mortality" in p and TEXT in p and "Never infer, convert, compute" in p
    assert "pool" not in p.lower() and "rank" not in p.lower()


@pytest.mark.parametrize("over,reason", [
    ({"direction": {"value": "increase", "source_sentence": S_HR}}, "direction agrees"),                  # HR 0.82 is a decrease
    ({"effect_value": {"value": 1.2, "source_sentence": S_HR}}, "appears in its sentence"),                # not in the sentence
    ({"ci": {"value": [0.9, 0.95], "source_sentence": S_HR}}, "interval"),                                 # excludes the estimate
    ({"n": {"value": 0, "source_sentence": S_N}}, "n is a positive"),
    ({"effect_measure": {"value": "vibes", "source_sentence": S_HR}}, "allowed"),
])
def test_a_failed_check_is_not_yet_verified_with_the_reason_and_the_value_is_kept(over, reason):
    r = _v(_answer(**over))
    assert r.verification == "not yet verified"
    assert any(not c.ok and reason in c.name + c.detail for c in r.checks)
    assert r.fields["effect_value"].status in ("reported", "not yet verified") and r.fields["effect_value"].value != "not reported"


def test_a_quote_that_is_not_in_the_paper_is_not_yet_verified_but_not_dropped():
    r = _v(_answer(effect_value={"value": 0.82, "source_sentence": "The hazard ratio was 0.82 in a different sentence."}))
    f = r.fields["effect_value"]
    assert f.status == "not yet verified" and "not found in the paper text" in (f.note or "") and f.value == 0.82
    assert r.verification == "not yet verified"


def test_unit_sanity_ratios_positive_and_correlations_within_one():
    s = "The correlation was 1.4 in this sample."
    bad = _v(_answer(effect_measure={"value": "correlation", "source_sentence": s},
                     effect_value={"value": 1.4, "source_sentence": s}, ci={"value": "not reported", "source_sentence": "not reported"},
                     direction={"value": "increase", "source_sentence": s}), text=TEXT + " " + s)
    assert bad.verification == "not yet verified" and any("-1 to 1" in c.detail for c in bad.checks if not c.ok)
    neg = {"effect_value": {"value": -0.5, "source_sentence": "The hazard ratio was -0.5 here."}}
    assert _v(_answer(**neg), text=TEXT + " The hazard ratio was -0.5 here.").verification == "not yet verified"


def test_nothing_is_inferred_a_missing_value_is_not_reported():
    none = {k: {"value": "not reported", "source_sentence": "not reported"} for k in E.FIELDS}
    r = _v(json.dumps(none))
    assert r.verification == "not reported" and all(v.status == "not reported" for v in r.fields.values())
    only = _answer(ci={"value": "not reported", "source_sentence": "not reported"},
                   n={"value": "not reported", "source_sentence": "not reported"})
    r2 = _v(only)
    assert r2.fields["ci"].status == "not reported" and r2.fields["n"].status == "not reported"
    assert r2.verification == "verified"                      # what is reported checks out; nothing is filled in


def test_no_pooling_or_verdict_fields_exist():
    assert set(E.EffectSize.model_fields) == {"schema_version", "paper_id", "claim_text", "claim_key", "input_source",
                                              "model", "prompt_hash", "fields", "checks", "verification"}
    assert set(E.FIELDS) == {"effect_measure", "effect_value", "ci", "ci_level", "standard_error", "n", "direction"}


def test_the_dry_run_counts_live_disagreement_items_and_spends_nothing(tmp_path):
    plan = R.plan(tmp_path / "out")
    items = plan["items"]
    assert items and len({i["claim_key"] for i in items}) == len(items)
    assert all(i["wid"] and i["claim_text"] for i in items)
    res = R.run(cap=1.0, pay=False, out=tmp_path / "out")
    assert res["status"].startswith("dry run") and not (tmp_path / "out").exists()


def test_pay_is_refused_when_the_padded_projection_exceeds_the_cap(tmp_path):
    res = R.run(cap=1.0, pay=True, client=object(), out=tmp_path / "out")
    assert res["status"].startswith("refused") and "exceeds the cap" in res["status"]


def test_the_committed_dry_run_report_names_the_dispatch_command_and_the_budget():
    t = (R.REPORT).read_text()
    assert "Projected calls" in t and "python -m backend.app.effectsize.run --cap" in t and "--pay" in t
    assert "Money rule (config/money.json)" in t


def test_publish_writes_a_file_only_where_something_was_extracted_and_never_pools(tmp_path):
    from backend.app.effectsize import publish as P
    pub, data = tmp_path / "pub", tmp_path / "data"
    (pub / "opportunity").mkdir(parents=True)
    (pub / "libraries.json").write_text(json.dumps({"libraries": [{"slug": "lib", "snapshot_path": "/data"}]}))
    (pub / "opportunity" / "opp-x.json").write_text(json.dumps({
        "slug": "opp-x", "gap_type": "disagreement", "a_paper_id": "openalex:W1", "a_text": "claim a",
        "b_paper_id": "openalex:W2", "b_text": "claim b"}))
    assert P.write(pub, data) == 0 and not (pub / "effects").exists()                  # nothing extracted: nothing written
    rec = _v(_answer())
    (data / "lib").mkdir(parents=True)
    (data / "lib" / f"W1-{E.claim_key('openalex:W1', 'claim a')}.json").write_text(json.dumps(rec.model_dump()))
    assert P.write(pub, data) == 1
    out = json.loads((pub / "effects" / "opp-x.json").read_text())
    assert set(out) == {"a", "b"} and out["b"] is None and out["a"]["fields"]["effect_value"]["value"] == 0.82
    assert "prompt_hash" not in out["a"]                                              # pipeline bookkeeping never published
