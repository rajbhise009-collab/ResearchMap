"""Corrections monitor: Crossref update notices (corrections, retractions,
expressions of concern, errata, ...) for every paper in every library.

  python -m backend.app.corpus.corrections            # check (free, no key), append new events
  python -m backend.app.corpus.corrections --report   # print what the record holds

Crossref records a notice as its own work whose `update-to` names the DOI it
updates; `filter=updates:<doi>` lists them. Up to BATCH DOIs are asked per
request (same-name filters are ORed), one request at a time with a pause
between (polite), retrying on 429/5xx. No credentials, and no personal or
project details are sent.

data/corrections/events.jsonl is append-only: one dated event per (paper DOI,
notice DOI, update type), the first time it is seen; never rewritten.
data/corrections/state.json says when the check last ran and what it covered.
Deterministic; no LLM. Weekly growth runs it (run_weekly.corrections_step).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

from backend.app.config import REPO_ROOT

DIR = REPO_ROOT / "data" / "corrections"
PUB = REPO_ROOT / "frontend" / "public" / "data"
API = "https://api.crossref.org/works"
BATCH = 20
PAUSE_S = 1.0


def _doi(x: str | None) -> str | None:
    if not x:
        return None
    d = x.strip().lower()
    for pre in ("https://doi.org/", "http://doi.org/", "doi:"):
        d = d.removeprefix(pre)
    return d or None


def library_dois(pub: Path | None = None) -> dict[str, dict]:
    """doi -> {wid, libraries} for every paper with a DOI in the published snapshot."""
    pub = pub or PUB
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    out: dict[str, dict] = {}
    for l in libs:
        d = pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/")
        for p in json.loads((d / "papers.json").read_text())["items"]:
            doi = _doi(p.get("doi"))
            if doi:
                e = out.setdefault(doi, {"wid": p.get("wid"), "libraries": []})
                if l["slug"] not in e["libraries"]:
                    e["libraries"].append(l["slug"])
    return out


class HttpCrossref:
    """The real client: one GET at a time, a pause between, retries."""

    def __init__(self, pause_s: float = PAUSE_S, tries: int = 4):
        import httpx
        self.http = httpx.Client(timeout=30.0, headers={"Accept": "application/json"})
        self.pause_s, self.tries, self._last = pause_s, tries, 0.0

    def notices(self, dois: list[str]) -> list[dict]:
        params = {"filter": ",".join(f"updates:{d}" for d in dois), "rows": "1000",
                  "select": "DOI,title,type,update-to,created"}
        for k in range(self.tries):
            wait = self.pause_s - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            r = self.http.get(API, params=params)
            if r.status_code == 200:
                return r.json().get("message", {}).get("items") or []
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(60.0, 2.0 * 2 ** k))
                continue
            r.raise_for_status()
        raise RuntimeError(f"Crossref kept refusing after {self.tries} tries")


def _date(parts: dict | None) -> str | None:
    dp = ((parts or {}).get("date-parts") or [[None]])[0]
    if not dp or dp[0] is None:
        return None
    return "-".join(f"{int(x):02d}" if i else str(int(x)) for i, x in enumerate(dp[:3]))


def events_from(items: list[dict], papers: dict[str, dict], today: str) -> list[dict]:
    out = []
    for it in items:
        for u in it.get("update-to") or []:
            target = _doi(u.get("DOI"))
            if target not in papers:
                continue
            out.append({"doi": target, "wid": papers[target]["wid"], "libraries": papers[target]["libraries"],
                        "update_type": (u.get("type") or "unknown").replace("_", " "),
                        "notice_doi": _doi(it.get("DOI")), "notice_title": (it.get("title") or [None])[0],
                        "notice_date": _date(u.get("updated")) or _date(it.get("created")),
                        "first_seen": today, "source": "Crossref"})
    return out


def _key(e: dict) -> tuple:
    return (e["doi"], e.get("notice_doi"), e["update_type"])


def load(d: Path | None = None) -> list[dict]:
    p = (d or DIR) / "events.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def check(client, *, pub: Path | None = None, d: Path | None = None, today: str | None = None,
          batch: int = BATCH) -> dict:
    """Ask Crossref about every DOI; append the events not seen before."""
    d = d or DIR
    today = today or dt.date.today().isoformat()
    papers = library_dois(pub)
    dois = sorted(papers)
    seen = {_key(e) for e in load(d)}
    new, errors, calls = [], [], 0
    for i in range(0, len(dois), batch):
        chunk = dois[i:i + batch]
        try:
            items = client.notices(chunk)
            calls += 1
        except Exception as ex:  # noqa: BLE001  (one failed chunk is reported, the rest still run)
            errors.append(f"{chunk[0]}..: {type(ex).__name__}")
            continue
        for e in events_from(items, papers, today):
            if _key(e) not in seen:
                seen.add(_key(e))
                new.append(e)
    d.mkdir(parents=True, exist_ok=True)
    if new:
        with (d / "events.jsonl").open("a") as fh:
            for e in sorted(new, key=_key):
                fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    all_ev = load(d)
    state = {"checked_on": today, "source": "Crossref (filter updates:<doi>)", "papers_with_doi": len(dois),
             "requests": calls, "errors": errors, "events_total": len(all_ev), "new_events": len(new),
             "by_type": {t: sum(1 for e in all_ev if e["update_type"] == t)
                         for t in sorted({e["update_type"] for e in all_ev})}}
    (d / "state.json").write_text(json.dumps(state, indent=1) + "\n")
    return state


def for_paper(wid: str, d: Path | None = None) -> list[dict]:
    """Dated events for one paper, oldest first (for its page and question history)."""
    w = wid.rsplit(":", 1)[-1].upper()
    return sorted((e for e in load(d) if (e.get("wid") or "").upper() == w),
                  key=lambda e: (e.get("notice_date") or "", e.get("notice_doi") or ""))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Crossref corrections monitor")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if not a.report:
        st = check(HttpCrossref())
        print(json.dumps(st, indent=1))
    ev = load()
    print(f"{len(ev)} events on record")
    for e in ev:
        print(f"  {e['notice_date'] or '?'}  {e['update_type']:<22} {e['wid']}  {', '.join(e['libraries'])}  "
              f"notice {e['notice_doi']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
