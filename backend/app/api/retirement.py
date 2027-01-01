"""Retire, never remove (CLAUDE.md, "Add, never remove").

A result (gap card) or a paper that leaves a library keeps its public page.
The page gets a dated status line ("Status changed on <date>: <status>"),
the reason, and links to the papers that caused it. It drops out of the
result lists, the counts and the search index, but stays in the sitemap and
in the library's "Changed since" list (changes.json).

Statuses (deterministic, from the recorded data; never an LLM judgement):

  now addressed     an open question a later paper was judged to address
  partly addressed  the same, judged a partial answer
  study-specific note  a next step that is only the authors' own to-do for their
                    one study or tool (data/titles/study_notes.json, each with
                    its reason and date)
  merged            a paper merged into another record (docs/merge-policy.md),
                    or a result built on such a paper
  set aside         the result no longer meets its rule: method-transfer
                    candidates recomputed, too few later near papers, a paper
                    removed from the library by an owner decision
  no longer listed  no recorded rule explains it (also flagged UNEXPLAINED in
                    the weekly Issue); the page stays, the reason says so

The registry (data/domains/<slug>/reasoning/retired.json) is the record:
an item is recorded once, with the date it first left and its last public
record, and is re-emitted on every export, so a fresh build keeps the page.
An item that comes back into the library leaves the registry and is shown
as a result again.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

from backend.app.api import display_titles
from backend.app.config import REPO_ROOT

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

NOW_ADDRESSED, PARTLY_ADDRESSED, MERGED, SET_ASIDE, NO_LONGER_LISTED, STUDY_NOTE = (
    "now addressed", "partly addressed", "merged", "set aside", "no longer listed", "study-specific note")
STATUSES = (NOW_ADDRESSED, PARTLY_ADDRESSED, MERGED, SET_ASIDE, NO_LONGER_LISTED, STUDY_NOTE)


def today() -> str:
    """The date a status changes: RETIRE_DATE (tests, a run's own date) or
    today in India time (the project's clock)."""
    return os.environ.get("RETIRE_DATE") or dt.datetime.now(IST).date().isoformat()


def registry_path(slug: str, root: Path | None = None) -> Path:
    return (root or REPO_ROOT) / "data" / "domains" / slug / "reasoning" / "retired.json"


def load(slug: str, root: Path | None = None) -> dict:
    p = registry_path(slug, root)
    if p.exists():
        d = json.loads(p.read_text())
        d.setdefault("results", {})
        d.setdefault("papers", {})
        return d
    return {"results": {}, "papers": {}}


def save(slug: str, reg: dict, root: Path | None = None) -> bool:
    """Write the registry only when it holds something or already exists,
    and only when it changed (an export into a scratch folder, e.g. a test,
    leaves the repo's data untouched). Returns True if written."""
    p = registry_path(slug, root)
    if not p.exists() and not (reg["results"] or reg["papers"]):
        return False
    text = json.dumps({
        "note": "Results and papers that left this library. Their pages stay live with a dated status "
                "line (backend/app/api/retirement.py). Written by the export; never edit by hand.",
        "results": dict(sorted(reg["results"].items())),
        "papers": dict(sorted(reg["papers"].items())),
    }, indent=1, ensure_ascii=False) + "\n"
    if p.exists() and p.read_text() == text:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return True


# ---- the reasons (same rules as the weekly Issue: tools/grow/run_weekly.py) --

def _domain(slug: str, root: Path | None) -> Path:
    return (root or REPO_ROOT) / "data" / "domains" / slug


def _prelabel(slug: str, root: Path | None) -> dict:
    p = _domain(slug, root) / "prelabelled.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _removed(slug: str, root: Path | None) -> dict[str, dict]:
    return {r["wid"]: r for r in _prelabel(slug, root).get("removed", [])}


def _merged_into(slug: str, root: Path | None) -> dict[str, str]:
    """wid of a merged-away record -> wid of the record it was merged into."""
    out = {}
    for e in _prelabel(slug, root).get("entries", []):
        for m in e.get("merged_from") or []:
            src = m.get("wid") or m.get("openalex_id") if isinstance(m, dict) else m
            if src:
                out[str(src).rsplit("/", 1)[-1].rsplit(":", 1)[-1].upper()] = e["wid"]
    return out


def _fw_addressal(slug: str, fw_id: str, root: Path | None) -> dict | None:
    p = _domain(slug, root) / "reasoning" / "fw_addressals.jsonl"
    if not p.exists():
        return None
    hit = None
    for ln in p.read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("future_work_id") == fw_id and r.get("label") in ("addressed", "partial"):
                hit = r
    return hit


def _orphan_rule(slug: str, fw_id: str) -> dict | None:
    try:
        from backend.app.reasoning.library_corpus import load_library_corpus
        from backend.app.reasoning.scorers import orphan_evaluation
        return orphan_evaluation(load_library_corpus(slug)).get(fw_id)
    except Exception:  # noqa: BLE001  (no corpus: no rule can explain it)
        return None


def study_note(fw_id: str, root: Path | None = None) -> dict | None:
    """The entry of data/titles/study_notes.json for a next step that is only the authors' own to-do."""
    return display_titles.study_notes((root or REPO_ROOT) / "data" / "titles" / "study_notes.json").get(fw_id)


def left_out_reason(slug: str, fw_id: str, root: Path | None = None) -> str | None:
    """Why a next step was left out of the open questions after reading it."""
    note = study_note(fw_id, root)
    if note:
        return f"It is a study-specific note. {note['reason']}"
    p = _domain(slug, root) / "reasoning" / "fw_unclear.json"
    return json.loads(p.read_text())["items"].get(fw_id) if p.exists() else None


def _cause_withdrawn(slug: str, item_slug: str, rec: dict, root: Path | None) -> bool:
    """True when the page says a later paper took the question up, and that
    pair has since been read again and no longer counts."""
    m = re.search(r"-orphan-(openalex)-(w\d+)-(f\d+)$", item_slug)
    p = _domain(slug, root) / "reasoning" / "fw_addressals.jsonl"
    if not m or rec["status"] not in (PARTLY_ADDRESSED, NOW_ADDRESSED) or not p.exists():
        return False
    pair = (f"{m.group(1)}:{m.group(2).upper()}:{m.group(3)}", f"openalex:{rec['cause_paper_ids'][0]}")
    rows = (json.loads(ln) for ln in p.read_text().splitlines() if ln.strip())
    return any((r["future_work_id"], r["to_paper_id"]) == pair and r["label"] == "not_addressed" for r in rows)


LIMIT_REASON = ("It no longer meets the three-paper rule. Papers name the same limit in different ways, and the names "
                "were compared again: fewer than three independent papers here describe this limit in the same sense "
                "under this name.")


def limit_no_longer_met(slug: str, item_slug: str) -> bool:
    """True when a recurring limit left because the three-paper rule, run on
    the library as it is now, does not return its name."""
    m = re.search(r"-persist-(.+)$", item_slug)
    if not m:
        return False
    from backend.app.reasoning.library_corpus import load_library_corpus
    from backend.app.reasoning.scorers import score_persistent_limitations
    try:
        found = score_persistent_limitations(load_library_corpus(slug))
    except FileNotFoundError:      # no corpus: no rule can explain it
        return False
    return f"opp:persist:{m.group(1)}" not in {o.id for o in found}


def _wids(item_slug: str) -> list[str]:
    return [w.upper() for w in re.findall(r"w\d{5,}", item_slug.lower())]


def result_status(slug: str, item_slug: str, root: Path | None = None) -> dict:
    """{status, reason, cause_paper_ids} for a result that left the list."""
    wids = _wids(item_slug)
    m = re.search(r"-orphan-(openalex)-(w\d+)-(f\d+)$", item_slug)
    note = study_note(f"{m.group(1)}:{m.group(2).upper()}:{m.group(3)}", root) if m else None
    if note:                          # dated by the file: the day it was read, whenever the export runs
        return {"status": STUDY_NOTE, "cause_paper_ids": [m.group(2).upper()], "date": note["date"],
                "reason": f"{note['reason']} It is not a question the wider field could take up, so it is "
                          "no longer listed as an open question."}
    removed = _removed(slug, root)
    for w in wids:
        if w in removed:
            r = removed[w]
            return {"status": SET_ASIDE, "cause_paper_ids": [w],
                    "reason": f"One of its papers ({w}) was removed from the library on {r.get('decided_on')} "
                              f"by an owner decision: {r.get('reason')}."}
    merged = _merged_into(slug, root)
    for w in wids:
        if w in merged:
            return {"status": MERGED, "cause_paper_ids": [w, merged[w]],
                    "reason": f"Its paper {w} was merged into {merged[w]}, another record of the same work; "
                              "the result now counts under that record."}
    m = re.search(r"-orphan-(openalex)-(w\d+)-(f\d+)$", item_slug)
    if m:
        fw = f"{m.group(1)}:{m.group(2).upper()}:{m.group(3)}"
        a = _fw_addressal(slug, fw, root)
        if a:
            to = a["to_paper_id"].rsplit(":", 1)[-1]
            partial = a.get("label") == "partial"
            return {"status": PARTLY_ADDRESSED if partial else NOW_ADDRESSED,
                    "cause_paper_ids": [to, m.group(2).upper()],
                    "reason": f"A later paper in the library, {to}, was judged to "
                              f"{'partly address' if partial else 'address'} this open question, "
                              "so it is no longer listed as open."}
        why = left_out_reason(slug, fw, root)
        if why:
            return {"status": SET_ASIDE, "cause_paper_ids": [m.group(2).upper()],
                    "reason": f"This next step was left out of the open questions. {why}"}
        ev = _orphan_rule(slug, fw)
        if ev and not ev.get("shown") and ev.get("rule") == "too few later near papers":
            return {"status": SET_ASIDE, "cause_paper_ids": [m.group(2).upper()],
                    "reason": "It no longer meets the open-question rule: too few later papers on the same "
                              f"topic ({ev.get('near_later')}) to say it was left unanswered."}
        if ev and not ev.get("shown") and ev.get("rule") == "not open long enough":
            return {"status": SET_ASIDE, "cause_paper_ids": [m.group(2).upper()],
                    "reason": f"It no longer meets the open-question rule: open {ev.get('full_years')} full years, minimum 2."}
    elif re.search(r"-hole-w\d+-w\d+$", item_slug):
        from backend.app.reasoning import stable_holes
        left = stable_holes.left_reason(slug, item_slug, domains=(root or REPO_ROOT) / "data" / "domains")
        if left:
            return {"status": SET_ASIDE, "cause_paper_ids": left.get("cause_paper_ids") or wids,
                    "reason": f"The evidence for this method-transfer lead no longer holds: {left['reason']}."}
        return {"status": SET_ASIDE, "cause_paper_ids": wids,
                "reason": "Method-transfer leads are recomputed from the library's paper clusters whenever "
                          "papers are added. With the library's current papers, this pair is no longer a lead."}
    elif limit_no_longer_met(slug, item_slug):
        return {"status": SET_ASIDE, "cause_paper_ids": wids, "reason": LIMIT_REASON}
    return {"status": NO_LONGER_LISTED, "cause_paper_ids": wids,
            "reason": "This result is no longer in the list and no recorded rule explains why yet. "
                      "It is under review; this page stays."}


def paper_status(slug: str, wid: str, root: Path | None = None) -> dict:
    removed = _removed(slug, root)
    if wid in removed:
        r = removed[wid]
        return {"status": SET_ASIDE, "cause_paper_ids": [wid],
                "reason": f"Removed from the library on {r.get('decided_on')} by an owner decision: "
                          f"{r.get('reason')}."}
    merged = _merged_into(slug, root)
    if wid.upper() in merged:
        return {"status": MERGED, "cause_paper_ids": [merged[wid.upper()]],
                "reason": f"Merged into {merged[wid.upper()]}, another record of the same work."}
    return {"status": NO_LONGER_LISTED, "cause_paper_ids": [],
            "reason": "This paper is no longer in the library and no recorded rule explains why yet. "
                      "It is under review; this page stays."}


# ---- the export step --------------------------------------------------------

def status_block(rec: dict) -> dict:
    return {"date": rec["date"], "status": rec["status"], "reason": rec["reason"],
            "cause_paper_ids": rec.get("cause_paper_ids", [])}


def _current_caveats(rec: dict, library_papers: int | None) -> dict:
    """A retired card's caveats describe the library as it is NOW (its size
    changes as it grows); everything else stays as it was."""
    c = rec.get("consumer")
    if library_papers is None or not isinstance(c, dict) or not c.get("caveats") or "caveats" not in rec:
        return rec
    from backend.app.api import language as lang_mod
    return {**rec, "library_papers": library_papers,
            "consumer": {**c, "caveats": lang_mod.caveats_for({**rec, "library_papers": library_papers})}}


def retire_dir(slug: str, directory: Path, keep: set[str], kind: str, *,
               reg: dict, root: Path | None = None, library_papers: int | None = None) -> list[str]:
    """In an export directory (opportunity/ or paper/): every file whose item
    is not in `keep` is retired instead of deleted. Records new departures
    (with the file's last public record), re-emits every retired item, and
    drops items that came back. Returns the retired stems."""
    bucket = reg["results" if kind == "result" else "papers"]
    for stem in list(bucket):
        if f"{stem}.json" in keep:
            bucket.pop(stem)                      # back in the library: shown as active again
    for f in sorted(directory.glob("*.json")):
        if f.name in keep or f.stem in bucket:
            continue
        rec = json.loads(f.read_text())
        rec.pop("status_change", None)
        st = result_status(slug, f.stem, root) if kind == "result" else paper_status(slug, f.stem, root)
        bucket[f.stem] = {"date": today(), **st, "record": rec}
    for stem, r in bucket.items():
        if kind == "result" and r["status"] == NO_LONGER_LISTED:   # under review: say why once a rule explains it
            st = result_status(slug, stem, root)
            if st["status"] != NO_LONGER_LISTED:
                r.update(st)
        elif kind == "result" and _cause_withdrawn(slug, stem, r, root):
            r.update({"date": today(), **result_status(slug, stem, root)})
        rec = _current_caveats(r["record"], library_papers) if kind == "result" else r["record"]
        out = {**rec, "status_change": status_block(r)}
        (directory / f"{stem}.json").write_text(json.dumps(out))
    return sorted(bucket)


def changes(slug: str, reg: dict) -> dict:
    """changes.json: the library's "Changed since" list, newest first."""
    items = []
    for stem, r in reg["results"].items():
        c = r["record"].get("consumer") or {}
        items.append({"kind": "result", "slug": stem, "headline": c.get("headline") or stem,
                      **({"headline_full": c["headline_full"]} if c.get("headline_full") else {}),
                      "result_kind": c.get("kind"), **status_block(r)})
    for wid, r in reg["papers"].items():
        items.append({"kind": "paper", "wid": wid, "headline": r["record"].get("title") or wid,
                      **status_block(r)})
    items.sort(key=lambda x: (x["date"], x.get("slug") or x.get("wid")), reverse=True)
    return {"library": slug, "since": "2026-12-07", "items": items}
