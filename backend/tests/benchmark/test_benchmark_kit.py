"""Benchmark kit: deterministic blinded sample, offline form, agreement stats."""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


def _load(name):
    spec = importlib.util.spec_from_file_location(f"bench_{name}", REPO / "tools" / "benchmark" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


ag = _load("agreement")
sm = _load("sample")


def test_cohen_kappa_known_values():
    # Cohen (1960)-style table: 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no -> po .7, pe .5, kappa .4
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert ag.percent_agreement(a, b) == pytest.approx(0.7)
    assert ag.cohen_kappa(a, b) == pytest.approx(0.4)
    assert ag.cohen_kappa(["y", "n"], ["y", "n"]) == pytest.approx(1.0)
    assert ag.cohen_kappa(["y", "y"], ["y", "y"]) is None              # chance agreement 1: undefined
    assert ag.cohen_kappa([], []) is None


def test_bootstrap_is_seeded_and_brackets_the_estimate():
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    ci = ag.bootstrap(a, b, ag.cohen_kappa)
    assert ci == ag.bootstrap(a, b, ag.cohen_kappa) and ci[0] < 0.4 < ci[1]


def test_report_excludes_cant_tell_and_compares_raters(tmp_path):
    key = {"items": {"i1": {"type": "disagreement", "system_option": "the claims conflict"},
                     "i2": {"type": "disagreement", "system_option": "they do not conflict"},
                     "i3": {"type": "disagreement", "system_option": "they do not conflict"},
                     "i4": {"type": "open_question", "system_option": "a real, specific open question"}}}
    rows = [("R1", "i1", "the claims conflict"), ("R1", "i2", "they do not conflict"), ("R1", "i3", "can't tell"),
            ("R1", "i4", "not a real open question"),
            ("R2", "i1", "the claims conflict"), ("R2", "i2", "the claims conflict"), ("R2", "i3", "they do not conflict")]
    p = tmp_path / "r.csv"
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rater", "item_id", "rating"])
        w.writerows(rows)
    r = ag.report(key, ag.load_ratings([p]))
    d = r["rater_vs_system"]["R1"]["disagreement"]
    assert d["n"] == 2 and d["cant_tell"] == 1 and d["percent_agreement"] == 100.0 and d["kappa"] == 1.0
    assert r["rater_vs_system"]["R1"]["open_question"]["share_rated_real"] == 0.0
    assert r["rater_vs_rater"]["R1~R2"]["disagreement"]["n"] == 2


@pytest.fixture(scope="module")
def drawn():
    return sm.build(20261208)


def test_sample_is_about_120_deterministic_and_blinded(drawn):
    items, key = drawn
    assert key["counts"] == {"status": 50, "disagreement": 40, "open_question": 30}
    assert sm.build(20261208)[0] == items                              # same seed, same sample
    for it in items:
        assert "system" not in it and "library" not in it and "source" not in it
        assert set(it["options"]) == set(sm.OPTIONS[it["type"]])
    assert set(key["items"]) == {it["id"] for it in items}
    assert all(v["system_option"] in sm.OPTIONS[v["type"]] for v in key["items"].values())


def test_form_holds_no_system_verdicts(drawn, tmp_path):
    items, key = drawn
    html = sm.form_html(items)
    assert html.count('"id": "i') == len(items) or html.count('"id":"i') == len(items)
    for v in key["items"].values():
        assert v["source"] not in html
    assert "fetch(" not in html and "XMLHttpRequest" not in html and "<main>" in html


def test_sample_never_overwrites(tmp_path):
    (tmp_path / "x").write_text("drawn")
    assert sm.main(["--out", str(tmp_path)]) == 2


def test_gate_2a_on_the_expert_majority():
    items = {}
    # 10 status items: 8 'addressed' (system agrees with majority), 2 'not_addressed'
    for i in range(8):
        items[f"s{i}"] = {"type": "status", "system": "addressed", "system_option": "addresses it"}
    for i in range(8, 10):
        items[f"s{i}"] = {"type": "status", "system": "not_addressed", "system_option": "does not address it"}
    for i in range(10):
        items[f"d{i}"] = {"type": "disagreement", "system": "contradicts", "system_option": "the claims conflict"}
    key = {"items": items}
    r = {x: {} for x in ("E1", "E2", "E3")}
    for i in range(8):
        for x in r:
            r[x][f"s{i}"] = "addresses it"
    for x in r:                                   # one 'no evidence' item judged addressed by 2 of 3
        r[x]["s8"] = "addresses it" if x != "E3" else "does not address it"
        r[x]["s9"] = "does not address it"
    for i in range(10):
        for x in r:
            r[x][f"d{i}"] = "the claims conflict" if i < 7 else "they do not conflict"
    g = ag.gate_2a(key, r)
    assert g["G1_status_matches_majority"]["share"] == 0.9 and g["G1_status_matches_majority"]["pass"]
    assert g["G2_no_evidence_but_addressed"]["share"] == 0.5 and g["G2_no_evidence_but_addressed"]["pass"] is False
    assert g["G3_flagged_disagreements_genuine"]["share"] == 0.7 and g["G3_flagged_disagreements_genuine"]["pass"]
    assert g["gate_2a"] == "fail" and g["raters"] == 3
    assert ag.majority({"A": {"x": "a"}, "B": {"x": "b"}}) == {"x": None}       # a tie is no majority
    assert ag.gate_2a(key, {"E1": r["E1"]})["gate_2a"] == "inconclusive"          # one rater is not a panel
