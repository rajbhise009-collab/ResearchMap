"""Search must stay right as a library GROWS (weekly growth adds papers).

Weekly-grow run #7 added one ML fairness paper that used "demographic
parity"; the phrase's idf fell just under the specific-term bypass while the
breadth gate, which counted only each document's shipped top terms, missed
most of the documents using it -> a core term flipped to borderline.

This rebuilds each library's index exactly as the export does (the shipped
index is reproduced byte for byte), then adds papers: copies of the
library's own papers that use each core query's words (more papers on the
library's own topics — what growth does). Every core query must stay
in_domain at every step, and the generated phrase sets must still pass."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from backend.app.api.search_index import build_index, search, tokenize

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "frontend" / "public" / "data" / "library"
GROWING = ["diet-and-mortality", "ml-fairness", "social-media-teen-mental-health"]


def _inputs(slug):
    d = DATA / slug
    summ = json.loads((d / "opportunities.json").read_text())["items"]
    cards = [json.loads((d / "opportunity" / f"{o['slug']}.json").read_text()) for o in summ]
    entries = json.loads((REPO / "data" / "domains" / slug / "prelabelled.json").read_text())["entries"]
    papers = [json.loads((d / "paper" / f"{e['wid']}.json").read_text())
              for e in entries if (d / "paper" / f"{e['wid']}.json").exists()]
    return cards, papers


def _core_queries(slug):
    """The fixed in_domain cases for this library (per-library and typing
    expansion sets) — the terms a library must never lose."""
    import importlib.util
    out = []
    for name in ("test_search_per_library", "test_search_typing"):
        spec = importlib.util.spec_from_file_location(name, REPO / "backend" / "tests" / "api" / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        if name == "test_search_per_library":
            key = {"diet-and-mortality": "DIET", "ml-fairness": "ML_FAIRNESS"}.get(slug)
            out += [q for q, want in getattr(m, key, []) if want == "in_domain"] if key else []
        else:
            out += [full for s, _pre, full in m.EXPAND_CASES if s == slug]
    return sorted(set(out))


def _donors(papers, query):
    want = set(tokenize(query))
    text = lambda p: " ".join(str(p.get(k) or "") for k in ("title", "abstract")) + " " + \
        " ".join(c.get("text", "") for c in p.get("claims", []))
    return [p for p in papers if want <= set(tokenize(text(p)))]


def _grow(papers, donors, k):
    extra = []
    for i in range(k):
        for j, p in enumerate(donors):
            q = copy.deepcopy(p)
            q["wid"] = f"W99{i:03d}{j:04d}"
            q["paper_id"] = f"openalex:{q['wid']}"
            extra.append(q)
    return papers + extra


@pytest.mark.parametrize("slug", GROWING)
def test_core_terms_stay_in_domain_as_the_library_grows(slug):
    cards, papers = _inputs(slug)
    queries = _core_queries(slug)
    if not queries:
        # no hand-written set (e.g. social media): its generated phrases that
        # are in_domain today are its core terms
        from backend.app.api.search_phrases import queries as generated
        base = build_index(cards, papers)
        queries = [q for q in generated(slug) if search(base, q)["verdict"] == "in_domain"]
    assert queries, slug
    donors = {q: _donors(papers, q)[:3] for q in queries}
    all_donors = [p for q in queries for p in donors[q]]
    for k in (1, 4, 10):
        idx = build_index(cards, _grow(papers, all_donors, k))
        bad = [(q, r["verdict"], r["coverage"], r["best"], r["breadth"]) for q in queries
               for r in [search(idx, q)] if r["verdict"] != "in_domain"]
        assert not bad, (slug, f"+{k} copies of each core topic's papers", bad)


@pytest.mark.parametrize("query,prefix", [("demographic parity", "demographic par"), ("COMPAS", None),
                                          ("equalized odds", None), ("disparate impact", None)])
def test_core_terms_stay_in_domain_at_every_growth_step(query, prefix):
    """One, two, ... twenty more papers using a core term must never make it
    LESS in-domain. Run #7 found the gap with 'demographic parity'; the
    growth simulation then found a narrower one with 'COMPAS' (a share
    between the rare-term bypass and the 9% breadth gate)."""
    cards, papers = _inputs("ml-fairness")
    donor = _donors(papers, query)
    assert donor, f"no ML fairness paper uses {query!r}"
    for k in range(0, 21):
        idx = build_index(cards, _grow(papers, donor[:1], k))
        r = search(idx, query)
        assert r["verdict"] == "in_domain", (query, k, r["verdict"], r["coverage"], r["best"], r["breadth"])
        if prefix:
            assert search(idx, prefix, expand_trailing=True)["verdict"] == "in_domain", (prefix, k)


@pytest.mark.parametrize("slug", GROWING)
def test_generated_phrases_and_refusals_hold_after_growth(slug):
    """After growth (+5 copies of the library's first 10 papers) the
    generated phrase set still lands >= 80% in_domain and far queries are
    still refused."""
    from backend.app.api.search_phrases import REFUSE, queries
    cards, papers = _inputs(slug)
    idx = build_index(cards, _grow(papers, papers[:10], 5))
    v = [search(idx, q)["verdict"] for q in queries(slug)]
    assert v.count("in_domain") >= 0.8 * len(v), list(zip(queries(slug), v))
    assert all(search(idx, q)["verdict"] == "out_of_domain" for q in REFUSE)


def _passing_mention(papers, i, word):
    """A copy of a library paper with one sentence that mentions `word` in
    passing: the paper stays on the library's topic."""
    q = copy.deepcopy(papers[i])
    q["wid"] = f"W98{i:06d}"
    q["paper_id"] = f"openalex:{q['wid']}"
    q["abstract"] = (q.get("abstract") or "") + f" Generative tools also raise the risk of {word}."
    return q


@pytest.mark.parametrize("k,want", [(1, "out_of_domain"), (2, "borderline"), (3, "in_domain")])
def test_the_rare_term_bypass_needs_three_papers(k, want):
    """Weekly run 2026-12-09-2: two ML fairness papers each mentioned
    'hallucination' once and the rare-term bypass called it in-library. The
    bypass now needs its term in SPECIFIC_MIN_DOCS (3) papers. A made-up word
    pins the boundary exactly: in one paper it is not in the vocabulary
    (refused), in two it is a thin scatter (borderline), in three the bypass
    applies (in_domain)."""
    from backend.app.api.search_index import SPECIFIC_MIN_DOCS
    assert SPECIFIC_MIN_DOCS == 3
    cards, papers = _inputs("ml-fairness")
    idx = build_index(cards, papers + [_passing_mention(papers, i, "zorblaxine") for i in range(k)])
    r = search(idx, "zorblaxine", limit=100)
    assert len(r["hits"]) == (k if k > 1 else 0), (k, len(r["hits"]))
    assert r["verdict"] == want, (k, r["verdict"], r["coverage"], r["best"], r["breadth"])


def test_a_question_does_not_lean_on_its_verb_as_the_library_grows():
    """The launch rehearsal (2026-12-25) found "does alcohol increase stroke risk" held up by exactly the three papers
    whose shipped words included "increase": a few more papers and it read as the edge of the library. The verb says how
    the topics relate; it is not a topic. Every size in between must hold, not only the three sizes above."""
    cards, papers = _inputs("diet-and-mortality")
    donors = [p for q in _core_queries("diet-and-mortality") for p in _donors(papers, q)[:3]]
    for k in range(0, 11):
        idx = build_index(cards, _grow(papers, donors, k))
        assert search(idx, "does alcohol increase stroke risk")["verdict"] == "in_domain", k


@pytest.mark.parametrize("slug,query", [("diet-and-mortality", "do taxes reduce smoking"), ("social-media-teen-mental-health", "do phones affect driving"),
                                        ("diet-and-mortality", "does immigration lower wages")])
def test_a_verb_does_not_help_an_off_topic_question_in(slug, query):
    cards, papers = _inputs(slug)
    assert search(build_index(cards, papers), query)["verdict"] != "in_domain"
