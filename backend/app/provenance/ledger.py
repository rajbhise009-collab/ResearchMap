"""Provenance ledger: an append-only record for every claim and result the
site displays (data/provenance/ledger.jsonl, one JSON object per line).

  python -m backend.app.provenance.ledger           # sync: append what changed
  python -m backend.app.provenance.ledger --check   # exit 1 if a sync would append

Each record says where a displayed item came from: the paper (id and DOI),
whether it was read from the abstract or the full text, the model and prompt
version that extracted it, when, and whether a person audited it. A field
nobody recorded says "unknown"; nothing is guessed.

Append-only: a record is never rewritten. When an item's provenance changes
(a correction, a re-extraction, an audit), a new version is appended that
names the version it supersedes; earlier versions stay. Deterministic; no
API call (it reads the extraction cache and the published snapshot).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from backend.app.config import REPO_ROOT

LEDGER = REPO_ROOT / "data" / "provenance" / "ledger.jsonl"
PUB = REPO_ROOT / "frontend" / "public" / "data"
CACHE = REPO_ROOT / "data" / "cache" / "extractions"
UNKNOWN = "unknown"
# fields that make up a record's content (a change in any of them is a new version)
CONTENT = ("kind", "library", "paper_id", "doi", "text", "source_sentence", "evidence_note", "input_source",
           "model", "prompt_version", "extracted_at", "made_by", "audit", "paper_ids", "claim_ids",
           "label", "label_why", "label_since", "pending_since", "title_by", "paper_words")
_CACHE_RX = re.compile(r"^(?P<prov>[a-z]+)_(?P<model>.+)__(?P<src>abstract|fulltext)__(?P<hash>[0-9a-f]+)\.json$")
AUDITED = {"genuine", "artifact", "duplicate"}          # disagreement verdicts set by an audit


def _libs(pub: Path) -> list[tuple[str, Path]]:
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    return [(l["slug"], pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/"))
            for l in libs]


def _cache_files(cache: Path, wid: str) -> list[tuple[dict, Path]]:
    d = cache / f"openalex_{wid}"
    out = []
    for f in sorted(d.glob("*.json")) if d.exists() else []:
        m = _CACHE_RX.match(f.name)
        if m:
            out.append((m.groupdict(), f))
    return out


def _extraction(cache: Path, wid: str, input_source: str | None) -> tuple[dict, dict]:
    """(file info, extraction) for the cached extraction the paper was read
    from (matching its input source when several exist)."""
    files = _cache_files(cache, wid)
    want = "fulltext" if input_source == "fulltext" else "abstract"
    pick = [x for x in files if x[0]["src"] == want] or files
    if not pick:
        return {}, {}
    info, f = pick[-1]
    return info, json.loads(f.read_text())


def current(pub: Path | None = None, cache: Path | None = None) -> dict[str, dict]:
    """record_id -> content, for everything the published snapshot displays."""
    pub, cache = pub or PUB, cache or CACHE
    from backend.app.provenance import labels as L
    marks = L.current_for_ledger(pub)      # only results that are not plain Machine-generated; the rest add nothing
    out: dict[str, dict] = {}
    for slug, d in _libs(pub):
        for f in sorted((d / "paper").glob("*.json")) if (d / "paper").exists() else []:
            p = json.loads(f.read_text())
            wid = p.get("wid") or f.stem
            info, ext = _extraction(cache, wid, p.get("input_source"))
            ev = {e.get("claim_id"): e.get("description") for e in ext.get("evidence") or []}
            src = p.get("input_source") or (info.get("src") if info else None)
            for c in p.get("claims") or []:
                out[f"claim:{c['id']}"] = {
                    "kind": "claim", "library": slug, "paper_id": c.get("paper_id") or f"openalex:{wid}",
                    "doi": p.get("doi") or UNKNOWN, "text": c.get("text"),
                    # the extractor did not record the verbatim sentence; the evidence note is
                    # the model's own description, kept separately and never presented as a quote
                    "source_sentence": c.get("source_sentence") or UNKNOWN,
                    "evidence_note": ev.get(c["id"]) or UNKNOWN,
                    "input_source": {"fulltext": "full text", "abstract": "abstract",
                                     "abstract_only": "abstract"}.get(src or "", UNKNOWN),
                    "model": (ext.get("extractor") or (info.get("model") if info else None) or UNKNOWN),
                    "prompt_version": info.get("hash") if info else UNKNOWN,
                    "extracted_at": ext.get("extracted_at") or UNKNOWN,
                    "made_by": "language model (extraction)", "audit": "machine",
                }
        opp_dir = d / "opportunity"
        for f in sorted(opp_dir.glob("*.json")) if opp_dir.exists() else []:
            o = json.loads(f.read_text())
            if o.get("status_change"):
                continue                       # a retired page: its last version stays in the ledger
            trail = o.get("evidence_trail") or []
            verdict = o.get("verdict") or (o.get("consumer") or {}).get("verdict")
            audited = o.get("gap_type") == "disagreement" and verdict in AUDITED
            lab = marks.get(f"result:{slug}/{o.get('slug') or f.stem}")
            human = audited and bool(lab) and lab["name"] == L.REVIEWED      # only an audit that names a person
            out[f"result:{slug}/{o.get('slug') or f.stem}"] = {
                "kind": "result", "library": slug, "text": (o.get("consumer") or {}).get("headline") or o.get("title"),
                "paper_ids": sorted({t["paper_id"] for t in trail if t.get("paper_id")}
                                    | {x for x in [o.get("a_paper_id"), o.get("b_paper_id"),
                                                   *(o.get("supporting_paper_ids") or [])] if x}),
                "claim_ids": sorted({t["id"] for t in trail if t.get("kind") in ("claim", "limitation", "future_work")}),
                "made_by": f"code ({o.get('scorer') or o.get('gap_type') or UNKNOWN})",
                "model": "none: made by deterministic code", "prompt_version": "not applicable",
                "audit": "human-audited" if human else "ai-audited" if audited else "machine",
                **({"audit_verdict": verdict} if audited else {}),
                # the result is code's, but a question title was written by AI: said here, with the extracted text it stands for
                **({"title_by": "Claude (AI), in session"} if (o.get("consumer") or {}).get("title_by") == "ai" else {}),
                **({"paper_words": o["consumer"]["paper_words"]} if (o.get("consumer") or {}).get("paper_words") else {}),
            }
            if lab:       # a label change is a new version of the item, with the reason and the date it was set
                out[f"result:{slug}/{o.get('slug') or f.stem}"].update(
                    {"label": lab["name"], "label_why": lab["why"], "label_since": lab.get("since"),
                     "pending_since": lab.get("pending_since")})
    return out


def load(path: Path | None = None) -> list[dict]:
    p = path or LEDGER
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def latest(records: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in records:
        if r["id"] not in out or r["version"] > out[r["id"]]["version"]:
            out[r["id"]] = r
    return out


def _content(r: dict) -> dict:
    return {k: r.get(k) for k in (*CONTENT, "audit_verdict")}


def pending(cur: dict[str, dict], records: list[dict]) -> list[dict]:
    """The versions a sync would append (new items, and items whose
    provenance changed). Items no longer displayed are left as they are."""
    last = latest(records)
    out = []
    for rid in sorted(cur):
        new = _content(cur[rid])
        old = last.get(rid)
        if old is not None and _content(old) == new:
            continue
        out.append({"id": rid, "version": (old["version"] + 1) if old else 1,
                    "supersedes": old["version"] if old else None,
                    "change": "first recorded" if old is None else
                    "provenance changed: " + ", ".join(k for k in new if new[k] != _content(old).get(k)),
                    **{k: v for k, v in cur[rid].items() if v is not None}})
    return out


def sync(path: Path | None = None, pub: Path | None = None, cache: Path | None = None,
         now: str | None = None) -> int:
    """Append the pending versions (never rewrites a line). Returns how many."""
    p = path or LEDGER
    recs = load(p)
    new = pending(current(pub, cache), recs)
    if not new:
        return 0
    ts = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as fh:
        for r in new:
            fh.write(json.dumps({**r, "recorded_at": ts}, ensure_ascii=False, sort_keys=True) + "\n")
    return len(new)


def history(record_id: str, path: Path | None = None) -> list[dict]:
    """Every version of one item, oldest first (what a 'How we know' panel shows)."""
    return sorted((r for r in load(path) if r["id"] == record_id), key=lambda r: r["version"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Provenance ledger (append-only)")
    ap.add_argument("--check", action="store_true", help="exit 1 if a sync would append anything")
    a = ap.parse_args(argv)
    if a.check:
        n = len(pending(current(), load()))
        print(f"provenance ledger: {n} version(s) to append" if n else "provenance ledger: current")
        return 1 if n else 0
    n = sync()
    recs = load()
    print(f"provenance ledger: appended {n}; {len(latest(recs))} items, {len(recs)} versions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
