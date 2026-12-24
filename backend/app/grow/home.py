"""frontend/public/data/home.json: what the home page may say about dates, and
which disagreement it shows first. Read from records on disk only (free).

  python -m backend.app.grow.home

papers_added_on       the last day a paper really joined a published library
searched_on           the last weekly run that finished its search for new papers
corrections_checked_on, retractions_checked_on
                      the last completed checks against Crossref and OpenAlex
flagship              config/flagship.json "home", in order (the page takes the
                      first one that is still a listed disagreement)

A run that was cut short for lack of money moves only the dates of what it
did, so the site never claims an update that did not happen. A date with no
record behind it is null, and the page then says nothing about it.
"""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.config import REPO_ROOT


def _json(p: Path):
    return json.loads(p.read_text()) if p.exists() else {}


def papers_added_on(root: Path, slugs) -> str | None:
    """From the libraries' own files: the day papers were collected into them
    (grow/history) and the day stamped on each paper, for papers still there."""
    days = []
    for slug in slugs:
        d = root / "data" / "domains" / slug
        joined = {f"openalex:{e['wid']}": e.get("added_on") or ""
                  for e in _json(d / "prelabelled.json").get("entries", [])}
        for h in (d / "grow" / "history").glob("*.json"):
            o = _json(h).get("outcome") or {}
            for pid in o.get("added") or []:
                if pid in joined:            # older stamps are the day a paper was picked, a week before
                    joined[pid] = max(joined[pid], o.get("collected_on") or "")
        days += filter(None, joined.values())
    return max(days, default=None)


def build(root: Path | None = None, slugs=None) -> dict:
    root = root or REPO_ROOT
    if slugs is None:
        from backend.app.api import registry
        slugs = [lib["slug"] for lib in registry.built()]
    runs = _json(root / "data" / "grow" / "runs.json").get("runs", [])
    crossref = _json(root / "data" / "corrections" / "state.json")
    return {"flagship": [x for x in _json(root / "config" / "flagship.json").get("home", []) if isinstance(x, str)],
            "papers_added_on": papers_added_on(root, slugs),
            "searched_on": max((r["searched_on"] for r in runs if r.get("searched_on")), default=None),
            "corrections_checked_on": None if crossref.get("errors") else crossref.get("checked_on"),
            "retractions_checked_on": _json(root / "data" / "retractions.json").get("checked_on")}


def main() -> int:
    out = build()
    (REPO_ROOT / "frontend" / "public" / "data" / "home.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
