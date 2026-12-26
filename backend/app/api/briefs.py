"""Sample briefs, built from a library's existing published results only.

  python -m backend.app.api.briefs        # writes frontend/public/data/briefs/

A brief answers "what does this library say about <topic>?" by selecting,
with a fixed keyword rule, the library's LISTED results (disagreements
checked as genuine, open questions, recurring limitations; nothing set
aside, nothing retired) and the papers behind them. No LLM is called and
nothing is ranked here: the results keep the order and wording the
library already shows. A brief is a reading list with pointers, not a
review; its accuracy has not been measured.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
OUT = PUB / "briefs"

SAMPLES = [
    {"slug": "red-meat-and-health", "library": "diet-and-mortality",
     "question": "What does the diet and mortality library say about red and processed meat?",
     "keywords": [["red meat", "processed meat", "processed versus red", "meat"]]},
    {"slug": "social-media-and-teen-depression", "library": "social-media-teen-mental-health",
     "question": "What does the social media and adolescent mental health library say about social media use "
                 "and depression?",
     "keywords": [["social media", "social network", "sns"], ["depress"]]},
]

SHOWN = (None, "genuine")
KIND_ORDER = ["disagreement", "unfollowed_future_work", "unaddressed_limitation", "method_transfer"]


def _lib(slug: str) -> tuple[dict, Path]:
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    lib = next(l for l in libs if l["slug"] == slug)
    d = PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")
    return lib, d


def _matches(text: str, groups: list[list[str]]) -> bool:
    """Every group must match (topic AND outcome); any word within a group."""
    t = text.lower()
    return all(any(re.search(r"\b" + re.escape(k), t) for k in g) for g in groups)


def _paper_ids(card: dict) -> list[str]:
    ids = list(card.get("supporting_paper_ids") or []) + [card.get("a_paper_id"), card.get("b_paper_id")]
    ids += [p.get("paper_id") for p in card.get("supporting_papers") or [] if isinstance(p, dict)]
    ids += [e.get("paper_id") for e in card.get("evidence_trail") or [] if e.get("kind") == "paper"]
    return [i.rsplit(":", 1)[-1] for i in dict.fromkeys(i for i in ids if i)]


def build(sample: dict) -> dict:
    lib, d = _lib(sample["library"])
    items = json.loads((d / "opportunities.json").read_text())["items"]
    results, paper_ids = [], []
    for it in items:
        if it.get("verdict") not in SHOWN:
            continue
        card = json.loads((d / "opportunity" / f"{it['slug']}.json").read_text())
        if card.get("status_change"):
            continue
        c = card["consumer"]
        texts = [c.get("headline", ""), c.get("why", "") or "", card.get("a_text") or "", card.get("b_text") or ""]
        texts += [p.get("title") or "" for p in card.get("supporting_papers") or [] if isinstance(p, dict)]
        texts += [e.get("text") or "" for e in card.get("evidence_trail") or [] if e.get("kind") != "paper"]
        if not _matches(" ".join(texts), sample["keywords"]):
            continue
        pids = _paper_ids(card)
        results.append({"slug": it["slug"], "kind_id": c.get("kind_id"), "kind": c.get("kind"),
                        "headline": c.get("headline"), "strength": c.get("strength"), "papers": pids,
                        **{k: c[k] for k in ("headline_full", "title_by", "paper_words") if c.get(k)}})
        paper_ids += pids
    results.sort(key=lambda r: KIND_ORDER.index(r["kind_id"]) if r["kind_id"] in KIND_ORDER else 9)
    papers_all = {p["wid"]: p for p in json.loads((d / "papers.json").read_text())["items"]}
    cited = []
    for w in dict.fromkeys(paper_ids):
        p = papers_all.get(w)
        if p:
            cited.append({"wid": w, "title": p.get("title"), "year": p.get("year"),
                          "read_from": "abstract" if p.get("abstract_only") else "full text"})
    matching_papers = sorted(w for w, p in papers_all.items() if _matches(p.get("title") or "", sample["keywords"]))
    return {
        "slug": sample["slug"], "question": sample["question"], "library": lib["slug"],
        "library_name": lib["name"], "library_papers": len(papers_all),
        "not_advice_note": lib.get("not_advice_note"),
        "method": ("Selected from this library's listed results by a fixed keyword rule ("
                   + " AND ".join("(" + " or ".join(f"'{k}'" for k in g) + ")" for g in sample["keywords"])
                   + ") over each result's headline, "
                   "claims and paper titles. Nothing set aside is included. No language model was used to "
                   "write or rank anything in this brief."),
        "accuracy": "Accuracy not yet measured. Nobody has yet checked how often a brief like this misses or "
                    "misreads something; treat it as a reading list, not a review.",
        "results": results, "papers": cited,
        "other_matching_papers": len([w for w in matching_papers if w not in {c['wid'] for c in cited}]),
    }


def write(out: Path = OUT) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    briefs = [build(s) for s in SAMPLES]
    for b in briefs:
        (out / f"{b['slug']}.json").write_text(json.dumps(b, ensure_ascii=False))
    (out / "index.json").write_text(json.dumps({"items": [
        {"slug": b["slug"], "question": b["question"], "library": b["library"], "library_name": b["library_name"],
         "n_results": len(b["results"]), "n_papers": len(b["papers"])} for b in briefs]}, ensure_ascii=False))
    return briefs


if __name__ == "__main__":
    for b in write():
        print(f"{b['slug']}: {len(b['results'])} results, {len(b['papers'])} papers "
              f"(+{b['other_matching_papers']} more papers whose titles match)")
