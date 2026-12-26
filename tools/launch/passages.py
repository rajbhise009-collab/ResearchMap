"""The passages behind each listed disagreement, for the re-check in session (owner decision 2026-12-24).

  .venv/bin/python tools/launch/passages.py --out DIR            # free, offline: one text file per 24 pairs + pairs.json

Code picks the passages; the reader judges only from what is printed. For each paper of a pair: its abstract, and when its
full text was downloaded the three windows of text that share the most rare words and numbers with the two claims (inverse
document frequency over that paper's own windows). Every passage is a verbatim slice of the paper with its place in the text,
so it can be found again. Nothing here scores or ranks a disagreement.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.launch import disagreement_papers as D  # noqa: E402

STOP = set("the a an of and or to in on for with by from at as is are was were be been that this these those it its their our we "
           "not no than more less between among into when which who whom whose while there have has had can may might will would "
           "study studies paper results result effect effects associated association significant significantly".split())
WINDOW, STEP = 110, 55             # words


def terms(s: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z]+|\d+(?:[.,]\d+)*", (s or "").lower()):
        if w[0].isdigit():
            out.add(w.replace(",", ""))
        elif len(w) > 2 and w not in STOP:
            out.add(re.sub(r"(ies|es|s|ing|ed|ly)$", "", w) if len(w) > 5 else w)
    return out


def windows(text: str) -> list[tuple[int, str]]:
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    return [(spans[i][0], text[spans[i][0]:spans[min(i + WINDOW, len(spans)) - 1][1]]) for i in range(0, max(1, len(spans) - STEP), STEP)] if spans else []


def best(text: str, own: str, other: str, n: int = 3) -> list[dict]:
    ws = windows(text)
    ts = [terms(w) for _, w in ws]
    df = Counter(t for s in ts for t in s)
    idf = {t: math.log(1 + len(ws) / c) for t, c in df.items()}
    o, x = terms(own), terms(other)
    scored = sorted(((sum(idf[t] for t in s & o) + 0.4 * sum(idf[t] for t in (s & x) - o), -k) for k, s in enumerate(ts)), reverse=True)
    out: list[dict] = []
    for sc, k in scored:
        at, w = ws[-k]
        if sc <= 0 or len(out) == n:
            break
        if all(abs(at - p["at"]) > len(w) * 0.6 for p in out):
            out.append({"at": at, "part": round(at / max(1, len(text)), 2), "text": re.sub(r"\s+", " ", w)})
    return out


def dossier() -> list[dict]:
    from backend.app.ingestion.fulltext import load_cached_fulltext
    P = D.papers()
    out = []
    for p in D.pairs():
        o = json.loads((D.PUB / "library" / p["lib"] / "opportunity" / f"{p['slug']}.json").read_text())
        sides = []
        for s, other in (("a", "b"), ("b", "a")):
            wid = o[f"{s}_paper_id"].split(":")[1]
            e = P[wid]["entry"]
            full = load_cached_fulltext(f"openalex:{wid}")
            full = full if full and len(full) >= D.MIN_CHARS else None
            sides.append({"wid": wid, "title": e.get("title"), "year": e.get("year"), "venue": e.get("venue"), "doi": e.get("doi"),
                          "claim": o[f"{s}_text"], "abstract": e.get("abstract") or "", "full_text": bool(full),
                          "passages": best(D.trim_references(full), o[f"{s}_text"], o[f"{other}_text"]) if full else []})
        out.append({"lib": p["lib"], "slug": p["slug"], "topic": (o.get("audit") or {}).get("topic"),
                    "reason": (o.get("audit") or {}).get("reason"), "sides": sides})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--per", type=int, default=24)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ds = dossier()
    (out / "pairs.json").write_text(json.dumps(ds, indent=1, ensure_ascii=False))
    for k in range(0, len(ds), a.per):
        L = []
        for n, d in enumerate(ds[k:k + a.per], k + 1):
            L.append(f"\n### {n} [{d['lib']}] {d['reason']}")
            for s, x in zip("AB", d["sides"]):
                L.append(f"{s} ({x['year']}) {x['title']}\n  CLAIM: {x['claim']}")
                if x["full_text"]:
                    L += [f"  [{int(p['part'] * 100)}%] {p['text']}" for p in x["passages"]]
                else:
                    L.append(f"  ABSTRACT: {x['abstract'][:1500]}")
        (out / f"batch{k // a.per + 1:02d}.txt").write_text("\n".join(L) + "\n")
    n_full = Counter(sum(s["full_text"] for s in d["sides"]) for d in ds)
    print(len(ds), "pairs; both in full", n_full[2], "one in full", n_full[1], "abstracts only", n_full[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
