"""Test-3 harness, hardened prompt v2 and scorer (tools/qa/test3.py) on synthetic data only; no network, no ledger."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("test3_tool", REPO / "tools" / "qa" / "test3.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

from backend.app.studydesign import hardened as H  # noqa: E402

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
    a = {f: {"value": "not reported", "source_sentence": "not reported"} for f in H.FIELDS}
    for f, (v, s) in ANS.items():
        a[f] = {"value": v, "source_sentence": s}
    a.update(over)
    return json.dumps(a)


def _ext(pid, claims):
    return {"paper_id": pid, "claims": [{"id": f"{pid}:c{i}", "paper_id": pid, "text": t, "type": "finding",
                                         "confidence": 0.9} for i, t in enumerate(claims, 1)],
            "evidence": [{"id": f"{pid}:e1", "claim_id": f"{pid}:c1", "description": "d", "strength": 0.5}],
            "methodologies": [], "limitations": [], "future_work": [],
            "extracted_at": "2026-01-01T00:00:00Z", "extractor": "gemini:gemini-3.6-flash"}


@pytest.fixture
def world(tmp_path):
    """20 papers (sets A, AG, B) + 23 pairs; candidate answers identical to the baseline's."""
    reqs, h, g, m = [], {}, {}, {}
    for i in range(1, 21):
        pid = f"openalex:W{i}"
        (tmp_path / f"W{i}.json").write_text(json.dumps({"extraction": _ext(pid, ["Persistence fell 42 percent."])}))
        base = {"paper_id": pid, "src": "fulltext" if i <= 4 else "abstract", "gemini_file": f"W{i}.json", "library": "x"}
        prompt = "Paper title: T\nAbstract: persistence fell 42 percent."
        reqs.append({**base, "set": "A", "key": f"A|{pid}|0", "prompt": prompt, "chunk": [0, 1], "tokens": 100})
        reqs.append({**base, "set": "AG", "key": f"A|{pid}", "prompt": prompt, "chunk": None, "tokens": 100})
        h[f"A|{pid}|0"] = m[f"A|{pid}"] = json.dumps(_ext(pid, ["Persistence fell 42 percent."]))
        k = f"B|{pid}|{H.PROMPT_HASH}"
        reqs.append({**base, "set": "B", "key": k, "text": TEXT, "prompt": H.render("T", TEXT, "abstract"), "tokens": 100})
        h[k] = g[k] = m[k] = _answer()
    for i, a in enumerate(["genuine"] * 7 + ["artifact"] * 11 + ["duplicate"] * 5):
        k = f"C|{i}"
        reqs.append({"set": "C", "key": k, "audit": a, "prompt": "p", "tokens": 10})
        h[k] = g[k] = m[k] = json.dumps({"relationship": "none" if a == "artifact" else "contradicts", "explanation": "x"})
    return {"plan": {"reqs": reqs}, "h": h, "g": g, "m": m, "repo": tmp_path}


# ---------------------------------------------------------------- hardened prompt v2

def test_prompt_rules_and_hash_in_keys_and_provenance():
    for rule in ("Use ONLY the paper text", "copied word for word", "Never calculate, round, convert",
                 "Never invent or infer randomization", '"experiment (randomization not stated)"',
                 "not that it is hard to find", "Study 1: ...; Study 2: ...", "No prose"):
        assert rule in H.PROMPT, rule
    assert "experiment (randomization not stated)" in H.DESIGNS and len(H.PROMPT_HASH) == 12
    sd = H.validate(_answer(), paper_id="p", text=TEXT, source="abstract", model="m")
    assert sd.prompt_hash == H.PROMPT_HASH and sd.schema_version == H.PROMPT_VERSION
    assert sd.fields["design"].value == "randomized experiment"


def test_randomized_without_random_in_text_is_rejected_and_new_category_accepted():
    text = TEXT.replace("randomly assigned", "assigned")
    s = S1.replace("randomly assigned", "assigned")
    sd = H.validate(_answer(design={"value": "randomized experiment", "source_sentence": s}), paper_id="p", text=text,
                    source="abstract", model="m")
    assert sd.fields["design"].status != "reported" and sd.fields["design"].note == H.NOTE_NOT_RANDOM
    sd = H.validate(_answer(design={"value": "experiment (randomization not stated)", "source_sentence": s}),
                    paper_id="p", text=text, source="abstract", model="m")
    assert sd.fields["design"].value == "experiment (randomization not stated)"


