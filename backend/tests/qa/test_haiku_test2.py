"""Test-2 harness and scorer (tools/qa/haiku_ab_test2.py) on synthetic data only."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("haiku_ab_test2", REPO / "tools" / "qa" / "haiku_ab_test2.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

from backend.app.studydesign import v2 as V2  # noqa: E402

TEXT = ("We randomly assigned 120 participants (students) to two conditions in a lab experiment. "
        "Participants completed a Stroop task as the manipulation. "
        "Persistence on anagrams was the outcome, measured in seconds. "
        "Persistence was measured using a timed anagram task. "
        "The effect depended on trait self-control, a moderation effect. ")
S1 = "We randomly assigned 120 participants (students) to two conditions in a lab experiment."
ANS = {"population": ("students", S1), "sample_size": (120, S1), "design": ("randomized experiment", S1),
       "exposure_or_intervention": ("Stroop task", "Participants completed a Stroop task as the manipulation."),
       "outcome_definition": ("persistence on anagrams", "Persistence on anagrams was the outcome, measured in seconds."),
       "measurement": ("timed anagram task", "Persistence was measured using a timed anagram task."),
       "result_direction": ("moderation or interaction", "The effect depended on trait self-control, a moderation effect.")}


def _answer(**over):
    a = {f: {"value": "not reported", "source_sentence": "not reported"} for f in V2.FIELDS}
    for f, (v, s) in ANS.items():
        a[f] = {"value": v, "source_sentence": s}
    for f, v in over.items():
        a[f] = v
    return json.dumps(a)


def _ext(pid, claims):
    return {"paper_id": pid, "claims": [{"id": f"{pid}:c{i}", "paper_id": pid, "text": t, "type": "finding",
                                         "confidence": 0.9} for i, t in enumerate(claims, 1)],
            "evidence": [{"id": f"{pid}:e1", "claim_id": f"{pid}:c1", "description": "d", "strength": 0.5}],
            "methodologies": [], "limitations": [], "future_work": [],
            "extracted_at": "2026-01-01T00:00:00Z", "extractor": "gemini:gemini-3.6-flash"}


@pytest.fixture
def world(tmp_path):
    reqs, h, g = [], {}, {}
    for i in range(1, 21):
        pid = f"openalex:W{i}"
        gf = tmp_path / f"W{i}.json"
        gf.write_text(json.dumps({"extraction": _ext(pid, ["Persistence fell 42 percent."])}))
        reqs.append({"set": "A", "key": f"A|{pid}", "paper_id": pid, "src": "abstract", "chunk": None,
                     "prompt": "Paper title: T\nAbstract: persistence fell 42 percent.", "gemini_file": gf.name,
                     "gemini_runs": False, "tokens": 100})
        h[f"A|{pid}"] = json.dumps(_ext(pid, ["Persistence fell 42 percent."]))
    for i in range(1, 21):
        k = f"B|B{i}"
        reqs.append({"set": "B", "key": k, "paper_id": f"openalex:B{i}", "src": "abstract", "text": TEXT,
                     "prompt": f"Paper title: Paper {i}\n{TEXT}", "gemini_runs": True, "tokens": 100})
        h[k] = g[k] = _answer()
    audits = ["genuine"] * 7 + ["artifact"] * 11 + ["duplicate"] * 5
    for i, a in enumerate(audits):
        k = f"C|{i}"
        reqs.append({"set": "C", "key": k, "audit": a, "prompt": "p", "gemini_runs": True, "tokens": 10})
        rel = "none" if a == "artifact" else "contradicts"
        h[k] = g[k] = json.dumps({"relationship": rel, "explanation": "x"})
    return {"plan": {"reqs": reqs}, "h": h, "g": g, "repo": tmp_path}


def test_identical_outputs_pass_every_bar(world):
    r = T.score(world["plan"], world["h"], world["g"], world["repo"])
    assert r["verdict"] == "PASS", {k: b["numbers"] for k, b in r["bars"].items() if not b["met"]}
    assert r["bars"]["6_validity_at_least_95pct"]["numbers"]["haiku"]["outputs"] == 20 + 20 + 23


def test_bar1_margin_of_3_points(world):
    h = dict(world["h"])
    h["B|B1"] = _answer(population={"value": "x", "source_sentence": "Not a sentence from this paper at all."})
    r = T.score(world["plan"], h, world["g"], world["repo"])
    assert r["bars"]["1_deterministic_errors_within_3pts"]["numbers"]["population"]["haiku"] == pytest.approx(0.05)
    assert not r["bars"]["1_deterministic_errors_within_3pts"]["met"]           # 5 points > 3


def test_bar2_invented_number(world):
    h = dict(world["h"])
    h["B|B2"] = _answer(sample_size={"value": 999, "source_sentence": S1})
    assert not T.score(world["plan"], h, world["g"], world["repo"])["bars"]["2_invented_numbers_no_higher"]["met"]


def test_bars_3_4_5_on_pairs(world):
    h = dict(world["h"])
    for i in (7, 8):                                                             # two artifacts called contradicts
        h[f"C|{i}"] = json.dumps({"relationship": "contradicts", "explanation": "x"})
    r = T.score(world["plan"], h, world["g"], world["repo"])["bars"]
    assert not r["3_verdict_accuracy_within_1"]["met"] and not r["4_false_genuine_no_higher"]["met"]
    h = dict(world["h"])
    h["C|0"] = json.dumps({"relationship": "none", "explanation": "x"})          # one genuine missed: allowed
    r = T.score(world["plan"], h, world["g"], world["repo"])["bars"]
    assert r["5_genuine_misses_within_1"]["met"] and r["3_verdict_accuracy_within_1"]["met"]
    h["C|1"] = json.dumps({"relationship": "none", "explanation": "x"})
    assert not T.score(world["plan"], h, world["g"], world["repo"])["bars"]["5_genuine_misses_within_1"]["met"]


def test_bar6_validity_and_bar7_not_reported(world):
    h = {k: ("not json" if k.startswith("A|") and k.endswith(("1", "2", "3", "4")) else v) for k, v in world["h"].items()}
    r = T.score(world["plan"], h, world["g"], world["repo"])
    assert not r["bars"]["6_validity_at_least_95pct"]["met"]
    h = dict(world["h"])
    h["B|B3"] = _answer(population={"value": "not reported", "source_sentence": "not reported"})
    assert not T.score(world["plan"], h, world["g"], world["repo"])["bars"]["7_not_reported_misuse_no_higher"]["met"]


def test_v2_randomization_rule_and_values():
    no_random = TEXT.replace("randomly assigned", "assigned")
    sd = V2.validate(_answer(design={"value": "randomized experiment", "source_sentence": S1.replace("randomly assigned", "assigned")}),
                     paper_id="p", text=no_random, source="abstract", model="m")
    assert sd.fields["design"].status == "not reported" and sd.fields["design"].note == V2.NOTE_NOT_RANDOM
    sd = V2.validate(_answer(), paper_id="p", text=TEXT, source="abstract", model="m")
    assert sd.fields["design"].value == "randomized experiment"
    assert sd.fields["result_direction"].value == "moderation or interaction"
    assert "randomized controlled trial" not in V2.DESIGNS and "not applicable" in V2.DIRECTIONS
    assert '["..."]' not in V2.PROMPT and "moderation or interaction" in V2.PROMPT


def test_build_plan_rerenders_set_b_only_and_marks_gemini_sets():
    plan1 = {"reqs": [{"set": "A", "key": "A|x", "prompt": "a", "paper_id": "x"},
                      {"set": "B", "key": "B|y", "prompt": "Paper title: Hello\nold", "text": "body", "src": "abstract", "paper_id": "y"},
                      {"set": "C", "key": "C|0", "prompt": "c"}]}
    p = T.build_plan(plan1)["reqs"]
    assert p[0]["prompt"] == "a" and not p[0]["gemini_runs"]
    assert "moderation or interaction" in p[1]["prompt"] and "Paper title: Hello" in p[1]["prompt"] and p[1]["gemini_runs"]
    assert p[2]["prompt"] == "c" and p[2]["gemini_runs"]


def test_blind_sheet_and_verdict_md(world, tmp_path):
    sheet, key = T.blind(world["plan"], world["h"], world["g"])
    assert len(sheet) == 40 and sum(k["model"] == "haiku" for k in key) == 20 and all("model" not in s for s in sheet)
    res = T.score(world["plan"], world["h"], world["g"], world["repo"])
    md = T.verdict_md(res, {"usd": 1.0, "haiku_usd": 0.2, "gemini_usd": 0.8, "errored_haiku": 0, "errored_gemini": 0})
    assert "**PASS**" in md and md.count("| met |") == 1 + 7 and "₹84.00" in md


# ---------------------------------------------------------------- dispatch: resumes, never pays twice

class _HB:
    created = 0

    def __init__(self, *a, **k):
        pass

    def _client(self):
        hb = self

        class Batches:
            def create(self, requests):
                _HB.created += 1
                hb.keys = [r["custom_id"] for r in requests]
                return type("B", (), {"id": "hb1"})()

        class Msgs:
            batches = Batches()

            def create(self, **kw):
                return type("R", (), {"usage": type("U", (), {"model_dump": lambda s: {"input_tokens": 1, "output_tokens": 1}})()})()

        return type("C", (), {"messages": Msgs()})()

    def wait(self, bid, poll_interval_s=60):
        return type("J", (), {"done": True})()

    def results_with_usage(self, job, key_of):
        return {k: (v, {"input_tokens": 10, "output_tokens": 5}) for k, v in _HB.answers.items()}


class _GB:
    submitted = 0

    def __init__(self, *a, **k):
        pass

    def submit(self, reqs, display_name):
        _GB.submitted += 1
        return "gb1"

    def wait(self, bid, poll_interval_s=60):
        return type("J", (), {"done": True, "succeeded": True})()

    def results_with_usage(self, job):
        return {k: (v, {}) for k, v in _GB.answers.items()}


def test_dispatch_pays_once_and_resumes(world, tmp_path, monkeypatch):
    from backend.app.extraction import batch_client, spend_gate
    for name in ("STATE", "RES_H", "RES_G", "SCORES", "BLIND_KEY"):
        monkeypatch.setattr(T, name, tmp_path / f"{name}.json")
    monkeypatch.setattr(T, "VERDICT_MD", tmp_path / "v.md")
    monkeypatch.setattr(T, "BLIND_MD", tmp_path / "b.md")
    monkeypatch.setattr(T, "REPO", world["repo"])
    monkeypatch.setattr(T.A, "AnthropicBatchClient", _HB)
    monkeypatch.setattr(batch_client, "GeminiBatchClient", _GB)
    monkeypatch.setattr(batch_client, "record_batch_usage", lambda res, **k: 8.4)
    monkeypatch.setattr(spend_gate, "preflight", lambda **k: {})
    monkeypatch.setattr(T.M, "guard", lambda *a, **k: {})
    rec = []
    monkeypatch.setattr(T.M, "record_batch", lambda res, **k: rec.append(k["stage"]) or 0.01)
    _HB.created = _GB.submitted = 0
    _HB.answers = world["h"]
    _GB.answers = {k: v for k, v in world["g"].items() if not k.startswith("A|")}
    proj = {"total_inr": 50.0, "haiku_usd": 0.2, "gemini_usd": 0.3, "n_gemini": 43}
    assert T.dispatch(world["plan"], proj) == 0
    assert T.dispatch(world["plan"], proj) == 0                                  # rerun: resumes
    assert _HB.created == 1 and _GB.submitted == 1
    assert rec.count("haiku_ab_t2") == 1 and rec.count("haiku_ab_t2_preflight") == 1
    assert "**PASS**" in (tmp_path / "v.md").read_text()
    st = json.loads((tmp_path / "STATE.json").read_text())
    assert st["gemini_usd"] == pytest.approx(0.1) and st["haiku_recorded"] and st["gemini_recorded"]


def test_dispatch_refuses_over_cap_before_anything(world, tmp_path, monkeypatch):
    monkeypatch.setattr(T, "STATE", tmp_path / "s.json")
    monkeypatch.setattr(T.A, "AnthropicBatchClient", _HB)
    _HB.created = 0
    with pytest.raises(SystemExit, match="cap"):
        T.dispatch(world["plan"], {"total_inr": T.CAP_INR + 1, "haiku_usd": 0.3, "gemini_usd": 1.7, "n_gemini": 80})
    assert _HB.created == 0 and not (tmp_path / "s.json").exists()
