"""Plain question titles (data/titles/) for open questions and disagreements, and the study-specific notes:
hand-written, tied to the exact text they were written from, read by the exporters and rewritten by nothing.
A record without a title (a new one from the weekly run) falls back to its old wording and never fails a run."""
from __future__ import annotations

import copy
import json
import re
from collections import Counter

import pytest

from backend.app.api import contradiction_audit, display_titles as D, language
from backend.app.api import questions as Q
from backend.app.api import retirement as rt
from backend.app.api.contradiction_titles import VERDICT_WORDS
from backend.app.config import REPO_ROOT

TITLES = json.loads(D.TITLES.read_text())["titles"]
NOTES = json.loads(D.NOTES.read_text())


def test_every_title_is_one_short_unique_neutral_question():
    assert D.problems(TITLES) == []
    assert set(VERDICT_WORDS) <= set(D.BANNED)
    for e in TITLES.values():
        assert e["title"].endswith("?") and len(e["title"]) <= (70 if e["kind"] == "disagreement" else 90)
        assert e["written_by"] == "Claude (AI), in session" and re.fullmatch(r"\d{4}-\d\d-\d\d", e["date"])
        assert e["version"] >= 1 and re.fullmatch(r"[0-9a-f]{64}", e["source_sha256"]) and e["results"]
    assert len({e["title"].lower() for e in TITLES.values()}) == len(TITLES)


@pytest.mark.parametrize("bad", ["No question mark", "Is it cut off\u2026?", "Is this really so?", "Is this genuine?",
                                 "Is it the corpus?", "Is it " + "very " * 14 + "long?", "Is it one? Or two?"])
def test_the_rules_catch_a_bad_title(bad):
    q, e = next((q, e) for q, e in TITLES.items() if e["kind"] == "disagreement")
    assert D.problems({q: {**e, "title": bad}})


def test_the_records_listed_on_2026_12_24_are_all_covered():
    """The 348 open questions and 216 disagreements of that day. Titles are added or rewritten, never dropped.
    Records found later may have none, and a changed text puts its title out of use: the check command lists both
    (python -m backend.app.api.display_titles). Neither may stop a weekly run, so neither is asserted here."""
    kinds = Counter(e["kind"] for e in TITLES.values())
    assert kinds["open question"] >= 348 and kinds["disagreement"] >= 216


def _card(kind):
    """The first published record whose title is in use (a library that grows may re-read a paper or answer a question)."""
    for _, e in sorted(TITLES.items()):
        f = Q.PUB / "library" / e["library"] / "opportunity" / f"{e['results'][0]}.json"
        if e["kind"] == kind and e["library"] != "llm-calibration" and f.exists():
            card = json.loads(f.read_text())
            if not card.get("status_change") and D.source_hash(D.source_text(card)) == e["source_sha256"]:
                return e, card
    pytest.skip("no published record of this kind has a title in use")


def test_an_open_question_shows_its_title_and_the_papers_own_words():
    e, card = _card("open question")
    c = language.consumer_card(card)
    assert c["headline"] == e["title"] and c["title_by"] == "ai" and c["headline_is_quoted"] is False
    assert c["paper_words"] == " ".join(D.source_text(card).split())
    # a changed sentence, or a new question: the old wording, as a quotation, and no title mark
    for change in ("text", "id"):
        other = copy.deepcopy(card)
        for t in other["evidence_trail"]:
            if t["kind"] == "future_work":
                t[change] += " more" if change == "text" else "99"
        c = language.consumer_card(other)
        assert c["headline_is_quoted"] is True and not c["headline"].endswith("?")
        assert "title_by" not in c and "paper_words" not in c


def test_a_disagreement_shows_its_title_only_while_both_claims_match():
    e, card = _card("disagreement")
    pair = {k: card[k] for k in ("a_paper_id", "b_paper_id", "a_text", "b_text")}
    (hit,) = contradiction_audit.attach_verdicts(e["library"], [pair])
    assert hit["display_title"] == e["title"] and "display_title" not in hit["audit"]
    (miss,) = contradiction_audit.attach_verdicts(e["library"], [{**pair, "b_text": pair["b_text"] + " more"}])
    assert "display_title" not in miss


