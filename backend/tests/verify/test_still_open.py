"""Verifier v2 ("still open?"): gather beyond the library, extract with a
MOCK LLMClient, match deterministically against the October 2026 tau."""
from __future__ import annotations

import json

import numpy as np
import pytest

from backend.app.extraction.errors import RetryableResponseError
from backend.app.extraction.llm_client import LLMClient, ProgrammableMockLLMClient
from backend.app.verify import still_open as so

Q = so.Question("openalex:W1:f1", "Test whether nighttime social media use predicts adolescent depression",
                "W1", 2018, "social-media-teen-mental-health", "opp-x")


def _rec(w, abstract="A study of things.", year=2021):
    words = abstract.split()
    return {"id": f"https://openalex.org/{w}", "title": f"T{w}", "publication_year": year,
            "abstract_inverted_index": {wd: [i] for i, wd in enumerate(words)}}


class FakeOA:
    def __init__(self, citing, search):
        self.citing, self.search, self.filters = citing, search, []

    def raw_works(self, *, filter, limit, per_page):
        self.filters.append(filter)
        return iter((self.citing if filter.startswith("cites:") else self.search)[:limit])

    def _request(self, *, path, params, endpoint_label):
        self.filters.append(params["filter"])
        n = len(self.citing if params["filter"].startswith("cites:") else self.search)
        return {"body": {"meta": {"count": n * 7}}}


class Emb:
    """Vectors chosen per text: the question on axis 0; a statement's
    similarity to it is set by a number in its text ('sim=0.80')."""
    def embed(self, texts):
        out = []
        for t in texts:
            if t == Q.text:
                out.append([1.0, 0.0])
            else:
                s = float(t.split("sim=")[1].split()[0])
                out.append([s, float(np.sqrt(max(0.0, 1 - s * s)))])
        return out


def test_gather_cites_after_the_source_and_searches_later_work():
    oa = FakeOA([_rec("W2"), _rec("W1")], [_rec("W2"), _rec("W3", abstract="")])
    c = so.gather(Q, oa)
    assert oa.filters[0] == "cites:W1,from_publication_date:2019-01-01"
    assert oa.filters[1].startswith("title_and_abstract.search:") and "from_publication_date:2019-01-01" in oa.filters[1]
    assert {x.wid: x.cites_source for x in c} == {"W2": True, "W3": False}      # source itself excluded
    assert so.key_terms(Q.text) == ["nighttime", "social", "media", "predicts"]


def test_extraction_is_validated_and_retried():
    llm = ProgrammableMockLLMClient(["not json", "[]", json.dumps(["Aim: sim=0.5 x"])])
    assert so.extract_statements(llm, so.Candidate("W2", "t", "a", 2020, True)) == ["Aim: sim=0.5 x"]
    with pytest.raises(RetryableResponseError):
        so.extract_statements(ProgrammableMockLLMClient(["nope"]), so.Candidate("W2", "t", "a", 2020, True))
    assert "do not judge" in so.PROMPT and "whether it answers" in so.PROMPT       # extraction only


def _c(w, cites):
    return so.Candidate(w, "t", "abstract", 2021, cites)


def test_the_four_statuses():
    tau = 0.7
    cands = [_c("W2", True), _c("W3", False), _c("W4", False)]
    st = lambda d: so.status(Q, cands, d, Emb(), tau)                       # noqa: E731
    v = st({"W2": ["sim=0.80 a"], "W3": ["sim=0.75 b"], "W4": ["sim=0.10 c"]})
    assert v.status == so.ADDRESSED and [e["wid"] for e in v.evidence] == ["W2", "W3"]
    assert st({"W2": ["sim=0.10 a"], "W3": ["sim=0.75 b", "sim=0.2 z"], "W4": ["sim=0.72 c"]}).status == so.PARTLY
    assert st({"W2": ["sim=0.69 a"], "W3": ["sim=0.2 b"]}).status == so.OPEN       # just under tau
    assert so.status(Q, [_c("W5", True)], {}, Emb(), tau).status == so.UNDETERMINED
    nudge = so.Question("f", "x", "W9", 2019, "nudge-effectiveness")
    v = so.status(nudge, cands, {"W2": ["sim=0.9 a"]}, Emb(), None)
    assert v.status == so.UNDETERMINED and "No calibrated threshold" in v.reason


def test_verify_end_to_end_with_mocks_only():
    oa = FakeOA([_rec("W2")], [_rec("W3")])

    class ByPaper(LLMClient):
        name = "programmable-mock"

        def generate(self, prompt, *, validate=None):
            r = json.dumps(["sim=0.9 found it"] if "`W2`" in prompt else ["sim=0.8 also"])
            if validate:
                validate(r)
            return r
    v = so.verify(Q, oa, ByPaper(), Emb(), 0.7)
    assert v.status == so.ADDRESSED and v.best == 0.9


def test_thresholds_are_the_october_calibration():
    t = so.taus()
    assert t == json.loads(so.TAU_FILE.read_text())["tau"]
    assert set(t) == {"llm-calibration", "diet-and-mortality", "ml-fairness", "social-media-teen-mental-health"}


def test_dry_run_counts_for_free_and_never_builds_an_llm(monkeypatch):
    import backend.app.relationships.embeddings as emb
    import backend.app.extraction.llm_client as lc
    for name in ("GeminiLLMClient", "GeminiEmbeddingClient"):
        for mod in (lc, emb):
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, lambda *a, **k: (_ for _ in ()).throw(AssertionError("no LLM in a dry run")))
    oa = FakeOA([_rec("W2")] * 3, [_rec("W3")] * 2)
    r = so.dry_run([Q, Q], oa, "test")
    assert r["openalex_calls"] == 4 and r["interactive"]["candidates"] == 2 * (min(so.CAP, 21) + min(so.CAP, 14))
    assert r["batch"]["inr"] < r["interactive"]["inr"] and r["interactive"]["padded"] == 1.5
    assert all(f.startswith(("cites:", "title_and_abstract.search:")) for f in oa.filters)


def test_cost_projection_scales_and_is_padded():
    a, b = so.projected_inr(10), so.projected_inr(20)
    assert b["usd"] == pytest.approx(2 * a["usd"], rel=0.02)
    assert so.projected_inr(0)["inr"] == pytest.approx(40 * 1.5 * 1.5 / 1e6 * 84, abs=0.01)


def test_questions_come_from_listed_open_questions():
    qs = so.questions_for_library("diet-and-mortality")
    assert qs and all(q.library == "diet-and-mortality" and q.source_wid.startswith("W") for q in qs)
    assert all(q.fw_id.startswith("openalex:") for q in qs)
