"""Record an owner top-up in config/money.json as its own commit (prepared 2026-12-20; run only with the
owner's amount). The ledgers are never touched: only the account total the money rule reads.

  .venv/bin/python tools/money/topup.py --provider anthropic --add 25 --date 2026-12-21            # shows the change
  .venv/bin/python tools/money/topup.py --provider anthropic --add 25 --date 2026-12-21 --commit   # writes + commits

anthropic: adds USD to anthropic.account_total_usd. gemini: adds INR to account_total_inr (the Gemini ceiling
is account_total_inr - safety_buffer_inr). Each top-up is listed in "topups" with its date and amount.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CFG = REPO / "config" / "money.json"


def apply(cfg: dict, provider: str, add: float, date: str) -> tuple[dict, str]:
    if add <= 0:
        raise ValueError("a top-up must be positive")
    new = json.loads(json.dumps(cfg))
    if provider == "anthropic":
        old = float(new["anthropic"]["account_total_usd"])
        new["anthropic"]["account_total_usd"] = round(old + add, 2)
        line = f"anthropic account total ${old:.2f} -> ${old + add:.2f} (+${add:.2f})"
    else:
        old = float(new["account_total_inr"])
        new["account_total_inr"] = round(old + add, 2)
        line = f"gemini account total ₹{old:,.2f} -> ₹{old + add:,.2f} (+₹{add:,.2f})"
    new.setdefault("topups", []).append({"date": date, "provider": provider, "amount": add,
                                         "unit": "usd" if provider == "anthropic" else "inr"})
    return new, line


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=("anthropic", "gemini"), required=True)
    ap.add_argument("--add", type=float, required=True, help="USD for anthropic, INR for gemini")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD of the top-up")
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args(argv)
    new, line = apply(json.loads(CFG.read_text()), a.provider, a.add, a.date)
    print(line)
    if not a.commit:
        print("not written (add --commit)")
        return 0
    CFG.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n")
    subprocess.run(["git", "add", str(CFG)], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"Money rule: owner top-up {a.date}: {line}", "--", str(CFG)],
                   cwd=REPO, check=True)
    print("committed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
