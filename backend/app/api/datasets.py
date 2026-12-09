"""Shared-data counts: "N papers, M distinct datasets" per library, with the
papers per dataset, from the dataset or cohort names the extraction recorded
(methodologies[].datasets) and, where the study-design pass ran, the names
in study-design v1 `datasets` (status "reported": the model quoted the
sentence and code checked the quote against the paper text).

  python -m backend.app.api.datasets    # writes frontend/public/data/library/<slug>/datasets.json

Grouping is by spelling only and deliberately cautious: case, punctuation,
a trailing abbreviation in brackets, and the words "dataset"/"data set" are
ignored; nothing else is merged (so "Adult" and "Adult Income" stay apart:
counting two names for one dataset is the safer error than merging two
datasets). Literature databases used to search for papers (PubMed, Embase,
Scopus, ...) are not datasets of the study and are listed separately.
Deterministic; no LLM.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
STUDYDESIGN = REPO_ROOT / "data" / "studydesign"
SEARCH_SOURCES = {"pubmed", "medline", "embase", "scopus", "web of science", "psycinfo", "cinahl", "google scholar",
                  "cochrane library", "cochrane central register of controlled trials", "central", "eric",
                  "ieee xplore", "acm digital library", "arxiv", "dblp", "semantic scholar", "openalex",
                  "proquest", "jstor", "lilacs", "sportdiscus", "psycarticles", "socindex", "ebsco",
                  "cochrane database of systematic reviews", "clinicaltrials.gov"}


def key(name: str) -> str:
    k = name.lower()
    k = re.sub(r"\s*\([^)]*\)\s*$", "", k)                 # trailing "(NHS)"
    k = re.sub(r"[’'`]", "", k)
    k = re.sub(r"\b(data ?set|dataset)\b", "", k)
    k = re.sub(r"[^a-z0-9]+", " ", k).strip()
    return k


def _libs() -> list[tuple[str, Path]]:
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    return [(l["slug"], PUB if l["snapshot_path"] == "/data" else PUB / l["snapshot_path"].removeprefix("/data/"))
            for l in libs]


def studydesign_names(slug: str | None, wid: str, root: Path | None = None) -> set[str]:
    """Dataset names from the paper's study-design record, if it has one."""
    if not slug:
        return set()
    f = (root or STUDYDESIGN) / slug / f"{wid}.json"
    if not f.exists():
        return set()
    ds = (json.loads(f.read_text()).get("fields") or {}).get("datasets") or {}
    if ds.get("status") != "reported":
        return set()
    return {x.strip() for x in ds.get("value") or [] if isinstance(x, str) and x.strip()}


def library(d: Path, slug: str | None = None, sd_root: Path | None = None) -> dict:
    groups: dict[str, dict] = defaultdict(lambda: {"variants": defaultdict(int), "papers": set()})
    sources: dict[str, set] = defaultdict(set)
    described: set = set()
    papers = with_ds = 0
    for f in sorted((d / "paper").glob("*.json")) if (d / "paper").exists() else []:
        p = json.loads(f.read_text())
        papers += 1
        wid = p.get("wid") or f.stem
        names = {x.strip() for m in p.get("methodologies") or [] for x in m.get("datasets") or [] if x and x.strip()}
        names |= studydesign_names(slug, wid, sd_root)
        got = False
        for n in names:
            k = key(n)
            if not k:
                continue
            if k in SEARCH_SOURCES:
                sources[k].add(wid)
                continue
            if re.match(r"^\d", n) or len(n.split()) > 8 or not re.search(r"[A-Z]", n):
                # a description of a sample ("large cohort studies"), not a name: names carry a capital
                described.add(wid)
                continue
            g = groups[k]
            g["variants"][n] += 1
            g["papers"].add(wid)
            got = True
        with_ds += got
    rows = []
    for k, g in groups.items():
        name = sorted(g["variants"].items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]
        rows.append({"name": name, "key": k, "variants": sorted(g["variants"]), "papers": sorted(g["papers"])})
    rows.sort(key=lambda r: (-len(r["papers"]), r["name"].lower()))
    return {"papers": papers, "papers_naming_a_dataset": with_ds, "distinct_datasets": len(rows),
            "shared_datasets": sum(1 for r in rows if len(r["papers"]) > 1), "datasets": rows,
            "search_sources": [{"name": k, "papers": sorted(v)} for k, v in sorted(sources.items())],
            "papers_describing_an_unnamed_sample": len(described),
            "note": "Dataset and cohort names as the extraction recorded them (and, where it ran, the "
                    "study-design pass), grouped by spelling only. "
                    "Literature databases used to find papers are listed separately, and descriptions of a "
                    "sample (not a name) are left out; neither is counted."}


def main() -> int:
    for slug, d in _libs():
        out = library(d, slug)
        (d / "datasets.json").write_text(json.dumps(out, ensure_ascii=False))
        print(f"{slug}: {out['papers']} papers, {out['distinct_datasets']} distinct datasets "
              f"({out['shared_datasets']} used by more than one paper)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