def test_multi_sentence_quotes_each_must_be_verbatim():
    two = S1 + " || Participants completed a Stroop task as the manipulation."
    sd = H.validate(_answer(population={"value": "students", "source_sentence": two}), paper_id="p", text=TEXT,
                    source="abstract", model="m")
    assert sd.fields["population"].status == "reported" and sd.fields["population"].source_sentence == two
    bad = S1 + " || A sentence that is not in the paper."
    sd = H.validate(_answer(population={"value": "students", "source_sentence": bad}), paper_id="p", text=TEXT,
                    source="abstract", model="m")
    assert sd.fields["population"].status != "reported"
    assert H.quoted(two, TEXT) and not H.quoted(bad, TEXT)


# ---------------------------------------------------------------- sample

def test_sample_is_held_out_needs_text_and_gemini_36_and_spreads(monkeypatch):
    monkeypatch.setattr(T, "N_PAPERS", 8)
    monkeypatch.setattr(T, "N_FULLTEXT", 2)
    plan1 = {"reqs": [{"set": "A", "paper_id": "openalex:W1"}, {"set": "C", "prompt": "claim from W2 vs W3"}]}

    def library(slug):
        i = T.LIBS.index(slug)
        es = [{"wid": f"W{i}{j}", "abstract": "text", "input_source": "fulltext" if j < 2 else "abstract_only"}
              for j in range(6)]
        if i == 0:
            es += [{"wid": w, "abstract": "text", "input_source": "abstract_only"} for w in ("W1", "W2", "W3")]
            es += [{"wid": "W0no", "abstract": "", "input_source": "abstract_only"},
                   {"wid": "W0old", "abstract": "t", "input_source": "abstract_only"}]
        return None, es, None

    def stored(wid, src):
        model = "gemini-2.5-flash" if wid == "W0old" else T.GEMINI
        return {"prov": "gemini", "model": model, "src": "fulltext" if src == "fulltext" else "abstract", "hash": "h"}, {"x": 1}

    src_of = lambda e: "abstract" if e["wid"] == "W40" else ("fulltext" if e["input_source"] == "fulltext" else "abstract")  # noqa: E731
    ch = T.pick_sample(plan1, library=library, stored=stored, source_of=src_of)
    wids = {e["wid"] for e in ch}
    assert len(ch) == 8 and sum(e["_src"] == "fulltext" for e in ch) == 2
    assert not wids & {"W1", "W2", "W3", "W0no", "W0old", "W40"}             # W40: full text missing locally
    assert len({e["_slug"] for e in ch}) == 5                                   # round-robin across libraries


def test_arm_requests_gemini_reads_whole_papers_baseline_skips_extraction(world):
    p = world["plan"]
    assert {r["set"] for r in T.arm_reqs(p, "haiku_medium")} == {"A", "B", "C"}
    assert {r["set"] for r in T.arm_reqs(p, "gemini_minimal")} == {"AG", "B", "C"}
    assert {r["set"] for r in T.arm_reqs(p, "baseline")} == {"B", "C"}


# ---------------------------------------------------------------- scoring, winner, cost

def test_identical_candidates_pass_and_haiku_wins(world):
    for arm, raw in (("haiku_medium", world["h"]), ("gemini_minimal", world["m"])):
        r = T.score_candidate(world["plan"], arm, raw, world["g"], world["repo"])
        assert r["verdict"] == "PASS", {k: b["numbers"] for k, b in r["bars"].items() if not b["met"]}
    assert T.winner({"haiku_medium": {"verdict": "PASS"}, "gemini_minimal": {"verdict": "PASS"}})[0] == "haiku_medium"
    assert T.winner({"haiku_medium": {"verdict": "FAIL"}, "gemini_minimal": {"verdict": "PASS"}})[0] == "gemini_minimal"
    assert T.winner({"haiku_medium": {"verdict": "FAIL"}, "gemini_minimal": {"verdict": "FAIL"}})[0] == "baseline"
    assert T.winner({"haiku_medium": {"verdict": "FAIL"}})[0] == "baseline"


def test_candidate_error_fails_bar1(world):
    h = dict(world["h"])
    for i in (1, 2):
        h[f"B|openalex:W{i}|{H.PROMPT_HASH}"] = _answer(population={"value": "x", "source_sentence": "Not in this paper."})
    r = T.score_candidate(world["plan"], "haiku_medium", h, world["g"], world["repo"])
    assert r["verdict"] == "FAIL" and not r["bars"]["1_deterministic_errors_within_3pts"]["met"]


