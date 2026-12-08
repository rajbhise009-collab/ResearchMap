"""Retraction flags: every paper in every library checked against OpenAlex's
`is_retracted` (free: filter list calls, 50 ids per call, 1 credit each).

  python -m backend.app.corpus.retractions            # check (needs OPENALEX_API_KEY), write data/retractions.json
  python -m backend.app.corpus.retractions --report   # print what the record holds

The record keeps ONLY papers OpenAlex flags as retracted (plus the papers it
could not find), never a "not retracted" list: OpenAlex's flag can lag, so
the absence of a flag is not evidence of anything and the site never says
"not retracted". Deterministic: no LLM involved.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json

from backend.app.config import REPO_ROOT

RECORD = REPO_ROOT / "data" / "retractions.json"
PUB = REPO_ROOT / "frontend" / "public" / "data"
BATCH = 50


def library_papers() -> dict[str, list[str]]:
    """wid list per library, from the published snapshot (what readers see)."""
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    out = {}
    for lib in libs:
        d = PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")
        out[lib["slug"]] = sorted({p["wid"] for p in json.loads((d / "papers.json").read_text())["items"]})
    return out


def check(client, papers: dict[str, list[str]], today: str | None = None) -> dict:
    """Query OpenAlex for every wid; return the record (flagged papers only)."""
    owners: dict[str, list[str]] = {}
    for slug, wids in papers.items():
        for w in wids:
            owners.setdefault(w, []).append(slug)
    wids = sorted(owners)
    seen, flagged, calls = set(), {}, 0
    for i in range(0, len(wids), BATCH):
        chunk = wids[i:i + BATCH]
        payload = client._request(path="/works", params={
            "filter": "ids.openalex:" + "|".join(chunk), "per-page": str(BATCH),
            "select": "id,is_retracted,title"}, endpoint_label="works.list")
        calls += 1
        for r in (payload.get("body") or {}).get("results") or []:
            w = r["id"].rsplit("/", 1)[-1]
            seen.add(w)
            if r.get("is_retracted") is True:
                flagged[w] = {"libraries": owners.get(w, []), "title": r.get("title")}
    return {
        "note": "Papers OpenAlex marks is_retracted=true. Only flags are kept: an absent flag is not evidence "
                "that a paper stands (OpenAlex's flag can lag), so the site never says 'not retracted'.",
        "source": "OpenAlex works is_retracted (filter ids.openalex, select id,is_retracted)",
        "checked_on": today or dt.date.today().isoformat(),
        "n_checked": len(wids), "n_found": len(seen), "calls": calls,
        "retracted": dict(sorted(flagged.items())),
        "not_found_in_openalex": sorted(set(wids) - seen),
    }


def resolve_missing(client, rec: dict, owners: dict[str, list[str]]) -> dict:
    """The ids OpenAlex's list filter did not return, looked up one by one
    (the single-work endpoint follows OpenAlex's merge redirects, free):
    merged into another id (and that id's retraction flag), or a real gap."""
    from backend.app.ingestion import openalex_merges
    out = {"merged": {}, "merge_rejected": {}, "real_gaps": []}
    for w in rec.get("not_found_in_openalex", []):
        if openalex_merges.is_rejected(w):      # owner decision: keep ours, never follow (no call)
            out["merge_rejected"][w] = {"libraries": owners.get(w, []),
                                        "note": "OpenAlex redirects this id to a different work; "
                                                "our metadata is kept (data/openalex/rejected_merges.json)"}
            continue
        try:
            p = client._request(path=f"/works/{w}", params={"select": "id,is_retracted,title"},
                                endpoint_label="works.get")
            body = p.get("body") or {}
        except Exception as e:  # noqa: BLE001  (a 404 or error: a real gap, with its reason)
            out["real_gaps"].append({"wid": w, "libraries": owners.get(w, []), "why": type(e).__name__})
            continue
        new = (body.get("id") or "").rsplit("/", 1)[-1]
        if new and not openalex_merges.follow(w, new):
            continue
        if not new:
            out["real_gaps"].append({"wid": w, "libraries": owners.get(w, []), "why": "no record"})
            continue
        out["merged"][w] = {"into": new, "libraries": owners.get(w, []), "title": body.get("title"),
                            "is_retracted": body.get("is_retracted") is True}
    return out


def load() -> dict:
    return json.loads(RECORD.read_text()) if RECORD.exists() else {"retracted": {}, "checked_on": None}


def flag_for(wid: str, rec: dict | None = None) -> dict | None:
    """The flag to show on a paper's page, or None (never a 'not retracted')."""
    rec = rec if rec is not None else load()
    w = wid.rsplit(":", 1)[-1].upper()
    from backend.app.ingestion import openalex_merges
    merged = None if openalex_merges.is_rejected(w) else (rec.get("resolved") or {}).get("merged", {}).get(w)
    if w in rec.get("retracted", {}) or (merged and merged.get("is_retracted")):
        return {"source": "OpenAlex", "checked_on": rec.get("checked_on")}
    return None


def flag_for_result(paper_ids: list[str], rec: dict | None = None) -> dict | None:
    """The flag for a result built on at least one flagged paper."""
    rec = rec if rec is not None else load()
    hit = sorted({p.rsplit(":", 1)[-1].upper() for p in paper_ids if p}
                 & set(rec.get("retracted", {})))
    return {"papers": hit, "source": "OpenAlex", "checked_on": rec.get("checked_on")} if hit else None


def _lib_dirs(pub) -> list:
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    return [pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/") for l in libs]


def annotate(pub=None, rec: dict | None = None) -> dict:
    """Write the flags onto the published snapshot: paper/<wid>.json gets
    `retraction`, a result built on a flagged paper gets `retraction_flag`.
    Unflagged records carry neither key (never a 'not retracted')."""
    pub = pub or PUB
    rec = rec if rec is not None else load()
    tot = {"papers_flagged": 0, "results_flagged": 0}
    for d in _lib_dirs(pub):
        for k, v in annotate_dir(d, rec).items():
            tot[k] += v
    return tot


def annotate_dir(d, rec: dict | None = None) -> dict:
    """The same, for ONE library's snapshot directory (the exporter's)."""
    rec = rec if rec is not None else load()
    n_p = n_r = 0
    if d.exists():
        for f in sorted((d / "paper").glob("*.json")):
            j = json.loads(f.read_text())
            fl = flag_for(f.stem, rec)
            if (j.get("retraction") or None) != fl:
                j.pop("retraction", None)
                if fl:
                    j["retraction"] = fl
                f.write_text(json.dumps(j))
            n_p += bool(fl)
        for f in sorted((d / "opportunity").glob("*.json")):
            j = json.loads(f.read_text())
            ids = list(j.get("supporting_paper_ids") or []) + [j.get("a_paper_id"), j.get("b_paper_id")]
            ids += [p.get("paper_id") for p in j.get("supporting_papers") or [] if isinstance(p, dict)]
            fl = flag_for_result([i for i in ids if i], rec)
            if (j.get("retraction_flag") or None) != fl:
                j.pop("retraction_flag", None)
                if fl:
                    j["retraction_flag"] = fl
                f.write_text(json.dumps(j))
            n_r += bool(fl)
    return {"papers_flagged": n_p, "results_flagged": n_r}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--annotate", action="store_true", help="write flags onto the published snapshot only")
    ap.add_argument("--resolve", action="store_true", help="look up the not-found ids one by one (free)")
    a = ap.parse_args(argv)
    if a.annotate:
        print(annotate())
        return 0
    if a.resolve:
        from backend.app.ingestion.openalex import OpenAlexClient
        rec = load()
        owners: dict[str, list[str]] = {}
        for slug, wids in library_papers().items():
            for w in wids:
                owners.setdefault(w, []).append(slug)
        with OpenAlexClient() as c:
            rec["resolved"] = resolve_missing(c, rec, owners)
        RECORD.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        r = rec["resolved"]
        for w in r.get("merge_rejected", {}):
            print(f"  {w}: merge redirect NOT followed (owner decision); our metadata kept")
        print(f"{len(r['merged'])} merged into another OpenAlex id "
              f"({sum(m['is_retracted'] for m in r['merged'].values())} of those retracted); "
              f"{len(r['real_gaps'])} real gaps")
        for w, m in r["merged"].items():
            print(f"  {w} -> {m['into']}  {', '.join(m['libraries'])}  {m['title']}")
        for g in r["real_gaps"]:
            print(f"  GAP {g['wid']}  {', '.join(g['libraries'])}  ({g['why']})")
        return 0
    if not a.report:
        from backend.app.ingestion.openalex import OpenAlexClient
        with OpenAlexClient() as c:
            rec = check(c, library_papers())
        RECORD.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    rec = load()
    print(f"checked {rec.get('n_checked')} papers on {rec.get('checked_on')} ({rec.get('calls')} free calls); "
          f"flagged as retracted by OpenAlex: {len(rec.get('retracted', {}))}; "
          f"not found in OpenAlex: {len(rec.get('not_found_in_openalex', []))}")
    for w, r in rec.get("retracted", {}).items():
        print(f"  {w}  {', '.join(r['libraries'])}  {r.get('title')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
