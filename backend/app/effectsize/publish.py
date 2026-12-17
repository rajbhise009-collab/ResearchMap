"""Publish extracted effect sizes for the disagreement pages (reads data/effectsize, writes
frontend/public/data/library/<slug>/effects/<result slug>.json). Deterministic; no API call.

One file per disagreement result that has at least one extracted side: {a, b} where each side is the extraction record
(or null when that side has none). Nothing is pooled or combined and no verdict is written. With nothing extracted no
file is written and the page shows nothing.

  python -m backend.app.effectsize.publish
"""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.config import REPO_ROOT
from backend.app.effectsize import extract as E

PUB = REPO_ROOT / "frontend" / "public" / "data"


def _libs(pub: Path) -> list[tuple[str, Path]]:
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    return [(l["slug"], pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/"))
            for l in libs]


def _public(rec: dict) -> dict:
    """What a visitor may see: the pipeline's own bookkeeping (prompt hash) stays out of the published file."""
    return {k: v for k, v in rec.items() if k not in ("prompt_hash",)}


def write(pub: Path | None = None, data: Path | None = None) -> int:
    pub, data = pub or PUB, data or E.OUT
    n = 0
    for slug, d in _libs(pub):
        ext = data / slug
        out = d / "effects"
        for old in out.glob("*.json") if out.exists() else []:
            old.unlink()                                   # regenerated each time: what is on disk is what is shown
        if not ext.exists():
            continue
        for f in sorted((d / "opportunity").glob("*.json")):
            c = json.loads(f.read_text())
            if c.get("gap_type") != "disagreement" or c.get("status_change"):
                continue
            side = {}
            for s in ("a", "b"):
                pid, txt = c.get(f"{s}_paper_id"), c.get(f"{s}_text")
                rec = ext / f"{pid.rsplit(':', 1)[-1]}-{E.claim_key(pid, txt)}.json" if pid and txt else None
                side[s] = _public(json.loads(rec.read_text())) if rec and rec.exists() else None
            if side["a"] or side["b"]:
                out.mkdir(exist_ok=True)
                (out / f"{c.get('slug') or f.stem}.json").write_text(json.dumps(side, ensure_ascii=False))
                n += 1
    return n


def main() -> int:
    print(f"effect-size files written: {write()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
