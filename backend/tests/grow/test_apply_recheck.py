"""The re-check importer decides nothing: it checks quotes, keeps what it replaces, and works out what was read."""
import copy

import pytest

from tools.launch import apply_recheck as R

A, B = "Depletion lowered later self-control in a sample of students.", "No depletion effect was found across the twelve laboratories."
PAIR = {"lib": "x", "slug": "s", "sides": [{"wid": "W1", "abstract": f"Intro. {A} End.", "full_text": False},
                                           {"wid": "W2", "abstract": f"Intro. {B} End.", "full_text": False}]}
OPP = {"a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2", "a_text": A, "b_text": B}
ROW = {"slug": "s", "verdict": "keep", "reason": "They answer the same question differently.", "quote_a": A, "quote_b": B}


@pytest.fixture
def audit(monkeypatch):
    v = {"a_paper_id": "openalex:W2", "b_paper_id": "openalex:W1", "a_text_starts": B[:60], "b_text_starts": A[:60],
         "verdict": "genuine", "reason": "old reason", "date": "2026-12-23", "basis": "abstracts"}
    monkeypatch.setattr(R.CA, "load_audit", lambda slug: {"verdicts": [copy.deepcopy(v)]})


def test_a_quote_that_is_not_in_the_paper_or_a_missing_pair_is_refused():
    assert R.problems([PAIR], {"s": ROW}) == []
    assert "quote_b" in R.problems([PAIR], {"s": {**ROW, "quote_b": "Words nobody wrote in that paper at all, ever."}})[0]
    assert "quote_a" in R.problems([PAIR], {"s": {**ROW, "quote_a": "students"}})[0]
    assert R.problems([PAIR], {}) == ["not judged: s"]


def test_a_kept_pair_stays_and_says_what_it_was_checked_against(audit):
    v = R.apply([PAIR], {"s": ROW}, lambda p: OPP)["x"]["verdicts"][0]
    assert (v["verdict"], v["reason"], v["checked_against"], v["rechecked"]) == ("genuine", "old reason", "abstracts", R.DATE)
    assert v["quotes"] == {"a": B, "b": A}                       # the audit names the two papers the other way round


def test_a_failed_pair_gets_a_dated_change_and_keeps_its_old_verdict(audit):
    row = {**ROW, "verdict": "less_sure", "reason": "Different samples."}
    pair = copy.deepcopy(PAIR)
    pair["sides"][0]["full_text"] = True
    v = R.apply([pair], {"s": row}, lambda p: OPP)["x"]["verdicts"][0]
    assert (v["verdict"], v["second_read"], v["date"], v["checked_against"]) == ("artifact", "less_sure", R.DATE, "full text of one paper")
    assert v["previous"] == {"verdict": "genuine", "reason": "old reason", "date": "2026-12-23", "basis": "abstracts"}
