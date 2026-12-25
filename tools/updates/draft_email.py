"""Draft the email update: new, listed disagreements since a date. Writes a file; sends nothing.

    python tools/updates/draft_email.py --since 2026-12-22

Free: reads the published snapshot only, no network and no model calls.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
SITE = "https://www.research-map.com"


def new_disagreements(since: str, data: Path = DATA) -> list[dict]:
    """Listed disagreements first seen on or after `since` that passed the AI audit, newest first."""
    items = json.loads((data / "questions" / "index.json").read_text())["items"]
    keep = [i for i in items if i["kind"] == "disagreement" and i["status"] == "listed"
            and i.get("verdict") == "genuine" and i["first_seen"] >= since]
    return sorted(keep, key=lambda i: (i["first_seen"], i["qid"]), reverse=True)


def pick(items: list[dict], n: int) -> list[dict]:
    """Up to n, taking one library at a time so no single field fills the email."""
    by_library: dict[str, list[dict]] = {}
    for item in items:
        by_library.setdefault(item["library"], []).append(item)
    out: list[dict] = []
    while len(out) < n and any(by_library.values()):
        for queue in by_library.values():
            if queue and len(out) < n:
                out.append(queue.pop(0))
    return out


def summary(item: dict, data: Path) -> tuple[str, str]:
    """The topic, and the audit's one line on what each paper found."""
    record = json.loads((data / "questions" / f"{item['qid']}.json").read_text())
    topic = re.sub(r":\s*two papers disagree\b.*$", "", record["title"], flags=re.S).strip()
    slug = record.get("result_slug")
    result = data / "library" / item["library"] / "opportunity" / f"{slug}.json"
    if not slug or not result.exists():
        return topic, ""
    return topic, ((json.loads(result.read_text()).get("consumer") or {}).get("verdict_reason") or "").strip()


def draft(items: list[dict], total: int, data: Path = DATA) -> str:
    lines = ["Subject: Two studies, two answers", "",
             f"{total} new disagreement{'s' if total != 1 else ''} in the libraries. Here {'are' if len(items) != 1 else 'is'} {len(items)}:", ""]
    for item in items:
        topic, reason = summary(item, data)
        lines += [f"**{topic}**", *([reason] if reason else []), f"{SITE}/q/{item['qid']}/", ""]
    lines += ["Checked by AI, not by an expert. Read both papers before you rely on one.", "", "ResearchMap"]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", default=(dt.date.today() - dt.timedelta(days=7)).isoformat())
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--out", type=Path, default=ROOT / "scratch" / "updates-email.md")
    a = ap.parse_args()
    dt.date.fromisoformat(a.since)
    found = new_disagreements(a.since)
    if not found:
        print(f"Nothing new since {a.since}: no email this time.")
        return 0
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(draft(pick(found, a.n), len(found)))
    print(f"{len(found)} new since {a.since}; draft in {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
