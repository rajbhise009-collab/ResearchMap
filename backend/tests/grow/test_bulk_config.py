"""Locks the 5,000-paper bulk-grow config (owner decision 2026-12-20) and tests the validation gate, prompt v3,
supply allocation, the contested-only full-text mode and the separate study-design stage. Fully offline."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "grow"))
import bulk_grow as B  # noqa: E402

_s = importlib.util.spec_from_file_location("bulk_studydesign", REPO / "tools" / "grow" / "bulk_studydesign.py")
SDS = importlib.util.module_from_spec(_s)
_s.loader.exec_module(SDS)

from backend.app.quality import gate as G  # noqa: E402
from backend.app.studydesign import hardened as H  # noqa: E402
from backend.app.studydesign import v3  # noqa: E402

CFG = json.loads((REPO / "config" / "bulk_grow.json").read_text())


def test_config_is_locked():
    assert (CFG["provider"], CFG["model"], CFG["effort"], CFG["fallback_provider"]) == ("haiku", "claude-haiku-5-5", "medium", "gemini")
    assert CFG["gate"] is True and CFG["mode"] == "abstract_except_contested" and CFG["studydesign_prompt"] == v3.PROMPT_VERSION
    assert (CFG["target_total"], CFG["extraction_cap_inr"], CFG["new_min_papers"]) == (5000, 600, 300)
    assert CFG["frozen"] == ["llm-calibration"] and "llm-calibration" not in CFG["deepen"] + list(CFG["new_libraries"])
    assert set(CFG["deepen"]) == {"diet-and-mortality", "ego-depletion", "social-media-teen-mental-health",
                                  "nudge-effectiveness", "ml-fairness"}
    assert set(CFG["new_libraries"]) == {"stereotype-threat", "growth-mindset", "moderate-drinking-health",
                                         "ultra-processed-foods-health", "remote-work-productivity"}
    for s in ("moderate-drinking-health", "ultra-processed-foods-health"):            # health notes + distress handling
        lib = CFG["new_libraries"][s]
        assert lib["health"] is True and "not" in lib["not_advice_note"] and "support service" in lib["not_advice_note"]
    assert CFG["labels"] == {"verification": "Machine-generated", "review": "Pending review", "feature_new_disagreements": False}
    assert B.CFG == CFG and SDS.CFG == CFG


def test_haiku_batch_requests_use_medium_effort():
    from backend.app.extraction import anthropic_client as A
    seen = []

    class Sdk:
        class messages:
            class batches:
                @staticmethod
                def create(requests):
                    seen.extend(requests)
                    return type("B", (), {"id": "b1"})()

    c = A.AnthropicBatchClient(schema=None, sdk=Sdk, effort=CFG["effort"])
    c.submit({"k": "prompt"}, display_name="t")
    assert seen[0]["params"]["output_config"]["effort"] == "medium"


# ---------------------------------------------------------------- the validation gate

TEXT = ("We ran-\ndomly assigned 1,204 adults to two groups.\nM E T H O D S follow below.  Follow-up lasted 12 months. "
        "Participants were recruited online.")


def test_normalise_whitespace_hyphenation_letter_spacing():
    assert G.quoted("We randomly assigned 1,204 adults to two groups.", TEXT)
    assert G.quoted("METHODS follow below.", TEXT)
    assert G.quoted("Follow-up   lasted 12\nmonths.", TEXT) and G.quoted("Followup lasted 12 months.", TEXT)
    assert not G.quoted("We assigned 1,204 children.", TEXT)
    assert G.numbers("1,204 adults, 12.5%") == {"1204", "12.5"}


def test_gate_fields_withholds_and_marks_not_verified():
    q = "We randomly assigned 1,204 adults to two groups."
    fields = {"sample_size": {"value": 1204, "source_sentence": q, "status": "reported"},
              "population": {"value": "1,300 adults", "source_sentence": q, "status": "reported"},
              "follow_up": {"value": "12 months", "source_sentence": "Follow-up lasted 12 months.", "status": "reported"},
              "measurement": {"value": "survey", "source_sentence": "Not in the paper.", "status": "reported"},
              "design": {"value": "randomized experiment", "source_sentence": q, "status": "reported"},
              "datasets": {"value": [], "source_sentence": "not reported", "status": "not reported"}}
    out, w = G.gate_fields(fields, TEXT, paper_id="p", designs=v3.DESIGNS, directions=v3.DIRECTIONS)
    assert out["sample_size"]["status"] == out["follow_up"]["status"] == out["design"]["status"] == "reported"
    assert out["population"]["status"] == out["measurement"]["status"] == G.NOT_VERIFIED
    assert out["population"]["value"] is None and out["datasets"]["status"] == "not reported"
    assert {x["field"]: x["reason"] for x in w} == {"population": "a number in the value is not in its quote",
                                                    "measurement": "quote not in the paper text"}
    bad, w2 = G.gate_fields({"design": {"value": "randomized experiment", "source_sentence": "Participants were recruited online.",
                                        "status": "reported"}}, "Participants were recruited online.", paper_id="p",
                            designs=v3.DESIGNS)
    assert bad["design"]["status"] == G.NOT_VERIFIED and "randomization" in w2[0]["reason"]


def test_gate_claims_withholds_invented_numbers_with_evidence_and_logs(tmp_path):
    ext = {"paper_id": "p", "claims": [{"id": "c1", "text": "Assigned 1204 adults."}, {"id": "c2", "text": "Effect was 0.42."},
                                       {"id": "c3", "text": "Recruited online."}],
           "evidence": [{"id": "e1", "claim_id": "c1"}, {"id": "e2", "claim_id": "c2"}]}
    out, w = G.gate_claims(ext, TEXT)
    assert [c["id"] for c in out["claims"]] == ["c1", "c3"] and [e["id"] for e in out["evidence"]] == ["e1"]
    assert w[0]["claim_id"] == "c2" and w[0]["status"] == "not verified" and "0.42" in w[0]["reason"]
    log = tmp_path / "withheld.jsonl"
    G.log_withheld(log, w, run="r", provider="haiku")
    G.log_withheld(log, [], run="r", provider="haiku")
    assert G.withheld_for(log) == {"p": [{"field": "claim", "value": "Effect was 0.42.", "reason": w[0]["reason"],
                                          "status": "not verified"}]}


def test_bulk_gate_text_logs_to_the_library(monkeypatch, tmp_path):
    from backend.app.grow import haiku
    monkeypatch.setattr(haiku, "REPO_ROOT", tmp_path)
    paper = type("P", (), {"title": "T", "abstract": "We tested 40 people.", "fulltext": None})()
    raw = json.dumps({"paper_id": "openalex:W1", "claims": [{"id": "c1", "text": "40 people"}, {"id": "c2", "text": "99 people"}],
                      "evidence": []})
    out = json.loads(B.gate_text("lib", "openalex:W1", raw, paper, "abstract", "haiku"))
    assert [c["id"] for c in out["claims"]] == ["c1"]
    assert "99" in (tmp_path / "data" / "domains" / "lib" / "withheld.jsonl").read_text()
    assert B.gate_text("lib", "openalex:W1", "not json", paper, "abstract", "haiku") is None


def test_explainer_shows_not_yet_extracted_and_not_verified(monkeypatch, tmp_path):
    from backend.app.api import explainer as E
    monkeypatch.setattr(E, "SD_DIR", tmp_path)
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "W1.json").write_text(json.dumps({"fields": {"population": {"status": "not verified", "value": None}}}))
    r = E.explain("lib", {"a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2"})
    pop = next(x for x in r["rows"] if x["field"] == "population")
    assert pop["a"]["value"] == "not verified" and pop["b"]["value"] == "not yet extracted"


# ---------------------------------------------------------------- prompt v3

def test_prompt_v3_rules_hash_in_key_and_provenance():
    for rule in ("Use ONLY the paper text", "copied word for word", "only after scanning the whole text",
                 "exactly as written, with their unit", "explicitly\n  states as the sample",
                 "exactly as the text describes it", "exactly as the text describes them",
                 "Never use the title as a substitute", '"experiment (randomization not stated)"', "No prose"):
        assert rule in v3.PROMPT, rule
    assert v3.PROMPT_HASH != H.PROMPT_HASH and v3.PROMPT_HASH in v3.cache_key("openalex:W1")
    a = {f: {"value": "not reported", "source_sentence": "not reported"} for f in v3.FIELDS}
    sd = v3.validate(json.dumps(a), paper_id="p", text="x", source="abstract", model="m")
    assert sd.prompt_hash == v3.PROMPT_HASH and sd.schema_version == "studydesign-v3"
    assert H.validate(json.dumps(a), paper_id="p", text="x", source="abstract", model="m").prompt_hash == H.PROMPT_HASH


# ---------------------------------------------------------------- allocation and the full-text mode

def test_allocation_new_minimum_supply_cap_contested_weight_and_total():
    libs = ["a", "b", "n1", "n2"]
    sizes = {"a": 100, "b": 100, "frozen": 113}
    supply = {"a": 10_000, "b": 10_000, "n1": 5_000, "n2": 250}
    out = B.allocate_by_supply(libs, sizes, supply, 3000, new={"n1", "n2"}, new_min=300, contested={"a"}, weight=1.5)
    assert sum(out.values()) == 3000 - 313 and out["n2"] == 250                 # capped by supply
    assert out["n1"] >= 300 and out["a"] > out["b"]                              # contested favoured
    assert B.allocate_by_supply(["a"], {"a": 100}, {"a": 150}, 5000, new=set(), new_min=300, contested=set(),
                                weight=1.5) == {"a": 50}


def test_fulltext_only_for_contested_papers():
    hook = B.fulltext_hook(lambda e, r: "pmc", {"W1"}, "abstract_except_contested")
    assert hook({"wid": "W1"}, {}) == "pmc" and hook({"wid": "W2"}, {}) is None
    assert B.fulltext_hook(lambda e, r: "pmc", set(), "all")({"wid": "W2"}, {}) == "pmc"


def test_dry_run_v2_reserves_unbuilt_libraries(monkeypatch, tmp_path):
    monkeypatch.setattr(B, "openalex_counts", lambda props: [{**p, "count": 4000} for p in props])
    target = sum(B.plan_5000(5000)["sizes"].values()) + 3000        # 5,000 was reached on 2026-12-22
    pl = B.plan_5000(target)
    assert sum(r["new"] for r in pl["rows"]) == 3000
    assert all(r["new"] >= 300 for r in pl["rows"] if r["slug"] in pl["new"])
    assert not any(r["runs_now"] for r in pl["rows"] if r["slug"] in pl["new"]) and "llm-calibration" not in [r["slug"] for r in pl["rows"]]
    if not any(r["slug"] in pl["new"] for r in pl["rows"]):          # all five were built on 2026-12-22
        pl["rows"].append({**pl["rows"][0], "slug": "a-new-library", "runs_now": False})
    out = tmp_path / "d.md"
    B.write_dryrun_v2(out, target, pl, None)
    t = out.read_text()
    assert "medium effort" in t and "FAILED" in t and "build + blind self-audit" in t and "not verified" in t


# ---------------------------------------------------------------- the separate study-design stage

def test_studydesign_stage_cap_pays_once_and_stores_gated(monkeypatch, tmp_path):
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    monkeypatch.setattr(SDS, "SD_DIR", tmp_path / "sd")
    monkeypatch.setattr(SDS, "STATE_DIR", tmp_path / "st")
    monkeypatch.setattr(SDS, "REPO", tmp_path)
    text = "We randomly assigned 40 adults to two groups."
    ans = {f: {"value": "not reported", "source_sentence": "not reported"} for f in v3.FIELDS}
    ans["sample_size"] = {"value": 40, "source_sentence": text}
    ans["population"] = {"value": "90 adults", "source_sentence": text}
    reqs = [{"key": v3.cache_key("openalex:W1"), "paper_id": "openalex:W1", "slug": "lib", "wid": "W1", "src": "abstract",
             "text": text, "prompt": "p"}]
    calls = {"submit": 0, "record": 0}

    class HB:
        def __init__(self, **k):
            self._schema = k["schema"]

        def _client(self):
            return None

        def submit(self, reqs, display_name):
            calls["submit"] += 1
            return "b1"

        def poll(self, bid):
            return type("J", (), {"done": True})()

        def results_with_usage(self, job, key_of=None):
            return {reqs_key: (json.dumps(ans), {}) for reqs_key in [v3.cache_key("openalex:W1")]}

    monkeypatch.setattr(A, "AnthropicBatchClient", HB)
    monkeypatch.setattr(A, "preflight_formats", lambda c, sch: {k: (None, None) for k in sch})
    monkeypatch.setattr(M, "guard", lambda *a, **k: {})
    monkeypatch.setattr(M, "record_batch", lambda res, **k: calls.__setitem__("record", calls["record"] + 1) or 0.001)
    with pytest.raises(SystemExit, match="stage cap"):
        SDS.pay(reqs * 10_000, cap_inr=1, run="r")
    assert calls["submit"] == 0
    st = SDS.pay(reqs, cap_inr=10, run="r")
    SDS.pay(reqs, cap_inr=10, run="r")                                          # resume: nothing paid twice
    assert calls == {"submit": 1, "record": 1} and st["withheld"] == 1
    d = json.loads((tmp_path / "sd" / "lib" / "W1.json").read_text())
    assert d["prompt_hash"] == v3.PROMPT_HASH and d["fields"]["sample_size"]["status"] == "reported"
    assert d["fields"]["population"]["status"] == "not verified"
    assert "90 adults" in (tmp_path / "data" / "domains" / "lib" / "withheld.jsonl").read_text()
