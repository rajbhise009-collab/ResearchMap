

def test_open_questions_say_when_newer_papers_were_not_compared():
    from backend.app.api import language
    cav = [{"code": "newer_papers_not_compared"}, {"code": "corpus_relative"}]
    a, b = language.caveats_for({"scorer": "orphaned_future_work", "caveats": cav, "library_papers": 551,
                                 "uncompared_papers": 3})
    assert "3 newer matches" in a["label"] and "yet: 3." in a["text"]
    assert b["text"].startswith("None of the papers we compared") and "551 papers" in b["text"]
    (c,) = language.caveats_for({"scorer": "orphaned_future_work", "caveats": cav[1:], "library_papers": 551})
    assert c["text"].startswith("Nothing in this library")


def test_unclear_next_steps_are_never_listed_and_ai_reads_say_so():
    import json
    from backend.app.config import REPO_ROOT
    from backend.app.provenance import labels
    from backend.app.reasoning import library_corpus as L
    seen_ai = 0
    for f in sorted((REPO_ROOT / "data" / "domains").glob("*/reasoning/fw_unclear.json")):
        slug = f.parent.parent.name
        items = json.loads(f.read_text())["items"]
        assert items and all(items.values())                       # each one has its reason
        assert not set(items) & {fw.id for fw, _ in L.load_library_corpus(slug).future_work}
        ctx = labels.Context(slug, None, {})
        for i in sorted(ctx.fw_ai_read)[:3]:
            why = labels.result_label(ctx, {"gap_type": "unfollowed_future_work", "slug": "x",
                                            "evidence_trail": [{"kind": "future_work", "id": i}]})
            assert why["name"] == labels.CHECKED and "not a person" in why["why"]
            seen_ai += 1
    assert seen_ai


def test_a_card_says_how_many_later_papers_were_compared_and_by_what():
    from backend.app.api import language
    from backend.app.api.library_cards import _say_what_was_compared
    base = ("Future-work item from x (2015) is unaddressed by any later corpus paper through 2026 (11 yrs). 25 later "
            "topically-near papers exist and none addresses it (two-stage matcher). the two-stage matcher's precision "
            "is limited (P≈0.64)")
    want = {(): "None had a finding close enough", ("claude-in-session",): "the closest one, which did not",
            ("gemini", "gemini"): "with the 2 closest"}
    for readers, why in want.items():
        d = {"scorer": "orphaned_future_work", "explanation": base, "component_scores": {"near_later": 25},
             "caveats": [{"detail": "the two-stage matcher precision is ~0.64"}], "evidence_trail": []}
        _say_what_was_compared(d, list(readers))
        assert d["compared_papers"] == len(readers)
        assert "none addresses it (two-stage" not in d["explanation"]
        assert why in language.why_it_surfaced(d)
        # the matcher's measured precision is quoted only where the matcher did the reading
        assert ("0.64" in d["explanation"]) == ("0.64" in d["caveats"][0]["detail"]) == ("gemini" in readers)


def test_an_open_question_nobody_read_a_pair_for_says_so():
    from backend.app.provenance import labels
    ctx = labels.Context("ultra-processed-foods-health", None, {})
    i = "openalex:W4401978892:f1"
    assert i not in ctx.fw_read
    why = labels.result_label(ctx, {"gap_type": "unfollowed_future_work", "slug": "x",
                                    "evidence_trail": [{"kind": "future_work", "id": i}]})
    assert "no model or person has read one" in why["why"]
