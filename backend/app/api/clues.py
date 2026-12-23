"""Suggested next steps that are not open questions but still point somewhere.

Two lists per library, written to clues.json by multi_library_export:

  partly   a later paper in the library takes up part of the next step
           (an addressal labelled "partial", none labelled "addressed");
  too_few  the open-question rule cannot judge it: fewer later papers near
           its topic than docs/relationship-layer.md requires. It is NOT
           shown as open or unanswered.

Neither list is a result: nothing here is counted, ranked, given a page or a
question record. The rule itself lives in reasoning/scorers.py
(orphan_evaluation); this only sorts what it returns.
"""
from __future__ import annotations

from backend.app.reasoning.scorers import orphan_evaluation


def next_step_clues(corpus) -> dict:
    ev = orphan_evaluation(corpus)
    labels: dict[str, dict[str, list]] = {}
    for a in corpus.addressals:
        labels.setdefault(a.future_work_id, {}).setdefault(a.label, []).append(a)

    def paper(pid: str) -> dict:
        p = corpus.papers[pid]
        return {"wid": pid.split(":")[-1], "title": p.title, "year": p.year}

    partly, too_few = [], []
    for fw, meta in corpus.future_work:
        got = labels.get(fw.id, {})
        row = {"id": fw.id, "text": fw.text, "paper": paper(meta.paper_id)}
        if "partial" in got and "addressed" not in got:
            closest = sorted(got["partial"], key=lambda a: (-(a.similarity or 0), a.to_paper_id))
            by = [{**paper(a.to_paper_id), "found": a.addressing_element}
                  for a in closest if a.to_paper_id in corpus.papers and a.addressing_element]
            if by:
                partly.append({**row, "by": by})
        elif ev[fw.id]["rule"] == "too few later near papers":
            too_few.append({**row, "near": ev[fw.id]["near_later"]})
    def newest(r):
        return (-(r["paper"]["year"] or 0), r["id"])

    return {"schema_version": "1.0.0", "partly": sorted(partly, key=newest),
            "too_few": sorted(too_few, key=lambda r: (-r["near"], *newest(r)))}


__all__ = ["next_step_clues"]
