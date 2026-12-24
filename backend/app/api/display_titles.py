"""Plain display titles for open questions and disagreements, and the list of
study-specific notes.

  python -m backend.app.api.display_titles          # check: rule breaks fail; missing and stale titles are listed

data/titles/display_titles.json holds one hand-written title per record (by
Claude, in a build session: no API call). Every entry keeps the hash of the
exact text it was written from: an open question's sentence, or a
disagreement's two claims. The exporters use a title only while that hash
still matches; a new or changed record falls back to the wording it had
before, never to an invented question.

data/titles/study_notes.json lists next steps that are only the authors'
to-do for their one study or tool. They are not questions for the field, so
they leave the open questions (backend/app/api/retirement.py) and keep their
pages.

Both files are read by the exporters and written by nothing in the weekly
run. Deterministic; no LLM call.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from backend.app.config import REPO_ROOT

DIR = REPO_ROOT / "data" / "titles"
TITLES = DIR / "display_titles.json"
NOTES = DIR / "study_notes.json"
MAX_LEN = {"disagreement": 70, "open question": 90}
WRITTEN_BY = "Claude (AI), in session"
# Words a title may never use: a verdict, a winner, or a promise (plus the site's own jargon ban).
BANNED = ("genuine", "genuinely", "settled", "resolved", "confirmed", "validated", "really", "actually", "truly",
          "proven", "debunked", "wrong", "correct")


def source_text(card: dict) -> str | None:
    """The exact text a title is written from."""
    if card.get("a_text") is not None and card.get("b_text") is not None:
        return f"{card['a_text']}\n{card['b_text']}"
    for e in card.get("evidence_trail") or []:
        if e.get("kind") == "future_work" and e.get("text"):
            return e["text"]
    return None


def source_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def fw_anchor(card: dict) -> str | None:
    """The open question's record key (questions.anchor_of), from the card's own evidence."""
    for e in card.get("evidence_trail") or []:
        if e.get("kind") == "future_work" and e.get("id"):
            return f"fw:{e['id']}"
    return None


@lru_cache(maxsize=4)
def _entries(path: Path = TITLES) -> dict[str, dict]:
    return json.loads(path.read_text())["titles"] if path.exists() else {}


@lru_cache(maxsize=4)
def _by_anchor(path: Path = TITLES) -> dict[str, dict]:
    return {e["anchor"]: e for e in _entries(path).values()}


@lru_cache(maxsize=4)
def study_notes(path: Path = NOTES) -> dict[str, dict]:
    """Future-work item id -> its entry in study_notes.json."""
    return json.loads(path.read_text())["items"] if path.exists() else {}


def title_for(anchor: str | None, text: str | None, path: Path = TITLES) -> str | None:
    """The hand-written title for a record, or None when there is none or its source text has changed."""
    e = _by_anchor(path).get(anchor or "")
    return e["title"] if e and text and e["source_sha256"] == source_hash(text) else None


def for_open_question(card: dict) -> str | None:
    return title_for(fw_anchor(card), source_text(card))


def for_pair(library: str, card: dict) -> str | None:
    from backend.app.api.questions import anchor_of
    return title_for(anchor_of(library, {**card, "gap_type": "disagreement"}), source_text(card))


def problems(entries: dict[str, dict]) -> list[str]:
    """Every rule a title must keep, checked on the file itself."""
    from backend.app.api.language import jargon_hits
    from backend.app.api.questions import qid
    out, seen = [], {}
    for q, e in entries.items():
        t = e["title"]
        low = t.lower()
        if qid(e["anchor"]) != q:
            out.append(f"{q}: id does not belong to its anchor")
        if not t.endswith("?") or t.count("?") != 1:
            out.append(f"{q}: not one question: {t}")
        if len(t) > MAX_LEN[e["kind"]]:
            out.append(f"{q}: {len(t)} characters: {t}")
        if re.search(r"[\u2026\u2014]|\.\.\.", t) or t != " ".join(t.split()) or not (t[0].isupper() or t[0].isdigit()):
            out.append(f"{q}: cut, dashed or badly spaced: {t}")
        bad = [w for w in BANNED if re.search(rf"\b{w}\b", low)] + jargon_hits(t)
        if bad:
            out.append(f"{q}: banned {bad}: {t}")
        if low in seen:
            out.append(f"{q}: same title as {seen[low]}: {t}")
        seen[low] = q
    return out


def coverage(pub: Path | None = None) -> dict[str, list[str]]:
    """Listed open questions and disagreements without a usable title: never written, or written from an older text."""
    from backend.app.api.questions import KINDS, PUB, anchor_of, qid
    pub = pub or PUB
    missing, stale, used = set(), set(), set()
    for lib in json.loads((pub / "libraries.json").read_text())["libraries"]:
        d = pub / lib["snapshot_path"].removeprefix("/data").lstrip("/")
        for it in json.loads((d / "opportunities.json").read_text())["items"]:
            kind = KINDS.get(it["gap_type"])
            if kind not in MAX_LEN or (kind == "disagreement" and it.get("verdict") != "genuine"):
                continue
            card = json.loads((d / "opportunity" / f"{it['slug']}.json").read_text())
            a = anchor_of(lib["slug"], card)
            if a not in _by_anchor():
                missing.add(qid(a))
            elif title_for(a, source_text(card)) is None:
                stale.add(qid(a))
            else:
                used.add(qid(a))
    return {"titled": sorted(used), "missing": sorted(missing), "stale": sorted(stale)}


def main() -> int:
    bad = problems(_entries())
    c = coverage()
    print(f"display titles: {len(_entries())} written, {len(c['titled'])} in use, {len(study_notes())} study-specific notes")
    for k in ("missing", "stale"):
        print(f"{k}: {len(c[k])}" + (f" ({', '.join(c[k])})" if c[k] else ""))
    for b in bad:
        print(f"[FAIL] {b}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
