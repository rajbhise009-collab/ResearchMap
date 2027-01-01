"""A share image (1200x630) for every topic page, in the same look as the library and record images. Free; offline; system
Chrome via Playwright.

  .venv/bin/python tools/og/make_topic_images.py          # only images that are out of date
  .venv/bin/python tools/og/make_topic_images.py --all

Reads the questions from frontend/lib/topics.ts. Writes frontend/public/og/topics/<slug>.jpg (each < 120 KB) and
manifest.json, the question each image shows (backend/tests/test_share_images.py compares the two).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_og_images import FE, card, fit_title, tokens  # noqa: E402

OUT = FE / "public" / "og" / "topics"
MAX_BYTES = 120_000


def topics() -> list[dict]:
    """slug, library and question of every topic page."""
    got = re.findall(r'slug: "([^"]+)", library: "([^"]+)",\s*question: "([^"]+)"', "".join(f.read_text() for f in sorted((FE / "lib").glob("topics*.ts"))))
    return [{"slug": s, "library": lib, "question": q} for s, lib, q in got]


def main(argv: list[str]) -> int:
    from playwright.sync_api import sync_playwright
    data = FE / "public" / "data"
    site = json.loads((FE / "site.config.json").read_text())["siteName"]
    libs = {x["slug"]: x for x in json.loads((data / "libraries.json").read_text())["libraries"]}
    OUT.mkdir(parents=True, exist_ok=True)
    mp, want = OUT / "manifest.json", {t["slug"]: t["question"] for t in topics()}
    old = json.loads(mp.read_text()) if mp.exists() and "--all" not in argv else {}
    jobs = [t for t in topics() if old.get(t["slug"]) != t["question"] or not (OUT / f"{t['slug']}.jpg").exists()]
    if jobs:
        with sync_playwright() as p:
            br = p.chromium.launch(channel="chrome", headless=True)
            pg = br.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
            for t in jobs:
                ter = data / "terrain" / f"{t['library']}.json"
                note = "Research-literature analysis. Not medical advice." if libs[t["library"]].get("not_advice_note") else "A starting point, not a verdict."
                pg.set_content(card(tokens(), site, "What studies found", t["question"], ["Each side in the papers' own words, with links."], note,
                                    terrain=json.loads(ter.read_text()) if ter.exists() else None, url="research-map.com/topics/"))
                pg.wait_for_timeout(150)
                fit_title(pg)
                pg.screenshot(path=str(OUT / f"{t['slug']}.jpg"), type="jpeg", quality=82)
            br.close()
    mp.write_text(json.dumps(want, indent=1, ensure_ascii=False) + "\n")
    bad = [t["slug"] for t in jobs if (OUT / f"{t['slug']}.jpg").stat().st_size >= MAX_BYTES]
    print(f"topic share images: {len(jobs)} rendered" + (f"; too big: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
