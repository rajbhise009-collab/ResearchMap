"""A share image (1200x630) for every question record except disagreements not found to be real (not reviewed yet, or
set aside; an image already published is kept and kept up to date), rendered from the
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
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_og_images import FE, ROOT, card, drawn_by, fit_title, tokens  # noqa: E402
TERRAIN = FE / "public" / "data" / "terrain"

OUT = FE / "public" / "og" / "q"
DATA = FE / "public" / "data"
MAX_BYTES = 120_000
KIND = {"open question": "Open question", "disagreement": "Disagreement", "limitation": "Recurring limitation"}
NOTE = {"open question": "Open means no later paper in this library followed it up, not that no one has.",
        "disagreement": "Two papers in this library report conflicting findings. A starting point, not a verdict.",
        "limitation": "A limit several papers in this library report. A starting point, not a verdict."}
SET_ASIDE_NOTE = "Two papers were flagged as a possible conflict. An AI check did not count them as a disagreement."
UNCHECKED_NOTE = "Two papers were flagged as a possible conflict. Nobody has checked the pair yet."


def status_words() -> dict[str, str]:
    """The site's own status words, read from the one place they are written (frontend/lib/status.ts)."""
    src = (FE / "lib" / "status.ts").read_text()
    words = {a or b: w for a, b, w in re.findall(r'^\s*(?:"([a-z-]+)"|([a-z-]+)):\s*\{\s*word:\s*"([^"]+)"', src, flags=re.M)}
    missing = {"open", "real", "less-sure", "set-aside", "unchecked", "limit", "gone"} - set(words)
    if missing:
        raise ValueError(f"no status word for {sorted(missing)} in frontend/lib/status.ts")
    dup = re.search(r'verdict === "duplicate" \? "([^"]+)"', src)      # a pair that repeats another one has its own words
    return {**words, "duplicate": dup.group(1) if dup else words["set-aside"]}


def plain(s: str) -> str:
    return re.sub(r"\bopenalex:(W\d+)(?::[a-z]\d+)?", r"\1", s or "", flags=re.I)


def whole_title(r: dict) -> str:
    """The record's title in full: a card never shows one cut with an ellipsis."""
    t = r["title"] if "…" not in r["title"] else (r.get("title_full") or r["title"])
    return re.sub(r"\s+", " ", plain(t)).strip()


def _later(lib: dict, r: dict) -> int | None:
    """How many later papers came close to an open question (read from its result card)."""
    sp = lib.get("snapshot_path", "/data")
    d = DATA if sp == "/data" else DATA / sp.removeprefix("/data/")
    try:
        rec = json.loads((DATA / "questions" / f"{r['qid']}.json").read_text())
        card_ = json.loads((d / "opportunity" / f"{rec['result_slug']}.json").read_text())
        n = (card_.get("component_scores") or {}).get("near_later")
        return int(n) if n is not None else None
    except Exception:
        return None


