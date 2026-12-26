"""Test 4's harness and scorer (tools/qa/test4.py), and the two prepared jobs, on synthetic data. No network, no real ledger."""
from __future__ import annotations

import importlib.util
import json
import socket
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


def _tool(name, path):
    s = importlib.util.spec_from_file_location(name, REPO / path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


F = _tool("test3_fixtures_for_test4", "backend/tests/qa/test_test3.py")
J = _tool("tokenpass_jobs_tool", "tools/qa/tokenpass_jobs.py")
T = J.T4
TP = T.TP
H = T.H
DS = "deepseek/deepseek-v4.1-flash"
SHOWN = ["The first text says willpower ran out in every group.", "The second text says willpower did not run out at all."]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a test tried to open a real connection")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def _pair(rel, a=SHOWN[0], b=SHOWN[1]):
    return json.dumps({"relationship": rel, "quote_a": a, "quote_b": b, "explanation": "x"})


@pytest.fixture
def world(tmp_path):
    """Test 3's 20 papers and 23 pairs, 20 new papers, set D. The candidate's answers are as good as both stored extractors'."""
    w = F.world.__wrapped__(tmp_path) if hasattr(F.world, "__wrapped__") else F.world.__pytest_wrapped__.obj(tmp_path)
    old = [r for r in w["plan"]["reqs"] if r["set"] in "ABC"]
    raw, new = dict(w["h"]), []
    for r in old:
        if r["set"] in "AB":
            n = {**r, "paper_id": r["paper_id"].replace("W", "W9"), "key": r["key"].replace("openalex:W", "openalex:W9")}
            raw[n["key"]] = raw[r["key"]].replace("openalex:W", "openalex:W9")
            if r["set"] == "A":
                f = tmp_path / f"new_{r['gemini_file']}"
                f.write_text((tmp_path / r["gemini_file"]).read_text().replace("openalex:W", "openalex:W9"))
            new.append({**n, "gemini_file": f"new_{r['gemini_file']}"})
    pairs = [{"set": "D", "key": f"D|{r['key'][2:]}|h", "audit": r["audit"], "prompt": "d", "tokens": 10, "shown": SHOWN, "wids": []}
             for r in old if r["set"] == "C"]
    for p in pairs:
        raw[p["key"]] = _pair("none" if p["audit"] == "artifact" else "contradicts")
    return {"plan": {"reqs3": old, "new": new, "pairs": pairs}, "raw": raw, "g": w["g"], "h": w["h"], "repo": tmp_path}


def _score(w, raw=None, h=None):
    return T.score(w["plan"], raw or w["raw"], w["g"], h or w["h"], w["repo"])


# ---------------------------------------------------------------- scoring

def test_equal_candidate_passes_everything(world):
    r = _score(world)
    assert r["verdict"] == "PASS", (r["1_vs_gemini"], r["2_vs_current_extractor"], r["3_new_papers"])
    assert r["allowed"] == {"fulltext_reread": True, "second_read": True}


def test_compare_agrees_with_test_3s_own_scorer(world):
    """Score 2 re-applies Test 3's bars to another baseline: with Test 3's baseline it must give Test 3's answers."""
    plan = {"reqs": world["plan"]["reqs3"]}
    bad = json.dumps({"relationship": "contradicts", "explanation": "x"})
    cases = [{}, {f"B|openalex:W{i}|{H.PROMPT_HASH}": F._answer(population={"value": "x", "source_sentence": "Not here."}) for i in (1, 2)},
             {"C|8": bad}, {f"C|{i}": json.dumps({"relationship": "none", "explanation": "x"}) for i in range(3)},
             {f"A|openalex:W{i}|0": "broken" for i in range(1, 8)},
             {"A|openalex:W1|0": json.dumps(F._ext("openalex:W1", ["Persistence fell 57 percent."]))}]
    seen = set()
    for over in cases:
        res = T.T2.score(plan, {**world["h"], **over}, world["g"], world["repo"], schema=H)
        mine = T.compare(T.numbers(res, "haiku"), T.numbers(res, "gemini"))
        assert list(mine.values()) == [b["met"] for b in res["bars"].values()]
        seen |= {k for k, v in mine.items() if not v}
    assert len(seen) >= 5                                    # the cases really exercise the bars


@pytest.mark.skipif(not (T.T3.PLAN.exists()), reason="data/qa/test3/plan.json is git-ignored (paper text) and not on this machine")
def test_score_1_reproduces_the_published_test_3_verdict():
    plan = {"reqs3": [r for r in json.loads(T.T3.PLAN.read_text())["reqs"] if r["set"] in "ABC"]}
    res = T.T2.score({"reqs": plan["reqs3"]}, T.T3._load("haiku_medium")[0], T.T3._load("baseline")[0], REPO, schema=H)
    published = json.loads((REPO / "data/qa/test3/scores.json").read_text())["results"]["haiku_medium"]["bars"]
    assert {k: b["met"] for k, b in res["bars"].items()} == {k: b["met"] for k, b in published.items()}


def test_worse_on_the_new_papers_fails_even_when_test_3_is_perfect(world):
    raw = {**world["raw"], "A|openalex:W91|0": json.dumps(F._ext("openalex:W91", ["Persistence fell 57 percent."]))}
    r = _score(world, raw)
    assert all(r["1_vs_gemini"].values()) and not r["3_new_papers"]["3a_claims_no_more_invented_numbers_and_valid"]
    assert r["verdict"] == "FAIL" and r["allowed"] == {"fulltext_reread": False, "second_read": False}


def test_worse_than_the_current_extractor_fails(world):
    """Gemini's stored pair answers get worse, the current extractor's stay right: beating Gemini alone is not enough."""
    g = {**world["g"], **{f"C|{i}": json.dumps({"relationship": "contradicts", "explanation": "x"}) for i in range(7, 18)}}
    raw = {**world["raw"], **{k: v for k, v in g.items() if k.startswith("C|")}}
    r = T.score(world["plan"], raw, g, world["h"], world["repo"])
    assert all(r["1_vs_gemini"].values()) and not r["2_vs_current_extractor"]["4_false_genuine"] and r["verdict"] == "FAIL"


def test_missing_answers_are_errors_never_skipped(world):
    raw = {k: v for k, v in world["raw"].items() if not k.startswith("B|openalex:W9")}
    assert not _score(world, raw)["3_new_papers"]["3e_study_design_valid_95pct"]


def test_second_read_needs_real_quotes_and_the_better_extractors_accuracy(world):
    assert T.parse_pair(_pair("contradicts"), SHOWN)
    assert T.parse_pair(_pair("contradicts", b="A sentence that is nowhere in it."), SHOWN) is None
    assert T.parse_pair(_pair("contradicts", b="not in the text shown"), SHOWN) is None      # a disagreement needs both
    assert T.parse_pair(_pair("none", b="Not in the text shown."), SHOWN)
    assert T.parse_pair(_pair("maybe"), SHOWN) is None and T.parse_pair("[]", SHOWN) is None and T.parse_pair(None, SHOWN) is None
    raw = {**world["raw"], **{p["key"]: _pair("contradicts", a="made up words in a row") for p in world["plan"]["pairs"][:2]}}
    r = _score(world, raw)
    assert r["verdict"] == "PASS" and r["allowed"] == {"fulltext_reread": True, "second_read": False}


def test_winner_is_the_cheapest_that_passes():
    p, f = {"verdict": "PASS"}, {"verdict": "FAIL"}
    assert T.winner(dict.fromkeys(T.CANDIDATES, p)) == DS
    assert T.winner({DS: f, "zai/glm-5.4": p}) == "zai/glm-5.4" and T.winner({DS: f}) is None
    plan = {"reqs3": [], "new": [{"set": "A", "src": "fulltext", "key": "k", "tokens": 30_000}], "pairs": []}
    cost = [T.project(plan, m, "token-pass")["share"] for m in T.CANDIDATES]
    assert cost == sorted(cost)


# ---------------------------------------------------------------- the committed sample

def test_committed_sample_is_held_out_and_holds_no_paper_text():
    s = json.loads(T.SAMPLE.read_text())
    sample3 = json.loads(T.T3.SAMPLE.read_text())
    ids = [p["paper_id"].split(":")[-1] for p in s["papers"]]
    assert len(set(ids)) == 55 and sum(p["src"] == "fulltext" for p in s["papers"]) == 16
    assert not set(ids) & {r["paper_id"].split(":")[-1] for r in sample3}
    assert s["study_design_prompt"] == H.PROMPT_HASH == "3547fe1dcdba" and s["pair_prompt"] == T.PAIR_HASH and s["seed"] == T.SEED
    assert set(s) == {"seed", "prompts_sha256", "requests", "study_design_prompt", "pair_prompt", "papers"}
    assert set(s["papers"][0]) == {"paper_id", "library", "src", "gemini_file"}
    for p in s["papers"]:                                    # each has Gemini's stored extraction to compare with
        g = json.loads((REPO / p["gemini_file"]).read_text())
        g = g.get("extraction", g)                           # two storage shapes, read as the scorer reads them
        assert g["paper_id"] == p["paper_id"] and g["extractor"].endswith("gemini-3.6-flash")


@pytest.mark.skipif(not T.T2.PLAN1.exists(), reason="data/qa/haiku/ab_plan.json is git-ignored (paper text) and not on this machine")
def test_no_new_paper_was_used_in_tests_1_to_3():
    used = T.used_before(json.loads(T.T2.PLAN1.read_text()), json.loads(T.T3.SAMPLE.read_text()))
    assert not used & {p["paper_id"].split(":")[-1] for p in json.loads(T.SAMPLE.read_text())["papers"]}


def test_growing_libraries_do_not_change_the_sample():
    papers = [{"paper_id": "openalex:W1", "library": "x", "src": "abstract", "gemini_file": "f"}]
    lib = lambda s: (None, [{"wid": "W0"}, {"wid": "W1", "abstract": "t"}], None)  # noqa: E731
    got = T.committed_sample(papers, library=lib, stored=lambda w, s: ({"m": 1}, {}))
    assert [(e["wid"], e["_src"], e["_slug"]) for e in got] == [("W1", "abstract", "x")]
    with pytest.raises(SystemExit, match="REFUSED"):
        T.committed_sample(papers, library=lambda s: (None, [], None), stored=lambda w, s: ({}, {}))


def test_a_changed_prompt_is_refused(world):
    rec = T.record(world["plan"])
    T.check_record(world["plan"], rec)
    world["plan"]["new"][3]["prompt"] += " "
    with pytest.raises(SystemExit, match="REFUSED"):
        T.check_record(world["plan"], rec)


# ---------------------------------------------------------------- the run, with a fake client

class Fake:
    def __init__(self, raw, stop_after=None, reject=(), silent=(), snapshot="s1"):
        self.raw, self.left, self.reject, self.silent, self.snapshot, self.asked = raw, stop_after, set(reject), set(silent), snapshot, []

    def ask(self, prompt, *, key, max_tokens):
        if self.left is not None and len(self.asked) >= self.left:
            raise TP.TokenPassStop("HTTP 429: used up")
        self.asked.append(key)
        if key in self.reject:
            raise TP.TokenPassRejected("HTTP 400: no")
        if key in self.silent:
            raise TP.TokenPassNoAnswer("no answer after 3 tries (ReadTimeout)")
        return TP.Answer(text=self.raw[key], usage={"prompt_tokens": 1}, model=DS, finish_reason="stop",
                         served={"provider": "token-pass", "model": DS, "snapshot": self.snapshot})


@pytest.fixture
def out(tmp_path, monkeypatch):
    for k, v in {"OUT": tmp_path / "o", "SCORES": tmp_path / "o" / "s.json", "VERDICT_MD": tmp_path / "o" / "v.md"}.items():
        monkeypatch.setattr(T, k, v)


def test_stop_saves_progress_and_a_rerun_asks_only_the_rest(world, out):
    n = len(T.requests(world["plan"]))
    a = Fake(world["raw"], stop_after=5)
    assert "429" in T.run_model(world["plan"], DS, a, workers=1) and len(T.load(DS)) == 5
    s = T.write_scores(world["plan"], world["repo"])
    assert s["winner"] is None and s["results"] == {} and s["unfinished"][DS] == n - 5       # never scored half way
    b = Fake(world["raw"])
    assert T.run_model(world["plan"], DS, b, workers=3) is None
    assert not set(a.asked) & set(b.asked) and len(a.asked) + len(b.asked) == n
    c = Fake(world["raw"])
    assert T.run_model(world["plan"], DS, c) is None and c.asked == []


def test_first_request_goes_alone(world, out):
    f = Fake(world["raw"], stop_after=0)
    assert T.run_model(world["plan"], DS, f) and T.answered(DS) == set()


def test_one_rejected_request_is_an_invalid_answer_but_a_run_of_them_is_our_fault(world, out):
    keys = [r["key"] for r in T.requests(world["plan"])]
    assert T.run_model(world["plan"], DS, Fake(world["raw"], reject=[keys[1], keys[-1]]), workers=1) is None
    assert T.answered(DS) == set(keys) and set(keys) - set(T.load(DS)) == {keys[1], keys[-1]}
    m = "zai/glm-5.4"
    assert "in a row" in T.run_model(world["plan"], m, Fake(world["raw"], reject=keys), workers=1)
    assert T.answered(m) == set()                            # nothing held against the model


def test_no_answer_in_three_separate_sittings_counts_as_invalid(world, out):
    keys = [r["key"] for r in T.requests(world["plan"])]
    bad = keys[2]
    for n, at in enumerate((0, 10, 4000, 9000)):             # the second is too soon after the first to count
        left = T.run_model(world["plan"], DS, Fake(world["raw"], silent=[bad]), workers=1, now=lambda at=at: at)
        assert (left is None) == (n == 3), (n, left)
    assert T.answered(DS) == set(keys) and bad not in T.load(DS)
    m = "zai/glm-5.4"                                        # an outage is not held against the model
    assert "in a row" in T.run_model(world["plan"], m, Fake(world["raw"], silent=keys), workers=1) and T.rows(m) == []


def test_a_name_that_moves_to_another_snapshot_mid_test_does_not_pass(world, out, monkeypatch):
    monkeypatch.setattr(T.T3, "_load", lambda arm: (world["g"] if arm == "baseline" else world["h"], {}))
    T.run_model(world["plan"], DS, Fake(world["raw"], stop_after=9), workers=1)
    T.run_model(world["plan"], DS, Fake(world["raw"]), workers=1)
    assert T.write_scores(world["plan"], world["repo"])["results"][DS]["verdict"] == "PASS"
    T.res_path(DS).unlink()
    T.run_model(world["plan"], DS, Fake(world["raw"], stop_after=9), workers=1)
    T.run_model(world["plan"], DS, Fake(world["raw"], snapshot="s2"), workers=1)
    r = T.write_scores(world["plan"], world["repo"])["results"][DS]
    assert r["verdict"] == "MIXED" and not any(r["allowed"].values())


def test_an_answer_in_the_prompts_own_shape_is_accepted_plain_or_fenced(world, out):
    """The candidates get no enforced schema: what the production prompt literally asks for must parse, or all would fail on form."""
    from backend.app.corpus.run_batch_corpus import V11
    assert "Do NOT emit `extractor` or `extracted_at`" in V11.body                # so the answer below leaves them out
    pid = "openalex:W1"
    a = {"paper_id": pid,
         "claims": [{"id": f"{pid}:c1", "paper_id": pid, "text": "Persistence fell 42 percent.", "type": "finding", "confidence": 0.9}],
         "evidence": [{"id": f"{pid}:e1", "claim_id": f"{pid}:c1", "description": "d", "strength": 0.5}],
         "methodologies": [{"id": f"{pid}:m1", "paper_id": pid, "name": "n", "description": "d", "datasets": [], "conditions": []}],
         "limitations": [{"id": f"{pid}:l1", "paper_id": pid, "text": "t", "normalized_category": "sample-size", "source_scope": "this_work"}],
         "future_work": [{"id": f"{pid}:f1", "paper_id": pid, "text": "t", "addressed_by": None}]}
    fence = lambda t: f"```json\n{t}\n```"  # noqa: E731
    rs = [r for r in world["plan"]["reqs3"] if r["set"] == "A" and r["paper_id"] == pid]
    for t in (json.dumps(a), json.dumps(a, indent=2), fence(json.dumps(a, indent=2))):
        assert T.S1.haiku_extraction(rs, {rs[0]["key"]: T.unfence(t)}), t
    assert T.unfence("x ```json\n{}\n```") == "x ```json\n{}\n```"            # only a fence around the whole answer
    T.run_model(world["plan"], DS, Fake({k: fence(v) for k, v in world["raw"].items()}))
    r = _score(world, T.load(DS))
    assert r["verdict"] == "PASS" and r["allowed"]["second_read"]


@pytest.mark.parametrize("arg", ["--g", "--s", "--sc"])
def test_options_cannot_be_abbreviated(monkeypatch, arg):
    monkeypatch.setattr(sys, "argv", ["test4.py", arg])
    monkeypatch.setattr(T, "build_plan", lambda: pytest.fail("ran"))
    with pytest.raises(SystemExit) as e:
        T.main()
    assert e.value.code == 2


def test_go_is_refused_without_the_owners_words(monkeypatch):
    """The code's own refusal: no hook involved, and outside pytest's and CI's own refusals. No key is read, nothing is planned."""
    for k in ("PYTEST_CURRENT_TEST", "CI", "GITHUB_ACTIONS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(TP, "_key", lambda: pytest.fail("read the key before the go"))
    monkeypatch.setattr(TP, "config", lambda: {"go": {"test4": None}})
    monkeypatch.setattr(sys, "argv", ["test4.py", "--go"])
    monkeypatch.setattr(T, "build_plan", lambda: pytest.fail("the go comes first"))
    with pytest.raises(TP.TokenPassRefused, match="no owner go"):
        T.main()


# ---------------------------------------------------------------- the two prepared jobs

def test_prepared_lists_match_the_re_check_and_are_in_order():
    p = json.loads((J.OUT / "second_read.json").read_text())["pairs"]
    tiers = [x["tier"] for x in p]
    assert tiers == [J.TIERS[0]] * 37 + [J.TIERS[1]] * 152
    for t in J.TIERS[:2]:
        s = [x["strength"] for x in p if x["tier"] == t]
        assert s == sorted(s, reverse=True)
    r = json.loads((J.OUT / "fulltext_reread.json").read_text())["papers"]
    assert len({x["wid"] for x in r}) == len(r) and [J.TIERS.index(x["tier"]) for x in r] == sorted(J.TIERS.index(x["tier"]) for x in r)


def test_strength_is_the_projects_own_formula():
    row = {"slug": "s", "wids": ["W1", "W2"], "claims": ["c1", "c2"], "similarity": 0.8}
    assert J.strength([row], set(), {"W1", "W2"})["s"] == pytest.approx(0.5 * 0.8 + 0.4 + 0.1)
    assert J.strength([row], {("W1", "W2")}, {"W1"})["s"] == pytest.approx(0.5 * 0.8)


def test_jobs_have_no_way_to_send_anything():
    src = (REPO / "tools/qa/tokenpass_jobs.py").read_text()
    assert "TokenPassClient" not in src and ".ask(" not in src and "add_argument" not in src