def test_cap_refusal_rules():
    proj = {"haiku_medium": 0.25, "baseline": 1.7, "gemini_minimal": 2.4}           # USD padded; FX 84
    st = {"spent_inr": 0.0, "gemini_spent_inr": 0.0}
    assert T.cap_refusal(st, ["haiku_medium", "baseline"], proj, 200, 150, 244) is None
    assert "Gemini share" in T.cap_refusal(st, ["haiku_medium", "baseline"], proj, 200, 140, 244)
    assert "Gemini balance" in T.cap_refusal(st, ["haiku_medium", "baseline"], proj, 200, 150, 100)
    assert "test cap" in T.cap_refusal({"spent_inr": 50.0}, ["haiku_medium", "baseline"], proj, 200, 150, 244)
    assert "Gemini share" in T.cap_refusal({"spent_inr": 170.0, "gemini_spent_inr": 143.0}, ["gemini_minimal"], proj, 400, 150, 244)


def test_per_paper_and_5000_projection(world):
    use = {r["key"]: {"input_tokens": 1000, "output_tokens": 500} for r in world["plan"]["reqs"] if r["set"] in "AB"}
    pp = T.per_paper(world["plan"], "haiku_medium", use)
    assert pp["extraction"]["abstract"]["papers"] == 16 and pp["extraction"]["fulltext"]["in"] == 1000
    c = T.cost_5000(pp["extraction"])
    assert c["standard_usd"] == pytest.approx(T.NEW_PAPERS * pp["extraction"]["abstract"]["usd"] * T.PAD)
    guse = {r["key"]: {"promptTokenCount": 2000, "candidatesTokenCount": 300, "thoughtsTokenCount": 700}
            for r in world["plan"]["reqs"] if r["set"] == "AG"}
    gp = T.per_paper(world["plan"], "gemini_minimal", guse)["extraction"]
    assert gp["abstract"]["out"] == 1000
    ft_heavy = {"abstract": {"usd": 1.0}, "fulltext": {"usd": 3.0}}
    c = T.cost_5000(ft_heavy)
    assert c["contested_only_usd"] < c["standard_usd"]


# ---------------------------------------------------------------- dispatch: staged, capped, resumes, never pays twice

class _HB:
    created = 0
    answers: dict = {}
    params: list = []

    def __init__(self, *a, **k):
        pass

    def _client(self):
        class Batches:
            def create(self, requests):
                _HB.created += 1
                _HB.params = [r["params"] for r in requests]
                return type("B", (), {"id": "hb1"})()

        return type("C", (), {"messages": type("M", (), {"batches": Batches()})()})()

    def wait(self, bid, poll_interval_s=60):
        return type("J", (), {"done": True})()

    def results_with_usage(self, job, key_of):
        return {k: (v, {"input_tokens": 1000, "output_tokens": 400}) for k, v in _HB.answers.items()}


class _GB:
    submitted: list = []
    answers: dict = {}

    def __init__(self, *a, **k):
        pass

    def submit(self, reqs, display_name, thinking_level=None, max_output_tokens=None):
        _GB.submitted.append((display_name, thinking_level, max_output_tokens, set(reqs)))
        return display_name

    def wait(self, bid, poll_interval_s=60):
        return type("J", (), {"done": True, "succeeded": True, "bid": bid})()

    def results_with_usage(self, job):
        return {k: (v, {"promptTokenCount": 2000, "candidatesTokenCount": 500, "thoughtsTokenCount": 500})
                for k, v in _GB.answers[job.bid].items()}


