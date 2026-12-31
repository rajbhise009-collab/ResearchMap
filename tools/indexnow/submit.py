#!/usr/bin/env python3
"""Tell IndexNow (Bing and the other engines that take part; not Google) which pages of the live site are new or changed.
Standard library only. Uses no secret: the key is a public file on the site, frontend/public/<key>.txt.

  python tools/indexnow/submit.py --changed [--dry-run]   # pages that differ between the last two production deploys
  python tools/indexnow/submit.py --full [--dry-run]      # every address in the live sitemap (once, by hand)

What changed is read from git: the site is built only from the files under frontend/, so a changed data file means a changed
page. The topic pages' text is in frontend/lib/topics.ts: a changed topic means its own page and /topics/. A change to a
page's template or styles is not counted, since the content is the same. Only addresses that are in the
live sitemap, on the www address, are ever sent.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from site_url import site_url  # noqa: E402

ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10_000                       # the protocol's limit for one request
DATA = "frontend/public/data/"
TOPICS = "frontend/lib/topics.ts"
UA = {"User-Agent": "ResearchMap-indexnow/1.0"}


def key() -> str:
    """The one public key file: <32 hex>.txt, holding its own name."""
    found = [p for p in (REPO / "frontend" / "public").glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(found) != 1 or found[0].read_text().strip() != found[0].stem:
        raise SystemExit("indexnow: expected one key file in frontend/public that holds its own name")
    return found[0].stem


def pages_for(paths: list[str], default_library: str, record_of: dict[str, str]) -> set[str]:
    """The site paths whose content the changed repository files make. `record_of`: /gap/<slug>/ -> question record id."""
    out: set[str] = set()
    for f in paths:
        static = re.fullmatch(r"frontend/app/((?:[a-z-]+/)?)page\.tsx", f)
        if static:
            out.add("/" + static[1])
        if not f.startswith(DATA):
            continue
        rel, lib = f[len(DATA):], default_library
        m = re.match(r"library/([^/]+)/(.+)", rel)
        if m:
            lib, rel = m[1], m[2]
        if m := re.fullmatch(r"paper/(W\d+)\.json", rel):
            out.add(f"/paper/{m[1]}/")
        elif m := re.fullmatch(r"(?:opportunity|explainers)/([^/]+)\.json", rel):
            out.add(f"/gap/{m[1]}/")
            if qid := record_of.get(f"/gap/{m[1]}/"):
                out.add(f"/q/{qid}/")
        elif m := re.fullmatch(r"questions/(?:provenance/)?(Q[A-Z0-9]+)\.json", rel):
            out.add(f"/q/{m[1]}/")
        elif m := re.fullmatch(r"briefs/([^/]+)\.json", rel):
            out |= {f"/briefs/{m[1]}/", "/briefs/"}
        elif rel in ("opportunities.json", "papers.json", "stats.json", "changes.json"):
            out |= {f"/library/{lib}/", f"/papers/{lib}/"}
        out |= {"questions/index.json": {"/questions/"}, "home.json": {"/"}, "accuracy.json": {"/accuracy/"},
                "site-facts.json": {"/about/", "/method/"}, "matrix.json": {"/matrix/"}}.get(rel, set())
    return out


def topic_blocks(text: str) -> dict[str, str]:
    """slug -> that topic's own text in topics.ts."""
    body = text.partition("export const TOPICS")[2].partition("\n];")[0]
    parts = re.split(r'\n  \{\s*slug: "([a-z0-9-]+)"', body)
    return dict(zip(parts[1::2], parts[2::2]))


def topic_pages(before: str, now: str) -> set[str]:
    """The topic pages whose text differs between two versions of topics.ts, and /topics/, which lists them all."""
    old, new = topic_blocks(before), topic_blocks(now)
    if not new:
        raise SystemExit(f"indexnow: no topics found in {TOPICS}")
    changed = {slug for slug in old.keys() | new.keys() if old.get(slug) != new.get(slug)}
    return {f"/topics/{slug}/" for slug in changed & new.keys()} | ({"/topics/"} if changed else set())


def _get(url: str, headers: dict | None = None) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=60) as r:
        return r.read()


def live_sitemap(base: str) -> list[str]:
    return [u for u in re.findall(r"<loc>([^<]+)</loc>", _get(f"{base}/sitemap.xml").decode()) if u.startswith(base + "/")]


def last_two_deploys(repo: str, token: str) -> tuple[str, str] | None:
    """(before, now): the commits of the last two different production deploys that succeeded."""
    head = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}
    shas: list[str] = []
    for d in json.loads(_get(f"https://api.github.com/repos/{repo}/deployments?environment=Production&per_page=30", head)):
        if d["sha"] in shas:
            continue
        states = json.loads(_get(f"https://api.github.com/repos/{repo}/deployments/{d['id']}/statuses", head))
        if any(s["state"] == "success" for s in states):
            shas.append(d["sha"])
        if len(shas) == 2:
            return shas[1], shas[0]
    return None


def changed_files(before: str, now: str) -> list[str]:
    return subprocess.run(["git", "diff", "--name-only", "--no-renames", before, now, "--", "frontend"], cwd=REPO,
                          capture_output=True, text=True, check=True).stdout.split()


def file_at(sha: str, path: str) -> str:
    """The file at that commit; empty when it was not there yet."""
    got = subprocess.run(["git", "show", f"{sha}:{path}"], cwd=REPO, capture_output=True, text=True)
    return got.stdout if got.returncode == 0 else ""


def wait_for_key(base: str, k: str, tries: int = 10, pause: float = 15) -> bool:
    for i in range(tries):
        try:
            if _get(f"{base}/{k}.txt").decode().strip() == k:
                return True
        except (urllib.error.URLError, OSError):
            pass
        if i + 1 < tries:
            time.sleep(pause)
    return False


def submit(base: str, k: str, urls: list[str]) -> None:
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        body = json.dumps({"host": base.split("//", 1)[1], "key": k, "keyLocation": f"{base}/{k}.txt", "urlList": part}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={**UA, "Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        print(f"indexnow: {len(part)} addresses sent, answer {code}")
        if code not in (200, 202):
            raise SystemExit(f"indexnow: refused with {code}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--changed", action="store_true")
    what.add_argument("--full", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print what would be sent; send nothing")
    a = ap.parse_args()
    base, k = site_url(), key()
    if not base.startswith("https://www."):
        raise SystemExit(f"indexnow: {base} is not the www address")
    urls = live_sitemap(base)
    if a.changed:
        pair = last_two_deploys(os.environ.get("GITHUB_REPOSITORY", "rajbhise009-collab/ResearchMap"), os.environ.get("GH_TOKEN", ""))
        if not pair:
            print("indexnow: no earlier production deploy to compare with; nothing sent")
            return 0
        data = REPO / DATA
        libs = json.loads((data / "libraries.json").read_text())["libraries"]
        files = changed_files(*pair)
        want = pages_for(files, next(l["slug"] for l in libs if l["is_default"]),
                         json.loads((data / "questions" / "by-result.json").read_text()))
        if TOPICS in files:
            want |= topic_pages(*(file_at(sha, TOPICS) for sha in pair))
        urls = [u for u in urls if u[len(base):] in want]
        print(f"indexnow: {pair[0][:9]} -> {pair[1][:9]}")
    print(f"indexnow: {len(urls)} addresses")
    for u in urls[:20]:
        print("  ", u)
    if a.dry_run or not urls:
        return 0
    if not wait_for_key(base, k):
        raise SystemExit("indexnow: the key file is not live; nothing sent")
    submit(base, k, urls)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
