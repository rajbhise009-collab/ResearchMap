#!/usr/bin/env python3
"""Add specific papers to a library on the owner's decision, outside the
weekly run (for example the 2018 PREDIMED republication, docs/proposals/
2026-12-08-predimed-2018.md).

  python tools/grow/owner_add.py --library diet-and-mortality --wid W2807970930 \\
      --reason "retraction follow-up: republication of W2166000498"            # dry run (free)
  python tools/grow/owner_add.py ... --pay --cap 10                           # paid, hard cap ₹10

Dry run (the default): fetches the OpenAlex record (1 credit) and the open
full text, runs the same rubric, core scope and duplicate checks as weekly
growth, and prints the projected cost. Nothing is written, nothing is paid.

--pay: needs --cap (₹, a hard cap for everything this process spends). Every
paid call is refused past ledger-now + cap (RUN_CAP_LEDGER_INR, checked at
call time), and each step must also fit the cap on its padded projection.
Extraction (--mode batch, the default, half the price: submitted, waited
for and collected in this run; if the wait runs out the batch stays pending
and the next weekly run collects it, paying nothing twice; --mode sync:
interactive), then the library's usual follow-on checks within what is
left of the cap. The
data is written to the checkout only: publishing goes through a pull
request and every gate, as always. Deterministic code; the LLM only
extracts (LLMs extract, code reasons).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.grow import core  # noqa: E402

OWNER_REASON = "snowball"        # the candidate rule's rank key; found_via is overwritten below


def check(slug: str, wids: list[str], reason: str, cl, *, ref: dt.date) -> dict:
    """Free: record, rubric, core scope, dedupe, full text, projection."""
    records = core.fetch_records(cl.openalex, wids)
    cands = [{"wid": w, "reason": OWNER_REASON, "detail": reason,
              "cited_by_count": (records.get(w) or {}).get("cited_by_count") or 0} for w in wids]
    chosen, drops = core.select(slug, cands, records, ref=ref, cap=len(wids))
    items = []
    for e, r in chosen:
        e.update({"added_by": "owner", "found_via": "owner decision", "found_via_detail": reason})
        try:
            src = cl.fulltext(e, r)
        except Exception as ex:  # noqa: BLE001  (no full text: abstract only, reported)
            src, e["fulltext_error"] = None, type(ex).__name__
        e["input_source"] = "fulltext" if src else "abstract_only"
        e["fulltext_source"] = src
        e["abstract_only"] = not src
        prompt, src2, inr = core._prompt_for(e)
        items.append({"entry": e, "record": r, "prompt": prompt, "src": src2, "inr": inr,
                      "inr_sync": inr * core.SYNC_COST_FACTOR})
    return {"slug": slug, "items": items, "dropped": drops,
            "missing": [w for w in wids if w not in records]}


def projection(items: list[dict], followon_ratio: float = 0.537) -> dict:
    """Padded projections, in ₹ (followon_ratio: the ledger's follow-on spend
    as a share of extraction spend over recent growth runs)."""
    batch = sum(i["inr"] for i in items) * core.EXTRACTION_MULT
    sync = sum(i["inr_sync"] for i in items) * core.EXTRACTION_MULT
    return {"extraction_batch_padded": round(batch, 2), "extraction_sync_padded": round(sync, 2),
            "followon_estimate": round(batch * followon_ratio, 2),
            "total_sync_estimate": round(sync + batch * followon_ratio, 2)}


def pay(slug: str, items: list[dict], cl, *, cap: float, ref: dt.date, mode: str = "batch",
        wait_s: float = 3 * 3600, poll_s: float = 60) -> dict:
    from backend.app.extraction.spend_ledger import SpendLedger
    l0 = SpendLedger.load().snapshot()["cumulative_inr"]
    os.environ["RUN_CAP_LEDGER_INR"] = str(round(l0 + cap, 6))      # hard: refused at call time past this
    budget = core.Budget(cap)
    out = {"ledger_before_inr": round(l0, 4), "cap_inr": cap, "mode": mode}
    if mode == "sync":
        out["extraction"] = core.extract_sync(slug, cl, budget, items, ref=ref)
    else:
        out["submitted"] = core.submit(slug, cl, budget, items, ref=ref)
        deadline = time.time() + wait_s
        while True:
            r = core.collect(slug, cl, ref=ref)
            if r["status"] != "pending" or time.time() > deadline:
                break
            time.sleep(poll_s)
        out["extraction"] = r
    if out["extraction"].get("added"):
        out["followon"] = core.followon(slug, cl, budget)
    out["ledger_after_inr"] = round(SpendLedger.load().snapshot()["cumulative_inr"], 4)
    out["spent_inr"] = round(out["ledger_after_inr"] - l0, 4)
    out["budget_lines"] = budget.lines
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--library", required=True)
    ap.add_argument("--wid", action="append", required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--pay", action="store_true")
    ap.add_argument("--cap", type=float, help="₹, hard cap for this process (required with --pay)")
    ap.add_argument("--mode", choices=("batch", "sync"), default="batch")
    a = ap.parse_args(argv)
    if a.pay and not (a.cap and a.cap > 0):
        print("refused: --pay needs --cap (₹, > 0)")
        return 2
    from backend.app.grow.clients import make_clients
    ref = dt.date.today()
    cl = make_clients()
    res = check(a.library, [w.upper() for w in a.wid], a.reason, cl, ref=ref)
    proj = projection(res["items"])
    for it in res["items"]:
        e = it["entry"]
        print(f"{e['wid']}  {e['title']} ({e['year']})  read from: {it['src']}"
              f"  ({e.get('fulltext_source') or 'no open full text'})")
    print(json.dumps({"dropped": res["dropped"], "missing": res["missing"], "projection_inr": proj}, indent=1))
    if not res["items"]:
        print("nothing to add")
        return 1
    if not a.pay:
        print("dry run: nothing written, nothing spent")
        return 0
    need = proj["extraction_sync_padded" if a.mode == "sync" else "extraction_batch_padded"]
    if need > a.cap:
        print(f"refused: extraction alone (₹{need:.2f} padded) exceeds the cap ₹{a.cap:.2f}")
        return 2
    if core.pending_path(a.library).exists():
        print(f"refused: {a.library} already has a batch pending (the weekly run collects it first)")
        return 2
    out = pay(a.library, res["items"], cl, cap=a.cap, ref=ref, mode=a.mode)
    print(json.dumps(out, indent=1, default=str))
    return 0 if out["extraction"].get("added") else 1


if __name__ == "__main__":
    raise SystemExit(main())
