"""Evidence matrix: papers against findings, per library, from existing data.

  python -m backend.app.api.matrix        # writes matrix.json into every library's snapshot

A row is a paper, a column is a LISTED result (retired and set-aside items
are excluded), a cell says how the paper relates to that finding:

  supports          the finding rests on this paper: it reports the recurring
                    problem, raises the open question, or is one side of a
                    method-transfer lead
  conflicts         the paper is one side of a disagreement (its claim
                    conflicts with the other paper's)
  partly addresses  a later paper judged to partly address an open question
                    (fw_addressals.jsonl, label "partial")

Every cell comes from a field already on the result card or in the
recorded addressal verdicts. Nothing is inferred, scored or ranked here,
and no LLM is called.

Text read: each paper says whether it was read in full or from the abstract only (`abstract_only`), and
each finding counts its papers and how many of them were read in full (`n_papers`, `n_fulltext`).
`is_oa` (a free copy exists, per OpenAlex) is a different fact and is shown apart.
"""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
SHOWN = (None, "genuine")
SUPPORTS, CONFLICTS, PARTLY = "supports", "conflicts", "partly addresses"


def _w(pid: str | None) -> str | None:
    return pid.rsplit(":", 1)[-1].rsplit("/", 1)[-1].upper() if pid else None


def _partials(slug: str) -> dict[str, list[str]]:
    """future-work id -> later papers judged to partly address it."""
    p = REPO_ROOT / "data" / "domains" / slug / "reasoning" / "fw_addressals.jsonl"
    out: dict[str, list[str]] = {}
    if p.exists():
        for ln in p.read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                if r.get("label") == "partial":
                    out.setdefault(r["future_work_id"], []).append(_w(r["to_paper_id"]))
    return out


def cells_for(card: dict, partials: dict[str, list[str]]) -> dict[str, str]:
    """{wid: mark} for one result card."""
    kind = (card.get("consumer") or {}).get("kind_id")
    out: dict[str, str] = {}
    if kind == "disagreement":
        for p in (card.get("a_paper_id"), card.get("b_paper_id")):
            if _w(p):
                out[_w(p)] = CONFLICTS
    elif kind == "unfollowed_future_work":
        fw = next((e for e in card.get("evidence_trail") or [] if e.get("kind") == "future_work"), None)
        if fw and _w(fw.get("paper_id")):
            out[_w(fw["paper_id"])] = SUPPORTS
            for w in partials.get(fw.get("id") or "", []):
                out.setdefault(w, PARTLY)
    else:   # recurring limitation, method-transfer lead
        for p in card.get("supporting_paper_ids") or []:
            if _w(p):
                out[_w(p)] = SUPPORTS
    return out


def build(lib_dir: Path, slug: str) -> dict:
    items = json.loads((lib_dir / "opportunities.json").read_text())["items"]
    papers = {p["wid"]: p for p in json.loads((lib_dir / "papers.json").read_text())["items"]}
    partials = _partials(slug)
    findings, cells = [], []
    for it in items:
        if it.get("verdict") not in SHOWN:
            continue
        f = lib_dir / "opportunity" / f"{it['slug']}.json"
        card = json.loads(f.read_text())
        if card.get("status_change"):
            continue
        c = card.get("consumer") or {}
        findings.append({"slug": it["slug"], "headline": c.get("headline"), "kind_id": c.get("kind_id"),
                         **({"headline_full": c["headline_full"]} if c.get("headline_full") else {})})
        for w, mark in cells_for(card, partials).items():
            if w in papers:
                cells.append({"wid": w, "finding": it["slug"], "mark": mark})
    used = sorted({c["wid"] for c in cells}, key=lambda w: (-(papers[w].get("year") or 0), w))
    # Text read, per finding: how many of its papers were read in full (the rest from the abstract only).
    for f in findings:
        ws = {c["wid"] for c in cells if c["finding"] == f["slug"]}
        f["n_papers"] = len(ws)
        f["n_fulltext"] = sum(1 for w in ws if papers[w].get("abstract_only") is False)
    return {
        "library": slug,
        "marks": {SUPPORTS: "The finding rests on this paper: it reports the problem, raises the question, "
                            "or is one side of the method lead.",
                  CONFLICTS: "This paper is one side of a disagreement: its claim conflicts with the other paper's.",
                  PARTLY: "A later paper judged to partly address the open question."},
        "findings": findings,
        "papers": [{"wid": w, "title": papers[w].get("title"), "year": papers[w].get("year"),
                    "abstract_only": papers[w].get("abstract_only"), "is_oa": papers[w].get("is_oa")}
                   for w in used],
        "cells": cells,
    }


def write_all(pub: Path = PUB) -> list[tuple[str, int, int, int]]:
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    out = []
    for lib in libs:
        d = pub if lib["snapshot_path"] == "/data" else pub / lib["snapshot_path"].removeprefix("/data/")
        m = build(d, lib["slug"])
        (d / "matrix.json").write_text(json.dumps(m, ensure_ascii=False))
        out.append((lib["slug"], len(m["papers"]), len(m["findings"]), len(m["cells"])))
    return out


if __name__ == "__main__":
    for slug, p, f, c in write_all():
        print(f"{slug}: {p} papers x {f} findings, {c} marked cells")
