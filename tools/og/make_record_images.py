"""A share image (1200x630) for every question record, rendered from the
record's own data with the design tokens. Free; offline; system Chrome via
Playwright, like make_og_images.py.

  .venv/bin/python tools/og/make_record_images.py          # only records whose image is out of date
  .venv/bin/python tools/og/make_record_images.py --all

Writes frontend/public/og/q/<qid>.jpg (each < 120 KB) and
og/q/manifest.json (a hash of what each image shows), so a weekly run
re-renders only the records whose title, status, library or history length
changed. Text only from the data; no LLM.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_og_images import FE, ROOT, card, tokens  # noqa: E402

OUT = FE / "public" / "og" / "q"
DATA = FE / "public" / "data"
MAX_BYTES = 120_000
KIND = {"open question": "Open question", "disagreement": "Disagreement", "limitation": "Recurring limitation"}
STATUS = {"genuine": "checked by hand: a real conflict", "artifact": "checked by hand: set aside",
          "duplicate": "checked by hand: set aside", "unaudited": "not yet checked by hand"}


def plain(s: str) -> str:
    return re.sub(r"\bopenalex:(W\d+)(?::[a-z]\d+)?", r"\1", s or "", flags=re.I)


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0] + "…"


def what(r: dict, libs: dict) -> dict:
    lib = libs.get(r["library"], {})
    status = ("No longer listed" if r["status"] != "listed"
              else STATUS.get(r.get("verdict") or "", "listed") if r["kind"] == "disagreement" else "Listed")
    return {"qid": r["qid"], "eyebrow": f"Question record {r['qid']} · {lib.get('short_name') or lib.get('name') or r['library']}",
            "title": clip(plain(r["title"]), 120),
            "lines": [f"{KIND.get(r['kind'], r['kind'])} · {status[0].upper() + status[1:]}",
                      f"First seen {r.get('first_seen') or 'unknown'} · {r.get('events', 0)} dated "
                      f"event{'' if r.get('events', 0) == 1 else 's'} in its history"],
            # the library's own note, first sentence (e.g. "not dietary or medical advice")
            "note": (re.split(r"(?<=\.)\s", lib["not_advice_note"])[0] if lib.get("not_advice_note")
                     else "Drawn from the papers in this library. A starting point, not a verdict.")}


def main(argv: list[str]) -> int:
    from playwright.sync_api import sync_playwright
    t = tokens()
    site = json.loads((FE / "site.config.json").read_text())["siteName"]
    libs = {l["slug"]: l for l in json.loads((DATA / "libraries.json").read_text())["libraries"]}
    recs = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    OUT.mkdir(parents=True, exist_ok=True)
    mp = OUT / "manifest.json"
    old = json.loads(mp.read_text()) if mp.exists() and "--all" not in argv else {}
    new, jobs = {}, []
    for r in recs:
        w = what(r, libs)
        h = hashlib.sha1(json.dumps([w, t, site], sort_keys=True).encode()).hexdigest()[:16]
        new[r["qid"]] = h
        if old.get(r["qid"]) != h or not (OUT / f"{r['qid']}.jpg").exists():
            jobs.append((OUT / f"{r['qid']}.jpg", card(t, site, w["eyebrow"], w["title"], w["lines"], w["note"])))
    if jobs:
        with sync_playwright() as p:
            br = p.chromium.launch(channel="chrome", headless=True)
            pg = br.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
            for path, doc in jobs:
                # titles run long: a smaller title size than the library cards
                pg.set_content(doc.replace("font:600 66px/1.08", "font:600 52px/1.12"))
                pg.wait_for_timeout(60)
                pg.screenshot(path=str(path), type="jpeg", quality=82)
            br.close()
    mp.write_text(json.dumps(dict(sorted(new.items())), indent=1) + "\n")
    bad = [p.name for p, _ in jobs if p.stat().st_size >= MAX_BYTES]
    print(f"record share images: {len(jobs)} rendered, {len(recs) - len(jobs)} up to date"
          + (f"; over {MAX_BYTES // 1000} KB: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
