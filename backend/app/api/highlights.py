"""Home-page highlight cards: a few real question records, picked by code
from the published data and rotated by the weekly run.

  python -m backend.app.api.highlights    # writes frontend/public/data/highlights.json

Not a ranking and no scores: each slot draws from a pool of eligible
records (sorted by id) at a position set by a hash of the latest weekly
run's label (data/grow/runs.json) and the slot name. A new weekly run
gives a new draw; the same data always gives the same cards.

Slots (each only when its pool is not empty):
  open question       a listed open question
  disagreement        a listed disagreement audited (by AI during the build) as a real conflict
  limitation          a listed limitation reported by several papers
  open question       a listed open question from a library not shown yet
Libraries already shown are avoided where the pool allows.
Deterministic; no LLM.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
RUNS = REPO_ROOT / "data" / "grow" / "runs.json"

SLOTS = [
    ("open-question", "An open question", lambda r: r["kind"] == "open question"),
    ("disagreement", "A disagreement audited as real",
     lambda r: r["kind"] == "disagreement" and r.get("verdict") == "genuine"),
    ("limitation", "A limitation several papers report", lambda r: r["kind"] == "limitation"),
    ("open-question-2", "Another open question", lambda r: r["kind"] == "open question"),
]


def rotation_key(runs_path: Path = RUNS) -> str:
    """The latest weekly run's label (changes once per run); "initial" before any run."""
    try:
        runs = json.loads(runs_path.read_text()).get("runs") or []
    except FileNotFoundError:
        runs = []
    labels = sorted(str(r.get("label") or "") for r in runs if r.get("label"))
    return labels[-1] if labels else "initial"


def _draw(pool: list[dict], key: str, slot: str) -> dict:
    h = int(hashlib.sha1(f"{key}|{slot}".encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def pick(records: list[dict], key: str) -> list[dict]:
    listed = sorted((r for r in records if r.get("status") == "listed"), key=lambda r: r["qid"])
    out, used_libs, used_ids = [], set(), set()
    for slot, label, ok in SLOTS:
        pool = [r for r in listed if ok(r) and r["qid"] not in used_ids]
        fresh = [r for r in pool if r["library"] not in used_libs]
        pool = fresh or ([] if slot == "open-question-2" else pool)
        if not pool:
            continue
        r = _draw(pool, key, slot)
        used_ids.add(r["qid"])
        used_libs.add(r["library"])
        out.append({"slot": slot, "label": label, "qid": r["qid"], "kind": r["kind"],
                    "library": r["library"], "title": r["title"],
                    **({"title_full": r["title_full"]} if r.get("title_full") else {}),
                    "verdict": r.get("verdict"),
                    "status": r["status"], "first_seen": r.get("first_seen"), "events": r.get("events", 0)})
    return out


def build() -> dict:
    recs = json.loads((PUB / "questions" / "index.json").read_text())["items"]
    key = rotation_key()
    return {"note": "Picked by code in rotation from the question records; a new draw each weekly run. "
                    "Not a ranking: no record is scored or preferred.",
            "rotation": key, "items": pick(recs, key)}


def main() -> int:
    out = build()
    (PUB / "highlights.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"highlights: {len(out['items'])} cards (rotation {out['rotation']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
