"""Source-level guards (no build needed): a record starts with its title and the papers' own words; status, dates, the
record id and "Why this status" come after them."""
from pathlib import Path

APP = Path(__file__).resolve().parents[3] / "frontend/app"


def _order(src: str, *marks: str) -> None:
    at = [src.index(m) for m in marks]
    assert at == sorted(at), list(zip(marks, at))


def test_a_question_record_puts_the_claims_straight_under_the_title():
    src = (APP / "q/[id]/page.tsx").read_text().split("return (\n    <article")[1]
    _order(src, "<h1 ", "<FaceOff ", "<PaperWords ", "<LibraryNote ", 'className="rec-status"', 'className="facts"',
           "Record <strong>{r.qid}</strong>", "Why this status", "How the two studies differ")
    assert "<CheckLink id={r.qid} />" in src


def test_a_result_page_puts_the_claims_straight_under_the_title():
    src = (APP / "gap/[slug]/GapDetailClient.tsx").read_text().split('className="detail-grid"')[1]
    _order(src, "<h1 ", 'id="disagreement"', "sameLib && lead", "<LibraryNote ", 'className="result-head"', "checkLink", 'id="why"')


def test_study_design_rows_with_no_value_for_either_paper_are_said_once():
    src = (APP / "q/[id]/page.tsx").read_text()
    assert "filled.map((row" in src and "No value for either paper: {blank.join" in src
    assert "rowSpan={filled.length}" in src      # a paper not read yet: one cell, not one per row
