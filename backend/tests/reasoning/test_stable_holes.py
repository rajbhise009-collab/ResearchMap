"""Stable method-transfer leads (stable_holes.py; owner-approved 2026-12-08):
warm-started clusters, leads judged on their own pair-level evidence, and a
new lead shown only after it holds in a second run."""
from __future__ import annotations

import copy
import json
import shutil
from functools import lru_cache

import pytest

from backend.app.config import REPO_ROOT
from backend.app.reasoning import stable_holes as H

PUB = REPO_ROOT / "frontend" / "public" / "data" / "library"
LIB = "ml-fairness"


@lru_cache(maxsize=1)
def _rc():
    from backend.app.reasoning.library_corpus import load_library_corpus
    return load_library_corpus(LIB)


def _reg(slug=LIB):
    return json.loads(H.registry_path(slug).read_text())


def test_k_changes_only_when_sqrt_n_moves_a_whole_unit():
    assert H.choose_k(100, None) == 10
    assert H.choose_k(110, 10) == 10            # sqrt 10.49: round() would say 10 anyway
    assert H.choose_k(120, 10) == 10            # sqrt 10.95: round() says 11, hysteresis keeps 10
    assert H.choose_k(121, 10) == 11            # a whole unit away
    assert H.choose_k(64, 10) == 8


def test_warm_started_clusters_keep_their_labels():
    rc, reg = _rc(), _reg()
    cluster, k = H.warm_clusters(rc, reg["clusters"])
    old = {p: int(lab) for lab, ps in reg["clusters"].items() for p in ps}
    kept = sum(cluster[p] == old[p] for p in old if p in cluster)
    assert k == reg["k"] and kept / len(old) >= 0.9


def test_same_papers_same_registry_nothing_written(tmp_path):
    rc = _rc()
    d = tmp_path / LIB / "reasoning"
    d.mkdir(parents=True)
    shutil.copy(H.registry_path(LIB), d / H.registry_path(LIB).name)
    before = (d / H.registry_path(LIB).name).read_bytes()
    assert H.update(LIB, rc, domains=tmp_path) == json.loads(before)
    assert (d / H.registry_path(LIB).name).read_bytes() == before


def test_committed_registries_match_the_corpus_they_were_built_from():
    from backend.app.reasoning.library_corpus import load_library_corpus
    for p in sorted((REPO_ROOT / "data" / "domains").glob("*/reasoning/method_transfer_leads.json")):
        slug = p.parts[-3]
        assert json.loads(p.read_text())["gen"] == H.generation(load_library_corpus(slug)), slug


def test_a_candidate_is_listed_after_holding_in_a_second_run_and_never_shown_before():
    rc, reg = _rc(), _reg()
    good = [(oid, L) for oid, L in reg["leads"].items() if H._Ctx(rc, reg["k"]).check(L["a"], L["b"])[0]]
    assert good, "the fixture library has leads whose evidence holds"
    oid, L = good[0]
    prev = copy.deepcopy(reg)
    prev["leads"] = {oid: {**L, "status": "candidate", "listed_run": None, "runs": 1}}
    assert H.listed_opportunities(LIB, rc, state=prev, write=False) == []      # a candidate is never shown
    cur = H.step(prev, rc, today="2026-12-15")
    assert cur["leads"][oid]["status"] == "listed" and cur["leads"][oid]["runs"] == 2
    assert cur["leads"][oid]["listed_run"] == prev["run"] + 1
    assert oid in [o.id for o in H.listed_opportunities(LIB, rc, state=cur, write=False)]


def test_a_listed_lead_leaves_only_when_its_own_evidence_fails_and_says_why():
    rc, reg = _rc(), _reg()
    ctx = H._Ctx(rc, reg["k"])
    a, b = sorted(rc.citation_edges)[0]                  # a pair that cites each other: no transfer
    bad = H.lead_id(a, b)
    keep = next(oid for oid, L in reg["leads"].items() if ctx.check(L["a"], L["b"])[0])
    prev = copy.deepcopy(reg)
    prev["leads"] = {bad: {"a": a, "b": b, "status": "listed", "first_run": 1, "listed_run": 1, "runs": 2},
                     "opp:hole:WX->WY": {"a": "openalex:WX", "b": "openalex:WY", "status": "candidate",
                                         "first_run": 1, "listed_run": None, "runs": 1},
                     keep: reg["leads"][keep]}
    cur = H.step(prev, rc, today="2026-12-15")
    assert keep in cur["leads"]                                  # unchanged evidence: stays, re-clustered or not
    assert bad not in cur["leads"] and cur["left"][bad]["date"] == "2026-12-15"
    assert cur["left"][bad]["reason"]                            # names the fact that stopped holding
    assert "opp:hole:WX->WY" not in cur["leads"] and "opp:hole:WX->WY" not in cur["left"]   # a candidate just drops
    assert cur["last_step"]["candidates_dropped"] == 1


def test_published_method_transfer_results_are_listed_leads_of_the_registry():
    for p in sorted((REPO_ROOT / "data" / "domains").glob("*/reasoning/method_transfer_leads.json")):
        slug = p.parts[-3]
        listed = {f"opp-{slug}-hole-{oid.split(':')[-1].split('->')[0].lower()}-{oid.split('->')[1].lower()}"
                  for oid, L in json.loads(p.read_text())["leads"].items() if L["status"] == "listed"}
        items = json.loads((PUB / slug / "opportunities.json").read_text())["items"]
        shown = {i["slug"] for i in items if i["gap_type"] == "method_transfer"}
        assert shown <= listed, (slug, shown - listed)


def test_a_retired_lead_page_gives_the_evidence_reason(tmp_path):
    from backend.app.api import retirement
    d = tmp_path / "data" / "domains" / LIB / "reasoning"
    d.mkdir(parents=True)
    (d / "method_transfer_leads.json").write_text(json.dumps({"left": {"opp:hole:W1->W2": {
        "run": 3, "date": "2026-12-15", "reason": "W1 and W2 now cite each other directly",
        "cause_paper_ids": ["W1", "W2"]}}}))
    r = retirement.result_status(LIB, f"opp-{LIB}-hole-w1-w2", root=tmp_path)
    assert r["status"] == retirement.SET_ASIDE and "cite each other directly" in r["reason"]
    assert r["cause_paper_ids"] == ["W1", "W2"]
    assert "recomputed" in retirement.result_status(LIB, f"opp-{LIB}-hole-w3-w4", root=tmp_path)["reason"]
