"""Per-library search test sets, generated from each library's OWN index, so
every library (including ones the weekly workflow builds) is covered without
hand-written queries.

For each built library (frontend/public/data/libraries.json):
  - its 15 most distinctive two-word phrases taken from its own document
    titles (both words in at most 15% of this library's documents and rarer
    in every other library) -> never refused, and at least 80% in_domain. Phrases, because that is
    what readers type; single words are deliberately answered "borderline"
    by the search gate unless they are very specific;
  - 5 refusal cases far from every library -> out_of_domain.
"""
from __future__ import annotations

import pytest

from backend.app.api.search_index import search
from backend.app.api.search_phrases import INDEX, REFUSE, queries

CASES = [(s, q) for s in INDEX for q in queries(s)]


def test_every_library_gets_at_least_15_generated_in_domain_queries():
    for s in INDEX:
        assert len(queries(s)) >= 15, (s, queries(s))


# Known borderline phrases, per library, each with the reason. Every other
# generated phrase must be exactly in_domain. A phrase's verdict changing in
# EITHER direction fails: a new borderline phrase is read and either fixed
# or added here with its reason; a listed phrase that became in_domain must
# leave this dict (test_known_borderline_phrases_are_exactly_borderline).
# Phrases are searched directly, so a weekly rebuild that drops one from the
# generated list does not hide a stale entry.
KNOWN_BORDERLINE = {
    "ego-depletion": {
        # Both words are understood (coverage 1.0) and one paper scores high
        # (best 0.379), but only 2 of the library's 77 documents match
        # (breadth 0.026, under the 0.045 in_domain gate) and 2 is under the
        # 3-paper floor of the rare-term bypass: a thin scatter, so
        # borderline, not in_domain and not refused. The phrase comes from
        # one paper's title, so it is exactly the case the gate is for.
        "labor leisure": "borderline",
    },
}


# Libraries whose generated phrases a person has read, so the exact verdicts above are known. A library the weekly run
# builds later has no recorded expectations yet (nobody has read its phrases), so it cannot fail an exact check that
# nobody could have written in advance: it is held to the weekly publish rule instead (never refused, at least 80% in
# domain) until its phrases are read and the library is added here. test_libraries_awaiting_recorded_phrases says so.
RECORDED = {"llm-calibration", "diet-and-mortality", "ml-fairness", "nudge-effectiveness",
            "social-media-teen-mental-health", "ego-depletion"}


def _expected(slug, query):
    return KNOWN_BORDERLINE.get(slug, {}).get(query, "in_domain")


@pytest.mark.parametrize("slug,query", [(s, q) for s, q in CASES if s in RECORDED])
def test_generated_phrase_has_its_exact_verdict(slug, query):
    r = search(INDEX[slug], query)
    assert r["verdict"] == _expected(slug, query), (slug, query, r["verdict"])


@pytest.mark.parametrize("slug,query,expected",
                         [(s, q, v) for s, d in KNOWN_BORDERLINE.items() if s in INDEX for q, v in d.items()])
def test_known_borderline_phrases_are_exactly_borderline(slug, query, expected):
    assert search(INDEX[slug], query)["verdict"] == expected, (slug, query)


@pytest.mark.parametrize("slug", [s for s in INDEX if s not in RECORDED])
def test_a_new_librarys_phrases_hold_the_publish_rule_until_recorded(slug):
    v = [search(INDEX[slug], q)["verdict"] for q in queries(slug)]
    assert "out_of_domain" not in v, (slug, list(zip(queries(slug), v)))
    assert v.count("in_domain") >= 0.8 * len(v), (slug, list(zip(queries(slug), v)))


def test_libraries_awaiting_recorded_phrases():
    waiting = sorted(s for s in INDEX if s not in RECORDED)
    if waiting:
        pytest.skip(f"phrases not yet read and recorded for: {', '.join(waiting)} (add to RECORDED, and to "
                    "KNOWN_BORDERLINE where a phrase is borderline, after reading them)")


@pytest.mark.parametrize("slug", list(INDEX))
def test_most_generated_phrases_are_in_domain(slug):
    v = [search(INDEX[slug], q)["verdict"] for q in queries(slug)]
    assert v.count("in_domain") >= 0.8 * len(v), (slug, list(zip(queries(slug), v)))


@pytest.mark.parametrize("slug,query", [(s, q) for s in INDEX for q in REFUSE])
def test_far_queries_are_refused_on_every_library(slug, query):
    assert search(INDEX[slug], query)["verdict"] == "out_of_domain", (slug, query)
