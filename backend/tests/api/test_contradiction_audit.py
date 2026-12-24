"""Tests for the contradiction-audit reader — verdict lookup and
attach_verdicts. Uses the real diet-and-mortality audit JSON."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.api.contradiction_audit import (
    _key,
    attach_verdicts,
    audit_summary,
    load_audit,
    load_current,
    verdict_lookup,
)


def test_load_audit_diet_reads_expected_fields():
    a = load_audit("diet-and-mortality")
    assert a["domain"] == "diet-and-mortality"
    assert a["basis"] and "hand review" in a["basis"].lower()
    assert len(a["verdicts"]) >= 10            # append-only: later audits add dated verdicts
    assert all(v.get("date") for v in a["verdicts"][10:])
    # The iteration-2 audit (first 7) must never be rewritten by later passes.
    assert [v["verdict"] for v in a["verdicts"][:7]] == [
        "genuine", "artifact", "genuine", "genuine", "genuine", "genuine",
        "duplicate"]


def test_verdict_lookup_maps_by_content_not_index():
    table = verdict_lookup("diet-and-mortality")
    k = _key(
        "openalex:W2109401990", "openalex:W2513212958",
        "Unprocessed red meat consumption is not associated with incident stroke.",
        "Consumption of 100 g/day of unprocessed red meat is associated with an 11% increased risk",
    )
    assert k in table
    # judged genuine in the first audit; the dated re-check of 2026-12-24 (its own file) set it aside, with its reason
    assert table[k]["verdict"] == "artifact" and table[k]["date"] == table[k]["rechecked"] == "2026-12-24"
    assert load_audit("diet-and-mortality")["verdicts"][0]["verdict"] == "genuine"
    assert load_current("diet-and-mortality")["verdicts"][0]["previous"]["verdict"] == "genuine"
    k_swapped = _key(
        "openalex:W2513212958", "openalex:W2109401990",
        "Consumption of 100 g/day of unprocessed red meat is associated with an 11% increased risk",
        "Unprocessed red meat consumption is not associated with incident stroke.",
    )
    assert k_swapped == k


def test_attach_verdicts_for_the_diet_seven():
    raw = [
        {"a_paper_id": "openalex:W2109401990",
         "b_paper_id": "openalex:W2513212958",
         "a_text": "Unprocessed red meat consumption is not associated with incident stroke.",
         "b_text": "Consumption of 100 g/day of unprocessed red meat is associated with an 11% increased risk of stroke."},
        {"a_paper_id": "openalex:W2126726883",
         "b_paper_id": "openalex:W2787107952",
         "a_text": "The decreased risk of myocardial infarction was similar between men consuming less than 10 g",
         "b_text": "Increased alcohol consumption is log-linearly associated with a lower risk of myocardial infarction"},
        {"a_paper_id": "openalex:W2109129984",
         "b_paper_id": "openalex:W2311763102",
         "a_text": "Alcohol consumption is associated with a lower risk of all-cause mortality compared",
         "b_text": "After adjusting for abstainer biases and study quality characteristics, low-volume alcohol"},
    ]
    attached = attach_verdicts("diet-and-mortality", raw)
    assert attached[0]["audit"]["verdict"] == "artifact" and attached[0]["audit"]["rechecked"] == "2026-12-24"
    assert attached[1]["audit"]["verdict"] == "artifact"
    assert attached[2]["audit"]["verdict"] == "duplicate"


# The 2026-10 hand audit of the first 10 diet pairs. It is append-only:
# weekly growth may add newly flagged pairs (unaudited until the owner
# checks them) and the owner may add verdicts, but these entries never change.
DIET_AUDIT_V1_SHA256 = "27ca2303cf768178910e2ed27eb2e344d25dd0b0a3e0de22c1a2b7fb2329b16a"


def test_audit_summary_for_diet_matches_hand_count():
    import hashlib
    audit = json.loads(Path("data/domains/diet-and-mortality/reasoning/contradiction_audit.json").read_text())
    first = audit["verdicts"][:10]
    assert hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest() == DIET_AUDIT_V1_SHA256
    assert [v["verdict"] for v in first].count("genuine") == 5
    p = Path("data/domains/diet-and-mortality/reasoning/contradictions.json")
    items = json.loads(p.read_text()).get("items", [])
    s = audit_summary("diet-and-mortality", items)
    assert s["genuine"] == sum(v["verdict"] == "genuine" for v in load_current("diet-and-mortality")["verdicts"]) >= 5 and s["artifact"] >= 2 and s["duplicate"] >= 3, s
    assert s["raw_flagged"] == s["genuine"] + s["artifact"] + s["duplicate"] + s["unaudited"], s
    assert s["raw_flagged"] - s["unaudited"] == len(audit["verdicts"]), s   # every verdict maps to a pair
    assert s["confirmed"] == s["genuine"], s


def test_claims_that_start_alike_keep_their_own_verdict_date_and_basis(monkeypatch):
    """Two flags of one paper pair whose claims share their first 60 characters must not share a verdict."""
    from backend.app.api import contradiction_audit as C
    start = "Highest versus lowest intake is associated with a higher risk of dying "
    pair = {"a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2"}
    rows = [{**pair, "a_text_starts": start + x, "b_text_starts": "No link.", "full_text": True, "verdict": v,
             "date": "2026-12-23", "basis": "claims"} for x, v in (("of heart disease.", "genuine"), ("of any cause.", "duplicate"))]
    monkeypatch.setattr(C, "load_audit", lambda slug: {"basis": "abstracts", "date": "2026-09-30", "verdicts": rows + [
        {"a_paper_id": "openalex:W3", "b_paper_id": "openalex:W4", "a_text_starts": "x", "b_text_starts": "y", "verdict": "artifact"}]})
    got = C.attach_verdicts("lib", [{**pair, "a_text": start + "of heart disease.", "b_text": "No link."},
                                    {**pair, "a_text": start + "of any cause.", "b_text": "No link."},
                                    {"a_paper_id": "openalex:W3", "b_paper_id": "openalex:W4", "a_text": "x", "b_text": "y"}])
    assert [g["audit"]["verdict"] for g in got] == ["genuine", "duplicate", "artifact"]
    assert [g["audit"]["date"] for g in got] == ["2026-12-23", "2026-12-23", "2026-09-30"]
    assert got[2]["audit"]["basis"] == "abstracts"


def test_no_paper_pair_is_counted_as_genuine_twice_by_the_2026_12_23_audit():
    for p in Path("data/domains").glob("*/reasoning/contradiction_audit.json"):
        g = [tuple(sorted((v["a_paper_id"], v["b_paper_id"]))) for v in json.loads(p.read_text())["verdicts"]
             if v["verdict"] == "genuine" and v.get("date") == "2026-12-23"]
        assert len(g) == len(set(g)), p


def test_unaudited_domain_gets_unaudited_verdicts():
    raw = [{"a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2",
             "a_text": "a", "b_text": "b"}]
    attached = attach_verdicts("ml-fairness", raw)
    assert attached[0]["audit"]["verdict"] == "unaudited"
    s = audit_summary("ml-fairness", raw)
    assert s["unaudited"] == 1
    assert s["confirmed"] == 0


def test_less_sure_pairs_are_marked_but_never_counted():
    """The second read only sorts set-aside pairs: a less-sure pair stays an artifact, so it is never a result."""
    from backend.app.api.language import is_visible
    from backend.app.api.contradiction_titles import make_set_aside_title, make_verdict_label
    seen = 0
    for p in Path("data/domains").glob("*/reasoning/contradiction_audit.json"):
        for v in json.loads(p.read_text())["verdicts"]:
            if "second_read" in v:
                assert v["verdict"] == "artifact" and v["second_read"] in ("less_sure", "not_a_disagreement")
                seen += v["second_read"] == "less_sure"
    assert seen
    assert not is_visible({"verdict": "artifact", "less_sure": True})
    assert make_verdict_label("artifact", True).startswith("Possible disagreement (less sure)")
    assert make_set_aside_title("artifact", None, "a", "b", True).startswith("Less sure")
