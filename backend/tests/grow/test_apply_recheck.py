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


def _now(row, pair=PAIR):
    raw = R.CA.load_audit("x")
    before = copy.deepcopy(raw)
    now = R.CA.layer_recheck(raw, {"items": R.apply([pair], {"s": row}, lambda p: OPP)["x"]})
    assert raw == before                                          # the audit itself is append-only: never rewritten
    return now["verdicts"][0]


def test_a_kept_pair_stays_and_says_what_it_was_checked_against(audit):
    v = _now(ROW)
    assert (v["verdict"], v["reason"], v["recheck_reason"], v["checked_against"], v["rechecked"], v["date"]) == \
        ("genuine", "old reason", ROW["reason"], "abstracts", R.DATE, "2026-12-23")
    assert v["quotes"] == {"a": B, "b": A}                       # the audit names the two papers the other way round


def test_a_failed_pair_gets_a_dated_change_and_keeps_its_old_verdict(audit):
    row = {**ROW, "verdict": "less_sure", "reason": "Different samples."}
    pair = copy.deepcopy(PAIR)
    pair["sides"][0]["full_text"] = True
    v = _now(row, pair)
    assert (v["verdict"], v["second_read"], v["reason"], v["date"], v["checked_against"]) == \
        ("artifact", "less_sure", "Different samples.", R.DATE, "full text of one paper")
    assert v["previous"] == {"verdict": "genuine", "reason": "old reason", "date": "2026-12-23", "basis": "abstracts"}


def test_every_recheck_record_on_disk_belongs_to_one_audit_entry():
    import json
    n = 0
    for p in (R.REPO / "data" / "domains").glob(f"*/reasoning/{R.CA.RECHECK}"):
        slug = p.parent.parent.name
        items = json.loads(p.read_text())["items"]
        assert sum(bool(v.get("rechecked")) for v in R.CA.load_current(slug)["verdicts"]) == len(items), slug
        n += len(items)
    assert n == 216