def what(r: dict, libs: dict, terrains: dict, words: dict[str, str]) -> dict:
    lib = libs.get(r["library"], {})
    name = lib.get("name") or r["library"]
    if r["status"] != "listed":
        st = "gone"
    elif r["kind"] == "disagreement":
        st = {"genuine": "real", "artifact": "set-aside", "duplicate": "set-aside"}.get(r.get("verdict") or "", "unchecked")
    elif r["kind"] == "limitation":
        st = "limit"
    else:
        st = "open"
    less_sure = r.get("verdict") == "artifact" and re.match(r"less sure:|possible disagreement \(less sure\)", r["title"], re.I)   # as lib/pairTitle.ts isLessSure
    word = words["less-sure" if st == "set-aside" and less_sure else "duplicate" if st == "set-aside" and r["verdict"] == "duplicate" else st]
    note = {"set-aside": SET_ASIDE_NOTE, "unchecked": UNCHECKED_NOTE}.get(st, NOTE.get(r["kind"], NOTE["open question"]))
    tr = terrains.get(r["library"])
    mark = next((m for m in (tr or {}).get("marks", []) if m["id"] == r["qid"]), None)
    later = _later(lib, r) if r["kind"] == "open question" else None
    lines = [f"First seen {r.get('first_seen') or 'unknown'} · {r.get('events', 0)} dated event{'' if r.get('events', 0) == 1 else 's'}"]
    if r["kind"] == "open question":
        lines.insert(0, (f"{later} later papers on close topics; none found to follow it up." if later is not None
                         else "No later paper in the library followed it up."))
    scope = f"Within the {name} library's {lib.get('n_papers', '')} papers".replace("  ", " ")
    return {"qid": r["qid"], "mark_status": st if r["kind"] == "disagreement" else None, "eyebrow": f"{KIND.get(r['kind'], r['kind'])} · {scope}", "status": (st, word),
            "title": whole_title(r), "lines": lines, "kind": {"open question": "open", "disagreement": "disagreement", "limitation": "limit"}[r["kind"]],
            "lit": (mark or {}).get("pts"), "n": (tr or {}).get("n"),
            "note": (re.split(r"(?<=\.)\s", lib["not_advice_note"])[0] if lib.get("not_advice_note")
                     else note)}


def main(argv: list[str]) -> int:
    from playwright.sync_api import sync_playwright
    t = tokens()
    words = status_words()
    site = json.loads((FE / "site.config.json").read_text())["siteName"]
    libs = {l["slug"]: l for l in json.loads((DATA / "libraries.json").read_text())["libraries"]}
    recs = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    terrains = {p.stem: json.loads(p.read_text()) for p in TERRAIN.glob("*.json")}
    OUT.mkdir(parents=True, exist_ok=True)
    mp = OUT / "manifest.json"
    published = json.loads(mp.read_text()) if mp.exists() else {}
    old = {} if "--all" in argv else published
    new, jobs = {}, []
    for r in recs:
        if r["kind"] == "disagreement" and r.get("verdict") != "genuine" and r["qid"] not in published:
            continue                      # thousands of unreviewed or set-aside flags: the page uses its library's image
        w = what(r, libs, terrains, words)
        h = hashlib.sha1(json.dumps([w, t, site, drawn_by()], sort_keys=True).encode()).hexdigest()[:16]
        new[r["qid"]] = h
        if old.get(r["qid"]) != h or not (OUT / f"{r['qid']}.jpg").exists():
            draw = partial(card, t, site, w["eyebrow"], lines=w["lines"], note=w["note"], terrain=terrains.get(r["library"]),
                           lit=w["lit"], kind=w["kind"], status=w["status"], url=f"research-map.com/q/{r['qid']}/")
            # the second card is for a title too long for any image: it names the record instead of cutting the title
            jobs.append((OUT / f"{r['qid']}.jpg", draw(title=w["title"]), draw(title=f"Question record {r['qid']}")))
    if jobs:
        with sync_playwright() as p:
            br = p.chromium.launch(channel="chrome", headless=True)
            pg = br.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
            for path, doc, unnamed in jobs:
                pg.set_content(doc)
                pg.wait_for_timeout(80)
                try:
                    fit_title(pg)
                except ValueError as e:               # one long title must not stop a weekly run
                    print(f"{path.name}: {e}; the image names the record instead")
                    pg.set_content(unnamed)
                    pg.wait_for_timeout(80)
                pg.screenshot(path=str(path), type="jpeg", quality=82)
            br.close()
    mp.write_text(json.dumps(dict(sorted(new.items())), indent=1) + "\n")
    bad = [p.name for p, *_ in jobs if p.stat().st_size >= MAX_BYTES]
    print(f"record share images: {len(jobs)} rendered, {len(new) - len(jobs)} up to date"
          + (f"; over {MAX_BYTES // 1000} KB: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
