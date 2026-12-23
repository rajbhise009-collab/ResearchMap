"""Regression tests for the per-pair contradiction titles.

The failure these guard against: PA2 of iteration-2 made every genuine
card's headline read "Two papers report findings that genuinely disagree",
turning the title into a verdict chip. Within a library, titles must:
- be unique;
- name both the exposure and the outcome at stake;
- never contain a verdict word (genuine, settled, resolved, confirmed, ...).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.app.api.contradiction_titles import (
    VERDICT_WORDS, TOPIC_TITLES,
    dedupe_titles, dedupe_titles_both, first_sentence, make_set_aside_title,
    make_title, make_verdict_label, shorten_clause,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _assert_no_verdict_words(title: str) -> None:
    low = title.lower()
    for w in VERDICT_WORDS:
        assert w not in low.split(), f"{w!r} appears in {title!r}"


def test_known_topic_yields_specific_question_style_title():
    t = make_title("red meat / stroke", "", "")
    assert "red meat" in t.lower()
    assert "stroke" in t.lower()
    assert t.endswith("?") or "?" in t
    _assert_no_verdict_words(t)


def test_curated_titles_never_use_verdict_words():
    for key, title in TOPIC_TITLES.items():
        _assert_no_verdict_words(title)


def test_fallback_derivation_names_exposure_and_outcome():
    a = "Unprocessed red meat consumption is not associated with incident stroke."
    b = "Red meat is associated with an increased risk of stroke."
    t = make_title(None, a, b)
    low = t.lower()
    # Either "red" or "meat" (whichever shared exposure word was picked).
    assert "red" in low or "meat" in low
    assert "stroke" in low
    _assert_no_verdict_words(t)


def test_fallback_generic_still_safe_without_verdict_words():
    t = make_title(None, "noise one", "noise two")
    _assert_no_verdict_words(t)


def test_verdict_label_distinct_from_title():
    assert make_verdict_label("genuine") == (
        "Audited by AI against the abstracts during the build: a real disagreement")
    assert make_verdict_label("artifact") == (
        "Set aside: the two papers measure different things")
    assert make_verdict_label("duplicate") == (
        "Set aside: duplicate of another pair")
    # The LLM-cal library has no audit data; the label must not render.
    assert make_verdict_label("whatever") is None


def test_set_aside_title_prefixes_but_keeps_topic():
    s = make_set_aside_title("artifact", "alcohol / MI dose-shape", "", "")
    assert "set aside" in s.lower()
    assert "alcohol" in s.lower() and "heart attack" in s.lower()


def test_dedupe_appends_distinguisher_on_collision_only():
    pairs = [
        ("Red meat and stroke: ...", "2010 vs 2016"),
        ("Red meat and stroke: ...", "updated meta-analysis"),
        ("Alcohol and stroke: ...", "no shared basis"),
    ]
    out = dedupe_titles(pairs)
    assert out[0].endswith("(2010 vs 2016)")
    assert out[1].endswith("(updated meta-analysis)")
    assert out[2] == "Alcohol and stroke: ..."  # no collision ⇒ unchanged


def test_audited_disagreements_have_unique_titles_in_every_library():
    """End-to-end over the real audits: no title carries a verdict word, the first
    diet audit's titles differ even before dedupe, and every genuine disagreement
    has its own title, as published (dedupe_titles_both, the exporter's step)."""
    seen_any = False
    for p in sorted((REPO_ROOT / "data" / "domains").glob("*/reasoning/contradiction_audit.json")):
        audit = json.loads(p.read_text())["verdicts"]
        titles = [make_title(v.get("topic"), v.get("a_text_starts", ""), v.get("b_text_starts", "")) for v in audit]
        for t in titles:
            _assert_no_verdict_words(t)
        if "diet-and-mortality" in str(p):
            assert len(set(titles[:10])) == 10, titles[:10]
        short = [x for x, _ in dedupe_titles_both([(t, v["reason"]) for t, v in zip(titles, audit)])]
        genuine = [t for t, v in zip(short, audit) if v["verdict"] == "genuine"]
        assert len(set(genuine)) == len(genuine), (p, [t for t in genuine if genuine.count(t) > 1])
        assert not any(t.startswith("Two papers disagree on the finding") for t in genuine), p
        seen_any = seen_any or bool(genuine)
    assert seen_any


# ---------------------------------------------------------------------------
# Cutting a long distinguisher clause: at a word boundary, never mid-word,
# never with a dangling "(" (weekly owner rule 2026-12-11).
# ---------------------------------------------------------------------------

LONG = ("The 2010 studies (one measured, one manipulated) find lay theories "
        "moderate ego depletion; the 2021 multisite test finds willpower "
        "beliefs did not significantly moderate it")


def _balanced(t: str) -> bool:
    depth = 0
    for ch in t:
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            return False
    return depth == 0


def test_shorten_cuts_at_a_word_boundary_with_an_ellipsis():
    out = shorten_clause(LONG, 60)
    assert out.endswith("\u2026") or out.endswith("\u2026)")
    body = out.rstrip(")")[:-1]
    assert LONG.startswith(body)
    assert LONG[len(body)] == " "            # the next char of the original is a space: no half word
    assert len(body) <= 60


def test_shorten_closes_a_parenthesis_it_cut_inside():
    clause = "The 2002 energy model (acts of self-control deplete a limited resource) against X"
    out = shorten_clause(clause, 50)
    assert out == "The 2002 energy model (acts of self-control\u2026)"
    assert _balanced(out)


def test_shorten_never_leaves_a_dangling_open_parenthesis():
    clause = "Different depleting tasks and outcomes (crossing-out letters with handgrip)"
    for limit in range(10, len(clause)):
        out = shorten_clause(clause, limit)
        assert _balanced(out), (limit, out)
        assert not out.rstrip(")\u2026").endswith("("), (limit, out)


def test_shorten_keeps_balanced_parentheses_balanced():
    clause = "A is a mediation claim (glucose partly mediates the depletion effect) and B is a null"
    for limit in range(10, len(clause)):
        assert _balanced(shorten_clause(clause, limit))


def test_shorten_leaves_a_short_clause_untouched():
    assert shorten_clause("Same two papers; counted once", 60) == "Same two papers; counted once"
    sixty = "word " * 11 + "words"              # exactly 60 characters: fits
    assert len(sixty) == 60 and shorten_clause(sixty, 60) == sixty
    assert shorten_clause(sixty + "x", 60).endswith("\u2026")


def test_shorten_empty_and_none():
    assert shorten_clause("", 60) == ""
    assert shorten_clause(None, 60) == ""
    assert shorten_clause("   ", 60) == ""


def test_shorten_drops_trailing_punctuation_before_the_ellipsis():
    out = shorten_clause("alpha beta gamma, delta epsilon zeta", 17)
    assert out == "alpha beta gamma\u2026"


def test_first_sentence_does_not_split_a_decimal():
    r = "B is an exploratory result (d = 0.08) in the same paper. It agrees with A."
    assert first_sentence(r) == "B is an exploratory result (d = 0.08) in the same paper"
    assert first_sentence("no stop at all") == "no stop at all"
    assert first_sentence("") == "" and first_sentence(None) == ""


def test_dedupe_both_gives_short_title_and_full_title():
    pairs = [("Two papers disagree on the finding.", LONG),
             ("Two papers disagree on the finding.", "Same two papers; counted once"),
             ("Alcohol and stroke: is there any overall association?", "kept as is")]
    (s0, f0), (s1, f1), (s2, f2) = dedupe_titles_both(pairs)
    assert f0 == f"Two papers disagree on the finding. ({LONG})"
    assert s0 != f0 and s0.startswith("Two papers disagree on the finding. (The 2010")
    assert _balanced(s0) and _balanced(f0)
    assert s1 == f1 == "Two papers disagree on the finding. (Same two papers; counted once)"
    assert s2 == f2 == "Alcohol and stroke: is there any overall association?"   # no collision


def test_dedupe_both_widens_a_cut_that_would_collide():
    a = "Both papers ask whether the depleting task raises self-reported fatigue in the lab"
    b = "Both papers ask whether the depleting task raises self-reported fatigue in the field"
    out = dedupe_titles_both([("Two papers disagree.", a), ("Two papers disagree.", b)], limit=40)
    shorts = [s for s, _ in out]
    assert len(set(shorts)) == 2
    assert all(_balanced(s) for s in shorts)


def test_dedupe_titles_is_unchanged_for_existing_callers():
    out = dedupe_titles([("T", "one"), ("T", "two"), ("U", "x")])
    assert out == ["T (one)", "T (two)", "U"]


def test_title_full_has_no_verdict_words_in_the_distinguisher():
    for _, full in dedupe_titles_both([("T", LONG), ("T", "other clause here")]):
        low = full.lower()
        for w in VERDICT_WORDS:
            assert w not in low.replace("(", " ").replace(")", " ").split()


# ----- the built data: no title ends mid-word or with a dangling "(" ---------

DATA = REPO_ROOT / "frontend" / "public" / "data"


def _titled_items():
    """(file, title, title_full or None) for every result and record title."""
    out = []
    for f in sorted(DATA.rglob("opportunities.json")):
        for it in json.loads(f.read_text())["items"]:
            c = it["consumer"]
            out.append((f.relative_to(DATA), c["headline"], c.get("headline_full")))
    f = DATA / "questions" / "index.json"
    for it in json.loads(f.read_text())["items"]:
        out.append((f.relative_to(DATA), it["title"], it.get("title_full")))
    return out


def test_no_built_title_has_unbalanced_parentheses():
    bad = [(str(f), t) for f, t, full in _titled_items()
           if not _balanced(t) or (full and not _balanced(full))]
    assert not bad, bad[:5]


def test_no_built_title_is_cut_mid_word():
    bad = []
    for f, title, full in _titled_items():
        if not full:
            continue
        assert title != full, (str(f), title)         # title_full only where the title is shorter
        head = title.rstrip(")")
        if not head.endswith("\u2026"):
            bad.append((str(f), title, "no ellipsis"))
            continue
        head = head[:-1]
        # the visible title is the full title cut: same start, and the cut
        # falls on a word boundary of the full title
        if not full.startswith(head) or (head[-1:].isalnum() and full[len(head):][:1].isalnum()):
            bad.append((str(f), title, "cut inside a word"))
    assert not bad, bad[:5]

