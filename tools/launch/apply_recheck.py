"""Write the 2026-12-24 re-check of the listed disagreements into the audit files (data/domains/<slug>/reasoning/contradiction_audit.json).

  .venv/bin/python tools/launch/apply_recheck.py --from DIR            # check only: every pair judged, every quote found word for word
  .venv/bin/python tools/launch/apply_recheck.py --from DIR --write    # the same checks, then write

The verdicts were read by Claude (AI) in a build session from passages code pulled out of the papers (tools/launch/passages.py).
This code decides nothing: it refuses a missing pair, an unknown verdict, or a quote that is not in the paper's text, and keeps
each verdict it replaces under "previous". A pair that fails stops being listed and counted; its page stays with a dated status.
Which text each side was checked against is worked out here from what was downloaded, never taken from the reader.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.api import contradiction_audit as CA  # noqa: E402

DATE = "2026-12-24"
VERDICTS = {"keep", "less_sure", "not_a_disagreement"}
AGAINST = {2: "full text", 1: "full text of one paper", 0: "abstracts"}


def flat(s: str) -> str:
    s = (s or "").lower().replace("\u00ad", "").replace("\ufb01", "fi").replace("\ufb02", "fl")
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)
    s = re.sub(r"[\u2018\u2019\u201c\u201d\"'`]", "", s)
    return re.sub(r"[\s-]+", "", s)


def sources(side: dict) -> list[str]:
    from backend.app.ingestion.fulltext import load_cached_fulltext
    return [side["abstract"], (load_cached_fulltext(f"openalex:{side['wid']}") or "") if side["full_text"] else ""]


def problems(pairs: list[dict], got: dict[str, dict]) -> list[str]:
    out = [f"not judged: {p['slug']}" for p in pairs if p["slug"] not in got]
    out += [f"unknown pair: {s}" for s in got if s not in {p["slug"] for p in pairs}]
    for p in pairs:
        r = got.get(p["slug"])
        if not r:
            continue
        if r.get("verdict") not in VERDICTS or not (r.get("reason") or "").strip():
            out.append(f"{p['slug']}: verdict or reason missing")
        for q, side in (("quote_a", p["sides"][0]), ("quote_b", p["sides"][1])):
            words = flat(r.get(q))
            if len(words) < 25 or not any(words in flat(t) for t in sources(side)):
                out.append(f"{p['slug']}: {q} is not in the paper's text")
    return out


def apply(pairs: list[dict], got: dict[str, dict], opp) -> dict[str, dict]:
    """{library: audit file with the re-check written in}."""
    files: dict[str, dict] = {}
    for p in pairs:
        r, o = got[p["slug"]], opp(p)
        audit = files.setdefault(p["lib"], CA.load_audit(p["lib"]))
        ids = (o["a_paper_id"], o["b_paper_id"], o["a_text"], o["b_text"])
        key = lambda v: (CA._full_key if v.get("full_text") else CA._key)(v["a_paper_id"], v["b_paper_id"],  # noqa: E731
                                                                          v.get("a_text_starts", ""), v.get("b_text_starts", ""))
        hit = [v for v in audit["verdicts"] if v["verdict"] == "genuine" and key(v) in (CA._full_key(*ids), CA._key(*ids))]
        if len(hit) != 1:
            raise SystemExit(f"{p['slug']}: {len(hit)} audit records match")
        v = hit[0]
        against = AGAINST[sum(s["full_text"] for s in p["sides"])]
        v["checked_against"], v["rechecked"] = against, DATE
        flip = v["a_paper_id"] != o["a_paper_id"]
        qa, qb = (r["quote_b"], r["quote_a"]) if flip else (r["quote_a"], r["quote_b"])
        v["quotes"] = {"a": qa, "b": qb}
        if r.get("why_they_may_differ"):
            v["why_they_may_differ"] = r["why_they_may_differ"]
        if r["verdict"] != "keep":
            v["previous"] = {k: v.get(k) for k in ("verdict", "reason", "date", "basis")}
            v.update(verdict="artifact", second_read=r["verdict"], reason=r["reason"], date=DATE,
                     basis=f"second check by Claude (AI) against the {against if against != 'abstracts' else 'source abstracts'}")
        else:
            v["recheck_reason"] = r["reason"]
    return files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True, help="folder with batch*.jsonl")
    ap.add_argument("--pairs", required=True, help="pairs.json written by passages.py")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    pairs = json.loads(Path(a.pairs).read_text())
    rows = [json.loads(ln) for f in sorted(Path(a.src).glob("batch*.jsonl")) for ln in f.read_text().splitlines() if ln.strip()]
    got = {r["slug"]: r for r in rows}
    bad = problems(pairs, got) + ([f"{len(rows) - len(got)} pairs judged twice"] if len(rows) != len(got) else [])
    print(Counter(r["verdict"] for r in rows), "| problems:", len(bad))
    if bad:
        print("\n".join(bad[:40]))
        return 1
    files = apply(pairs, got, lambda p: json.loads(
        (REPO / "frontend/public/data/library" / p["lib"] / "opportunity" / f"{p['slug']}.json").read_text()))
    if a.write:
        for slug, d in files.items():
            CA._audit_path(slug).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
        print("written:", ", ".join(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