def test_the_exporter_uses_the_titles_and_the_weekly_run_writes_neither_file():
    src = (REPO_ROOT / "backend/app/api/multi_library_export.py").read_text()
    assert 'c.get("display_title") or make_title(' in src
    weekly = (REPO_ROOT / "tools/grow/run_weekly.py").read_text()
    regen = weekly.split("def regenerate()")[1].split("\ndef ")[0]
    assert "backend.app.api.multi_library_export" in regen and "backend.app.api.questions" in regen
    # one module knows the files, and it only reads them
    names = ("display_titles.json", "study_notes.json", "data/titles")
    for f in [*(REPO_ROOT / "backend/app").rglob("*.py"), *(REPO_ROOT / "tools").rglob("*.py")]:
        if "node_modules" in f.parts:
            continue
        text = f.read_text()
        if f.name == "display_titles.py":
            assert "write_text" not in text and not re.search(r"open\([^)]*[\"'][wa]", text)
        elif any(n in text for n in names) or "study_notes" in text:
            assert not re.search(r"(TITLES|NOTES)\.write_text|dump\([^)]*study_notes", text), f


def test_the_record_carries_who_wrote_the_title_and_the_papers_words():
    con = {"headline": "Is it so?", "title_by": "ai", "paper_words": "Study it."}
    assert Q._written_title(con) == {"title_by": "ai", "paper_words": "Study it."} and Q._written_title({}) == {}
    prev = {"title": "Study it.", "title_full": "Study it, all.", "verdict": None, "listed": True}
    assert Q._left(prev, None) == {**prev, "listed": False} == Q._left(prev, {"title": "x"})
    assert Q._left(prev, {"title": "Is it so?", "title_by": "ai", "paper_words": "Study it.", "listed": False}) == {
        "title": "Is it so?", "title_by": "ai", "paper_words": "Study it.", "verdict": None, "listed": False}
    a = {"library": "lib", "kind": "open question", "slug": "s", "title": "Study it.", "papers": ["W1"], "verdict": None}
    # a new title alone is no event: the record is the same question
    assert Q.diff_events("d", {**a, "listed": True}, {**a, "title": "Is it so?", "title_by": "ai"}, source="x") == []


def test_study_specific_notes_leave_the_open_questions_with_a_date_and_a_reason():
    from backend.app.reasoning import library_corpus as L
    items = NOTES["items"]
    assert items and not set(items) & set(NOTES["not_applied"]["items"])
    for fw, n in items.items():
        assert n["reason"].endswith(".") and n["date"] == "2026-12-24" and n["qid"] == Q.qid(f"fw:{fw}")
        assert n["library"] != "llm-calibration"            # frozen: its exporter does not retire
        assert fw in L.fw_unclear(n["library"])             # never evaluated as an open question
        for slug in n["results"]:
            st = rt.result_status(n["library"], slug)
            assert st["status"] == rt.STUDY_NOTE == "study-specific note" and st["date"] == n["date"]
            assert n["reason"] in st["reason"] and st["cause_paper_ids"] == [fw.split(":")[1]]
            rec = rt.load(n["library"])["results"][slug]    # recorded, with its page kept
            assert (rec["status"], rec["date"]) == (rt.STUDY_NOTE, n["date"]) and rec["record"]["consumer"]["paper_words"]
    for fw, n in NOTES["not_applied"]["items"].items():
        assert n["library"] == "llm-calibration" and fw not in L.fw_unclear(n["library"])


def test_a_study_specific_note_keeps_its_page_and_its_own_date(tmp_path, monkeypatch):
    monkeypatch.setenv("RETIRE_DATE", "2027-02-01")          # a later export run
    fw, n = next(iter(NOTES["items"].items()))
    slug = n["results"][0]
    (tmp_path / f"{slug}.json").write_text(json.dumps({"slug": slug, "consumer": {"headline": "H"}}))
    reg = {"results": {}, "papers": {}}
    rt.retire_dir(n["library"], tmp_path, set(), "result", reg=reg)
    page = json.loads((tmp_path / f"{slug}.json").read_text())
    assert page["status_change"]["date"] == "2026-12-24" and page["status_change"]["status"] == "study-specific note"
    assert rt.changes(n["library"], reg)["items"][0]["slug"] == slug
