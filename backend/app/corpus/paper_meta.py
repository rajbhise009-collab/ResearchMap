"""Authors and open-access status for every live paper, from OpenAlex (free).

The store, `data/openalex_meta.json`, is committed so a fresh checkout, CI and the weekly runner all
publish the same values without fetching anything. The export only reads it (never the network);
`fill` adds the papers it does not hold yet.

  python -m backend.app.corpus.paper_meta fill        # local full records first, then OpenAlex for the rest
  python -m backend.app.corpus.paper_meta check       # how many live papers have no entry (no network)

Sources, in order, for a paper the store does not hold:
  1. the local full fetch (`data/domains/<slug>/snowball.json`, gitignored) when it has `open_access`;
  2. OpenAlex: `/works?filter=openalex_id:W1|W2|...&select=id,authorships,open_access`, 50 ids per
     call (a list call, 1 credit each), with the key from OPENALEX_API_KEY (the polite-pool mailto
     was retired on 2026-02-13).
A paper OpenAlex does not return is recorded as not found, so it is not asked for again.

Papers a weekly run adds later carry `open_access` and `authorships` in their slim record
(`records.slim()` keeps both), so the export falls back to that record when the store has no entry.

Nothing here is inferred: names are OpenAlex's display names in OpenAlex's order, and the open-access
fields are OpenAlex's `is_oa`, `oa_status` and `oa_url`. "Open access" says a free copy exists
somewhere; it is not what ResearchMap read (that is `input_source`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
from pathlib import Path

from backend.app.config import REPO_ROOT

STORE = REPO_ROOT / "data" / "openalex_meta.json"
LINK_FIXES = REPO_ROOT / "data" / "link_fixes.json"      # dead free-copy links and what replaced them
MANIFEST = REPO_ROOT / "data" / "live_samples" / "expanded_corpus_manifest.json"
DOMAINS = REPO_ROOT / "data" / "domains"
MAX_AUTHORS = 50          # names kept per paper; n_authors keeps the true count
CHUNK = 50                # ids per OpenAlex list call
EXCERPT_MAX = 220         # characters of abstract shown under a search row


def wid(x: str | None) -> str:
    return (x or "").rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1].upper()


def _names(authorships: list[dict] | None) -> list[str]:
    out = []
    for a in authorships or []:
        n = (((a or {}).get("author") or {}).get("display_name") or "").strip()
        if n:
            out.append(n)
    return out


def _oa(oa: dict | None) -> dict | None:
    if not isinstance(oa, dict) or "is_oa" not in oa:
        return None
    return {"is_oa": bool(oa.get("is_oa")), "oa_status": oa.get("oa_status") or None,
            "oa_url": oa.get("oa_url") or None}


def entry_from_record(rec: dict) -> dict:
    """What the store keeps for one OpenAlex record."""
    names = _names(rec.get("authorships"))
    return {"authors": names[:MAX_AUTHORS], "n_authors": len(names), "open_access": _oa(rec.get("open_access"))}


def load() -> dict[str, dict]:
    return json.loads(STORE.read_text())["works"] if STORE.exists() else {}


def save(works: dict[str, dict]) -> None:
    STORE.write_text(json.dumps({
        "note": "Authors and open-access status from OpenAlex (backend/app/corpus/paper_meta.py). "
                "Open access means a free copy exists; it is not what ResearchMap read.",
        "works": {k: works[k] for k in sorted(works)}}, ensure_ascii=False, indent=0, separators=(",", ":")) + "\n")


def live_papers() -> dict[str, str]:
    """{wid: library slug} for every paper of every built library."""
    from backend.app.api import registry
    out: dict[str, str] = {}
    for lib in registry.built():
        slug = lib["slug"]
        if slug == "llm-calibration":
            recs = json.loads(MANIFEST.read_text())["records"] if MANIFEST.exists() else []
            for r in recs:
                out.setdefault(wid(r.get("openalex_id") or r.get("paper_id")), slug)
        else:
            pre = DOMAINS / slug / "prelabelled.json"
            if pre.exists():
                for e in json.loads(pre.read_text())["entries"]:
                    out.setdefault(wid(e["wid"]), slug)
    out.pop("", None)
    return out


def _doi(x: str | None) -> str:
    x = (x or "").strip().lower()
    for pre in ("https://doi.org/", "http://doi.org/", "doi:"):
        if x.startswith(pre):
            x = x[len(pre):]
    return x


def live_dois() -> dict[str, str]:
    """{wid: doi} where the corpus records one (used only for ids OpenAlex no longer returns)."""
    out: dict[str, str] = {}
    if MANIFEST.exists():
        for r in json.loads(MANIFEST.read_text())["records"]:
            if r.get("doi"):
                out[wid(r.get("openalex_id") or r.get("paper_id"))] = r["doi"]
    for pre in DOMAINS.glob("*/prelabelled.json"):
        for e in json.loads(pre.read_text())["entries"]:
            if e.get("doi"):
                out.setdefault(wid(e["wid"]), e["doi"])
    return out


def _slim_records(slug: str) -> dict[str, dict]:
    p = DOMAINS / slug / "records.slim.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text())
    return {wid(r.get("id")): r for r in d["records"] + d.get("rejected_records", [])}


_SLIM_CACHE: dict[str, dict[str, dict]] = {}


@functools.cache
def _link_fixes() -> dict[str, dict]:
    return json.loads(LINK_FIXES.read_text())["links"] if LINK_FIXES.exists() else {}


def _working(w: str, url: str | None) -> str | None:
    """The link to publish: a checked replacement (or none) while OpenAlex still gives the dead one."""
    fix = _link_fixes().get(w)
    return fix["now"] if fix and url == fix["was"] else url


def for_paper(paper_wid: str, slug: str | None = None, store: dict[str, dict] | None = None) -> dict:
    """Published fields for one paper: authors, n_authors, is_oa, oa_status, oa_url. Missing values are
    None (the page says "not recorded"), never guessed."""
    w = wid(paper_wid)
    ent = (store if store is not None else load()).get(w)
    if (ent is None or ent.get("not_found")) and slug and slug != "llm-calibration":
        if slug not in _SLIM_CACHE:
            _SLIM_CACHE[slug] = _slim_records(slug)
        rec = _SLIM_CACHE[slug].get(w)
        if rec is not None:
            ent = entry_from_record(rec)
    ent = ent or {}
    oa = ent.get("open_access") or {}
    names = ent.get("authors")
    return {"authors": names if names else None, "n_authors": ent.get("n_authors") if names else None,
            "is_oa": oa.get("is_oa"), "oa_status": oa.get("oa_status"), "oa_url": _working(w, oa.get("oa_url"))}


def summary(meta: dict) -> dict:
    """The short form for list rows (papers.json): the first three names and the count."""
    names = meta.get("authors")
    return {"authors": names[:3] if names else None, "n_authors": meta.get("n_authors"),
            "is_oa": meta.get("is_oa"), "oa_status": meta.get("oa_status")}


SD_DIR = REPO_ROOT / "data" / "studydesign"
SD_SHOWN = ("design", "population", "sample_size", "follow_up", "exposure_or_intervention", "outcome_definition",
            "measurement")


def study_design(slug: str, paper_wid: str, sd_dir: Path = SD_DIR) -> dict | None:
    """The study-design fields (schema study-design-v1) for one paper, as published: value, the sentence it
    was copied from, and its status. "reported" means code found the quoted sentence in the text the model
    was given; a value whose quote was not found was not accepted (status "not reported", with the reason).
    None when the study-design pass has not run on this paper. Pipeline bookkeeping is not published."""
    p = sd_dir / slug / f"{wid(paper_wid)}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    f = d.get("fields") or {}
    fields = {}
    for k in SD_SHOWN:
        v = f.get(k)
        if not isinstance(v, dict):
            continue
        fields[k] = {"value": v.get("value"), "source_sentence": v.get("source_sentence"),
                     "status": v.get("status"), **({"note": v["note"]} if v.get("note") else {})}
    return {"schema_version": d.get("schema_version"), "input_source": d.get("input_source"), "fields": fields}


_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")
# An abstract that opens with publisher or disclosure boilerplate gets no excerpt.
_BOILER = re.compile(r"^(potential )?conflicts? of interest|^(funding|disclosures?|copyright)\b|^©|^this (article|is an "
                     r"open access)|^all rights reserved", re.I)
_LABEL = re.compile(r"^\s*(abstract|summary|background|objectives?|introduction|importance|purpose|context|aims?|"
                    r"rationale)\s*[:.\-–—]?\s+", re.I)


def excerpt(abstract: str | None, limit: int = EXCERPT_MAX) -> str | None:
    """The opening of the abstract, whole sentences while they fit, else cut at a word with an ellipsis.
    Copied text only; nothing is summarised."""
    if not abstract:
        return None
    text = _LABEL.sub("", " ".join(abstract.split()))
    if not text:
        return None
    if _BOILER.match(text):      # the stored abstract opens with a disclosure or a notice: no excerpt rather than that
        return None
    sents = _SENT.split(text)
    out = ""
    for s in sents:
        if len(out) + len(s) + (1 if out else 0) > limit:
            break
        out = f"{out} {s}" if out else s
    if out:
        return out
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:–—- ")
    return cut + "…"


def _local_full(slug: str, root: Path = DOMAINS) -> dict[str, dict]:
    p = root / slug / "snowball.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text())
    return {wid(r.get("id")): r for r in d["records"] + d.get("rejected_records", [])}


def fill(client=None, *, today: str | None = None, full_root: Path = DOMAINS) -> dict:
    """Add every live paper the store does not hold: from local full records when they carry
    open_access, else from OpenAlex. Returns counts; writes the store."""
    works = load()
    live = live_papers()
    todo = [w for w in sorted(live) if w not in works]
    local: dict[str, dict] = {}
    for slug in sorted({live[w] for w in todo}):
        if slug != "llm-calibration":
            local[slug] = _local_full(slug, full_root)
    from_local = 0
    need: list[str] = []
    for w in todo:
        rec = local.get(live[w], {}).get(w)
        if rec is not None and "open_access" in rec and rec.get("authorships") is not None:
            works[w] = entry_from_record(rec)
            from_local += 1
        else:
            need.append(w)
    fetched = not_found = calls = 0
    dois = live_dois() if need else {}
    if need:
        if client is None:
            from backend.app.ingestion.openalex import OpenAlexClient
            client = OpenAlexClient()
        stamp = today or dt.date.today().isoformat()
        for k in range(0, len(need), CHUNK):
            chunk = need[k:k + CHUNK]
            resp = client._request(path="/works", params={
                "filter": "openalex_id:" + "|".join(chunk), "per-page": str(CHUNK),
                "select": "id,authorships,open_access"}, endpoint_label="works.list")
            body = resp.get("body", resp)       # OpenAlexClient._request returns {"body", "headers"}
            calls += 1
            got = {wid(r.get("id")): r for r in body.get("results") or []}
            # An id OpenAlex merged into another record is not returned; ask once by DOI instead.
            by_doi = {_doi(dois.get(w)): w for w in chunk if w not in got and _doi(dois.get(w))}
            if by_doi:
                resp = client._request(path="/works", params={
                    "filter": "doi:" + "|".join(sorted(by_doi)), "per-page": str(CHUNK),
                    "select": "id,doi,authorships,open_access"}, endpoint_label="works.list")
                calls += 1
                for r in (resp.get("body", resp).get("results") or []):
                    w = by_doi.get(_doi(r.get("doi")))
                    if w and w not in got:
                        got[w] = {**r, "_via_doi": True}
            # Still missing: the single-work endpoint answers for a merged id with the record it was merged into.
            for w in chunk:
                if w in got:
                    continue
                calls += 1          # counted even when it fails: OpenAlex counts it too
                try:
                    r = client._request(path=f"/works/{w}", params={"select": "id,doi,authorships,open_access"},
                                        endpoint_label="works.get")
                except Exception:   # noqa: BLE001  (404 or a network error: recorded as not found, asked again only by hand)
                    continue
                r = r.get("body", r)
                if r and r.get("id"):
                    got[w] = {**r, "_via_merge": wid(r["id"]) != w}
            for w in chunk:
                if w in got:
                    how = "doi" if got[w].get("_via_doi") else "merged record" if got[w].get("_via_merge") else None
                    works[w] = {**entry_from_record(got[w]), "fetched": stamp, **({"matched_by": how} if how else {})}
                    fetched += 1
                else:
                    works[w] = {"authors": [], "n_authors": 0, "open_access": None, "not_found": True,
                                "fetched": stamp}
                    not_found += 1
    save(works)
    return {"live": len(live), "already": len(live) - len(todo), "from_local": from_local,
            "fetched": fetched, "not_found": not_found, "openalex_calls": calls}


def check() -> dict:
    works = load()
    live = live_papers()
    missing = sorted(w for w in live if w not in works)
    no_authors = sorted(w for w in live if w in works and not works[w].get("authors"))
    no_oa = sorted(w for w in live if w in works and not works[w].get("open_access"))
    return {"live": len(live), "missing": len(missing), "no_authors": len(no_authors), "no_oa": len(no_oa),
            "missing_ids": missing[:20]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="OpenAlex authors and open-access status for live papers")
    ap.add_argument("cmd", choices=("fill", "check"))
    ap.add_argument("--full-root", type=Path, default=DOMAINS,
                    help="folder holding <slug>/snowball.json (the local full fetch), if not this checkout's")
    a = ap.parse_args(argv)
    print(json.dumps(fill(full_root=a.full_root) if a.cmd == "fill" else check(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