@pytest.fixture
def fakes(world, tmp_path, monkeypatch):
    from backend.app.extraction import batch_client, spend_gate
    monkeypatch.setattr(T, "OUT", tmp_path / "out")
    monkeypatch.setattr(T, "STATE", tmp_path / "out" / "state.json")
    monkeypatch.setattr(T, "SCORES", tmp_path / "out" / "scores.json")
    monkeypatch.setattr(T, "VERDICT_MD", tmp_path / "v.md")
    monkeypatch.setattr(T, "REPO", world["repo"])
    monkeypatch.setattr(T, "gemini_left_inr", lambda: 244.0)
    monkeypatch.setattr(T.A, "AnthropicBatchClient", _HB)
    monkeypatch.setattr(T.A, "preflight_formats", lambda client, sch: {k: (None, {"input_tokens": 5}) for k in sch})
    monkeypatch.setattr(batch_client, "GeminiBatchClient", _GB)
    monkeypatch.setattr(batch_client, "record_batch_usage", lambda res, **k: 50.0)
    pre = []
    monkeypatch.setattr(spend_gate, "preflight", lambda **k: pre.append(k["stage"]) or {})
    monkeypatch.setattr(T.M, "guard", lambda *a, **k: {})
    rec = []
    monkeypatch.setattr(T.M, "record_batch", lambda res, **k: rec.append(k["stage"]) or 0.1)
    _HB.created, _GB.submitted = 0, []
    _HB.answers = world["h"]
    plan = world["plan"]
    _GB.answers = {"test3-baseline": {r["key"]: world["g"][r["key"]] for r in T.arm_reqs(plan, "baseline")},
                   "test3-gemini_minimal": {r["key"]: world["m"][r["key"]] for r in T.arm_reqs(plan, "gemini_minimal")}}
    return {"rec": rec, "pre": pre, "proj": {"haiku_medium": 0.25, "baseline": 1.7, "gemini_minimal": 2.4}}


def test_haiku_pass_skips_cost_saver_and_rerun_pays_nothing(world, fakes, tmp_path):
    assert T.dispatch(world["plan"], fakes["proj"]) == 0
    assert T.dispatch(world["plan"], fakes["proj"]) == 0                         # rerun resumes
    assert _HB.created == 1 and [s[0] for s in _GB.submitted] == ["test3-baseline"]
    assert fakes["rec"].count("test3_haiku_medium") == 1 and fakes["rec"].count("test3_preflight") == 1
    assert all(p["output_config"]["effort"] == "medium" for p in _HB.params)
    assert _GB.submitted[0][1] is None and _GB.submitted[0][2] == T.MAX_OUT       # baseline: default thinking, capped
    md = (tmp_path / "v.md").read_text()
    assert "WINNER: **haiku_medium**" in md and "gemini_minimal: not run" in md and md.count("| met |") == 1 + 7


def test_haiku_fail_runs_cost_saver_when_it_fits(world, fakes, tmp_path):
    bad = dict(world["h"])
    for i in (1, 2):
        bad[f"B|openalex:W{i}|{H.PROMPT_HASH}"] = _answer(population={"value": "x", "source_sentence": "Not in this paper."})
    _HB.answers = bad
    assert T.dispatch(world["plan"], fakes["proj"], cap_total=400, cap_gemini=300) == 0
    assert [s[0] for s in _GB.submitted] == ["test3-baseline", "test3-gemini_minimal"]
    assert _GB.submitted[1][1] == "minimal" and "A|openalex:W1" in _GB.submitted[1][3]
    assert "WINNER: **gemini_minimal**" in (tmp_path / "v.md").read_text()
    T.dispatch(world["plan"], fakes["proj"], cap_total=400, cap_gemini=300)
    assert len(_GB.submitted) == 2


def test_haiku_fail_refuses_cost_saver_over_gemini_share(world, fakes, tmp_path):
    bad = dict(world["h"])
    bad[f"B|openalex:W1|{H.PROMPT_HASH}"] = _answer(population={"value": "x", "source_sentence": "Not in this paper."})
    _HB.answers = bad
    assert T.dispatch(world["plan"], fakes["proj"]) == 0                         # Gemini spent 50 + 201.6 > 150
    assert [s[0] for s in _GB.submitted] == ["test3-baseline"]
    md = (tmp_path / "v.md").read_text()
    assert "WINNER: **baseline**" in md and "REFUSED" in md


def test_refuses_before_anything_over_cap_or_on_preflight_refusal(world, fakes, monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match="REFUSED"):
        T.dispatch(world["plan"], {**fakes["proj"], "baseline": 1.9})           # ₹159.6 Gemini > ₹150
    assert _HB.created == 0 and not _GB.submitted and not T.STATE.exists()
    monkeypatch.setattr(T.A, "preflight_formats", lambda client, sch: {"A": ("grammar too large", None), "B": (None, None), "C": (None, None)})
    with pytest.raises(SystemExit, match="pre-flight REFUSED"):
        T.dispatch(world["plan"], fakes["proj"])
    assert _HB.created == 0 and not _GB.submitted


def test_pay_refuses_if_sample_differs_from_committed(world):
    rec = T.sample_record(world["plan"])
    assert len(rec) == 20 and rec[0]["paper_id"] == "openalex:W1"
    T.check_sample(world["plan"], rec)
    with pytest.raises(SystemExit, match="sample differs"):
        T.check_sample(world["plan"], rec[1:])
