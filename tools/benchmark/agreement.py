#!/usr/bin/env python3
"""Benchmark kit, step 2: agreement statistics. Standard library only.

  python3 tools/benchmark/agreement.py KEY.json RATINGS.csv [RATINGS2.csv ...]

For each item type (status, disagreement, open_question) and overall:
  - rater vs system: n rated, percent agreement, Cohen's kappa, with a
    seeded bootstrap 95% interval (2,000 resamples of items)
  - rater vs rater (when two or more raters): the same, pairwise
"Can't tell" answers are counted and reported, and left out of agreement
and kappa (they are not a verdict). Open questions have a single system
label (every listed item is claimed to be a real open question), so for
them kappa is undefined; the share rated "real" is reported instead.
"""
from __future__ import annotations

import csv
import itertools
import json
import random
import sys
from collections import Counter
from pathlib import Path

CANT = "can't tell"
SEED, BOOT = 20261208, 2000


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """Cohen's kappa for two equal-length label lists; None if undefined
    (no items, or chance agreement is 1)."""
    n = len(a)
    if n == 0 or n != len(b):
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe >= 1 else (po - pe) / (1 - pe)


def percent_agreement(a: list[str], b: list[str]) -> float | None:
    return sum(x == y for x, y in zip(a, b)) / len(a) if a else None


def bootstrap(a: list[str], b: list[str], fn, seed: int = SEED, n: int = BOOT) -> tuple[float, float] | None:
    if len(a) < 2:
        return None
    rng = random.Random(seed)
    idx = range(len(a))
    vals = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        v = fn([a[i] for i in s], [b[i] for i in s])
        if v is not None:
            vals.append(v)
    if not vals:
        return None
    vals.sort()
    return round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals)) - 1], 3)


def load_ratings(paths: list[Path]) -> dict[str, dict[str, str]]:
    """{rater: {item_id: rating}}"""
    out: dict[str, dict[str, str]] = {}
    for p in paths:
        for row in csv.DictReader(p.open()):
            out.setdefault(row["rater"], {})[row["item_id"]] = row["rating"]
    return out


def _pairs(key: dict, x: dict[str, str], y: dict[str, str] | None, typ: str | None):
    a, b, cant = [], [], 0
    for iid, k in key["items"].items():
        if typ and k["type"] != typ:
            continue
        rx = x.get(iid)
        ry = (y or {}).get(iid) if y is not None else k.get("system_option")
        if rx is None or ry is None:
            continue
        if rx == CANT or ry == CANT:
            cant += 1
            continue
        a.append(rx)
        b.append(ry)
    return a, b, cant


def _stats(a, b, cant) -> dict:
    pa, k = percent_agreement(a, b), cohen_kappa(a, b)
    return {"n": len(a), "cant_tell": cant,
            "percent_agreement": None if pa is None else round(100 * pa, 1),
            "percent_ci": (lambda ci: ci and (round(100 * ci[0], 1), round(100 * ci[1], 1)))(bootstrap(a, b, percent_agreement)),
            "kappa": None if k is None else round(k, 3), "kappa_ci": bootstrap(a, b, cohen_kappa)}


def report(key: dict, ratings: dict[str, dict[str, str]]) -> dict:
    types = sorted({k["type"] for k in key["items"].values()})
    out = {"rater_vs_system": {}, "rater_vs_rater": {}}
    for r, rs in sorted(ratings.items()):
        out["rater_vs_system"][r] = {t: _stats(*_pairs(key, rs, None, t)) for t in types}
        out["rater_vs_system"][r]["all"] = _stats(*_pairs(key, rs, None, None))
        oq = [v for i, v in rs.items() if key["items"].get(i, {}).get("type") == "open_question" and v != CANT]
        if oq:
            out["rater_vs_system"][r]["open_question"]["share_rated_real"] = round(
                100 * sum(v == "a real, specific open question" for v in oq) / len(oq), 1)
    for (r1, x), (r2, y) in itertools.combinations(sorted(ratings.items()), 2):
        out["rater_vs_rater"][f"{r1}~{r2}"] = {t: _stats(*_pairs(key, x, y, t)) for t in types}
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print(__doc__)
        return 2
    key = json.loads(Path(argv[0]).read_text())
    print(json.dumps(report(key, load_ratings([Path(p) for p in argv[1:]])), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
