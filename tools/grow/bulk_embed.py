"""Bulk grow: embed the claims and future-work texts that have no cached vector (Gemini, paid).

  python tools/grow/bulk_embed.py                      # what is missing and its cost (free)
  python tools/grow/bulk_embed.py --pay --cap-inr 214  # embed; re-run to resume

Every call goes through the money rule and the Gemini ledger, and is refused once this command (all its
runs together: the starting total is kept in data/bulk/embed.json) would pass --cap-inr.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


class Patient:
    """The embedding client, waiting out rate limits (a refused call is not billed). Says Google's reason."""
    BATCH = 100
    WAITS_S = (15, 30, 60, 60, 60, 120)

    def __init__(self, stage: str):
        from backend.app.relationships.embeddings import GeminiEmbeddingClient
        self.c = GeminiEmbeddingClient(stage=stage)

    def embed(self, texts):
        import httpx
        for wait in (*self.WAITS_S, None):
            try:
                return self.c.embed(texts)
            except httpx.HTTPStatusError as e:
                code = e.response.status_code
                try:
                    why = e.response.json()["error"]["message"][:300]
                except Exception:  # noqa: BLE001
                    why = ""
                print(time.strftime("[%H:%M]"), f"HTTP {code}: {why}", flush=True)
                if wait is None or code not in (429, 500, 502, 503, 504):
                    raise SystemExit(f"STOPPED: HTTP {code}. Everything returned so far is saved; re-run to resume.") from None
                time.sleep(wait)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pay", action="store_true")
    ap.add_argument("--cap-inr", type=float, default=0.0)
    a = ap.parse_args(argv)
    if a.pay and a.cap_inr <= 0:
        ap.error("--pay needs --cap-inr")
    from backend.app.extraction.spend_ledger import SpendLedger
    from backend.app.reasoning import library_corpus as L
    reg = json.loads((REPO / "data" / "library_registry.json").read_text())["libraries"]
    slugs = [x["slug"] for x in reg if x["status"] == "built" and not x["frozen"]]
    if a.pay:
        sp = REPO / "data" / "bulk" / "embed.json"
        if not sp.exists():
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps({"ledger_at_start_inr": SpendLedger.load().snapshot()["cumulative_inr"]}))
        start = json.loads(sp.read_text())["ledger_at_start_inr"]
        os.environ["RUN_CAP_LEDGER_INR"] = repr(start + a.cap_inr)
    total = 0.0
    for s in slugs:
        for fn in (L.embed_claims, L.embed_future_work):
            r = fn(s, dry_run=not a.pay, client=Patient(f"embed_{s}") if a.pay else None)
            total += r["projected_inr"]
            print(time.strftime("[%H:%M]"), s, fn.__name__, r["to_embed"], f"INR {r['projected_inr']:.2f}", flush=True)
    print(f"{'DONE' if a.pay else 'dry run'}: INR {total:.2f}")
    if a.pay:
        print(f"this command so far: INR {SpendLedger.load().snapshot()['cumulative_inr'] - start:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
