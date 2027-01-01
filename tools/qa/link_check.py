"""Which DOIs and free-copy links on our paper pages are broken? Free, rate-limited, standard library only.

  python3 tools/qa/link_check.py dois  --out broken-dois.json           # every DOI, through doi.org's own lookup
  python3 tools/qa/link_check.py links --out broken-links.json          # every "Free to read" address
  ... --limit 50                                                        # a sample

A DOI is broken when doi.org says it does not exist (it is never opened at the publisher). A link is broken when its host
answers 404 or 410, or the host does not exist. Anything else that is not a page (403, 429, 5xx, a timeout) says nothing
about the link: many publishers refuse programs. Nor does a 404 from a host that answers every program so (ROBOT_CHECK). Those are counted as "could not tell", never as broken.
At most PER_SECOND lookups a second at doi.org, and one request a second to any other host. It changes nothing.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "frontend" / "public" / "data"
UA = {"User-Agent": "Mozilla/5.0 (compatible; link-check/1.0)", "Accept": "*/*"}
PER_SECOND, WORKERS = 8, 8
ROBOT_CHECK = {"pmc.ncbi.nlm.nih.gov"}     # shows a person a robot check, and a program a 404 (seen 2027-01-01)
OK, BROKEN, UNKNOWN = "ok", "broken", "could not tell"


def bare_doi(doi: str) -> str:
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi.strip(), flags=re.I)


def papers(data: Path = DATA) -> dict[str, dict]:
    """Every paper once: {id: {doi, url}}."""
    out: dict[str, dict] = {}
    for lib in json.loads((data / "libraries.json").read_text())["libraries"]:
        for f in sorted((data / lib["snapshot_path"].removeprefix("/data").strip("/") / "paper").glob("*.json")):
            p = json.loads(f.read_text())
            out.setdefault(p["wid"], {"doi": bare_doi(p["doi"]) if p.get("doi") else None, "url": p.get("oa_url")})
    return out


class Pace:
    """At most one start per `gap` seconds for each key."""
    def __init__(self, gap: float):
        self.gap, self.next, self.lock = gap, collections.defaultdict(float), threading.Lock()

    def wait(self, key: str) -> None:
        with self.lock:
            at = max(time.monotonic(), self.next[key])
            self.next[key] = at + self.gap
        time.sleep(max(0.0, at - time.monotonic()))


def doi_state(status: int, body: str) -> str:
    """doi.org's answer: code 1 is found, 100 is no such DOI."""
    try:
        code = json.loads(body).get("responseCode")
    except (ValueError, AttributeError):
        return UNKNOWN
    return OK if code == 1 else BROKEN if code == 100 else UNKNOWN


def link_state(status: int) -> str:
    return OK if 200 <= status < 400 else BROKEN if status in (404, 410) else UNKNOWN


def get(url: str, timeout: float = 15.0) -> tuple[int, str]:
    """(status, the first of the body); 0 when nothing answered, -1 when the host does not exist."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(4000).decode("utf-8", "replace") if e.fp else ""
    except urllib.error.URLError as e:
        gone = isinstance(e.reason, socket.gaierror) and e.reason.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME))
        return (-1 if gone else 0), ""
    except Exception:  # noqa: BLE001  a timeout, a reset, a malformed answer: no verdict
        return 0, ""


def check_dois(rows: dict[str, dict]) -> dict[str, tuple[str, str]]:
    pace = Pace(1 / PER_SECOND)

    def one(wid: str):
        doi = rows[wid]["doi"]
        pace.wait("doi.org")
        return wid, (doi_state(*get("https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/:;()"))), doi)
    with ThreadPoolExecutor(WORKERS) as ex:
        return dict(ex.map(one, [w for w, r in rows.items() if r["doi"]]))


def check_links(rows: dict[str, dict]) -> dict[str, tuple[str, str]]:
    pace, hosts = Pace(1.0), collections.defaultdict(list)
    for w, r in rows.items():
        if re.match(r"https?://", r["url"] or "", re.I):
            hosts[urllib.parse.urlsplit(r["url"]).netloc.lower()].append(w)
    online = get("https://doi.org/api/handles/10.1000/182")[0] == 200        # a dead connection must not look like dead hosts

    def host(item):
        name, wids = item
        out = []
        for w in wids:
            pace.wait(name)
            s, _ = get(urllib.parse.quote(rows[w]["url"], safe="/:;()?&=%#+,@~!$'*[]"))
            out.append((w, (UNKNOWN if name in ROBOT_CHECK else (BROKEN if online else UNKNOWN) if s == -1 else link_state(s), rows[w]["url"])))
        return out
    with ThreadPoolExecutor(WORKERS * 2) as ex:
        return dict(x for xs in ex.map(host, sorted(hosts.items(), key=lambda kv: -len(kv[1]))) for x in xs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["dois", "links"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    key = "doi" if a.what == "dois" else "url"
    rows = {w: r for w, r in papers().items() if r[key]}
    rows = dict(list(rows.items())[:a.limit])
    got = (check_dois if a.what == "dois" else check_links)(rows)
    n = collections.Counter(s for s, _ in got.values())
    broken = [{"paper": w, key: v} for w, (s, v) in sorted(got.items()) if s == BROKEN]
    Path(a.out).write_text(json.dumps({"checked": len(got), "counts": dict(n), "broken": broken}, indent=1) + "\n")
    print(f"{len(got)} {a.what} checked: {n[OK]} work, {n[BROKEN]} broken, {n[UNKNOWN]} could not be told -> {a.out}")
    for b in broken:
        print(f"  /paper/{b['paper']}/  {b[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
