"""The money rule (config/money.json) — the only spending limit.

  ceiling   = account_total_inr - safety_buffer_inr          (₹1450)
  remaining = ceiling - ledger cumulative                     (console unknown)
            = ceiling - console_spent_inr
                      - ledger spend recorded after console_spent_date
                        (or after console_spent_at, the reading's exact
                         time, when set)                      (console known)

The ledger may overstate the console (projections round up), so measuring
on the ledger is the conservative choice. `effective_cap_inr` turns the rule
into a ledger-terms ceiling (cumulative + remaining), which SpendLedger
enforces at call time in every path. How much ONE growth run may commit
is config/growth.json (backend/app/grow/plan.py):

  run_budget = min(per_run_cost_cap_inr, manual run_budget_inr, available)
  available  = remaining - batches submitted but not yet billed

Two spend categories, capped separately, both under the one ceiling:

  growth  the weekly run (the default). Its per-run cap is set by the run as
          RUN_CAP_LEDGER_INR (an absolute ledger total).
  brief   one brief run, entered only through `brief_budget(brief_id)`. Its
          cap is brief_cap_inr (config/money.json, default ₹250) per brief,
          set as BRIEF_CAP_LEDGER_INR; the growth cap does not apply to it.
          A paid call tagged brief outside brief_budget() is refused.

Whichever category, a call is also refused past the ceiling.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def config_path() -> Path:
    env = os.environ.get("MONEY_CONFIG_PATH")
    return Path(env) if env else _REPO_ROOT / "config" / "money.json"


def load() -> dict | None:
    p = config_path()
    return json.loads(p.read_text()) if p.exists() else None


def ceiling_inr(cfg: dict) -> float:
    return float(cfg["account_total_inr"]) - float(cfg["safety_buffer_inr"])


def _spend_after(entries: list[dict], date: str, at: str | None = None) -> float:
    """Ledger spend recorded after the console reading: after `at` (an ISO
    date-time; India time when it has no zone) when given, otherwise after
    the end of `date` (India time). A reading taken mid-day needs `at`, or
    spend later that same day would not be counted."""
    if at:
        t = dt.datetime.fromisoformat(at)
        end = (t if t.tzinfo else t.replace(tzinfo=IST)).timestamp()
    else:
        end = dt.datetime.combine(dt.date.fromisoformat(date) + dt.timedelta(days=1),
                                  dt.time(), tzinfo=IST).timestamp()
    return sum(float(e.get("cost_inr", 0.0)) for e in entries if float(e.get("ts", 0)) >= end)


def remaining_inr(cfg: dict, cumulative_inr: float, entries: list[dict]) -> float:
    if cfg.get("console_spent_inr") is None:
        rem = ceiling_inr(cfg) - cumulative_inr
    else:
        if not cfg.get("console_spent_date"):
            raise ValueError("config/money.json: console_spent_inr needs console_spent_date (YYYY-MM-DD)")
        rem = (ceiling_inr(cfg) - float(cfg["console_spent_inr"])
               - _spend_after(entries, cfg["console_spent_date"], cfg.get("console_spent_at")))
    return max(0.0, rem)


GROWTH, BRIEF = "growth", "brief"
DEFAULT_BRIEF_CAP_INR = 250.0


def category() -> str:
    """The spend category of the current process: brief only inside
    brief_budget() (SPEND_CATEGORY=brief), growth otherwise."""
    c = (os.environ.get("SPEND_CATEGORY") or GROWTH).strip().lower()
    if c not in (GROWTH, BRIEF):
        raise ValueError(f"SPEND_CATEGORY must be {GROWTH} or {BRIEF}, not {c!r}")
    return c


def brief_cap_inr(cfg: dict | None = None) -> float:
    cfg = load() if cfg is None else cfg
    return float((cfg or {}).get("brief_cap_inr", DEFAULT_BRIEF_CAP_INR))


def effective_cap_inr(cumulative_inr: float, entries: list[dict]) -> float | None:
    """Ledger-terms ceiling: the money rule, further lowered by the cap of the
    current spend category:
      growth: a per-run cap (RUN_CAP_LEDGER_INR, an absolute ledger total set
              by the weekly run) when one is in force;
      brief:  BRIEF_CAP_LEDGER_INR (set by brief_budget()); without it a brief
              may spend nothing (cap = what is already spent)."""
    cfg = load()
    cap = None if cfg is None else cumulative_inr + remaining_inr(cfg, cumulative_inr, entries)
    if category() == BRIEF:
        b = os.environ.get("BRIEF_CAP_LEDGER_INR")
        bcap = float(b) if b else cumulative_inr          # outside brief_budget(): refuse every call
        return bcap if cap is None else min(cap, bcap)
    run_cap = os.environ.get("RUN_CAP_LEDGER_INR")
    if run_cap:
        cap = float(run_cap) if cap is None else min(cap, float(run_cap))
    return cap


@contextlib.contextmanager
def brief_budget(brief_id: str, cap_inr: float | None = None):
    """Spend for ONE brief: every paid call inside is tagged brief (with its
    id) and refused once this brief's spend would pass brief_cap_inr (or the
    lower cap_inr given; never a higher one) or the ceiling. The growth
    per-run cap does not apply inside, and is restored on exit."""
    if not brief_id or not str(brief_id).strip():
        raise ValueError("a brief needs an id")
    from backend.app.extraction.spend_ledger import SpendLedger
    limit = brief_cap_inr()
    if cap_inr is not None:
        limit = min(limit, max(0.0, float(cap_inr)))
    keys = ("SPEND_CATEGORY", "BRIEF_ID", "BRIEF_CAP_LEDGER_INR", "RUN_CAP_LEDGER_INR")
    saved = {k: os.environ.get(k) for k in keys}
    os.environ.pop("RUN_CAP_LEDGER_INR", None)
    os.environ["SPEND_CATEGORY"] = GROWTH          # read the start total without a brief cap
    start = SpendLedger.load()._read().cumulative_inr
    os.environ.update(SPEND_CATEGORY=BRIEF, BRIEF_ID=str(brief_id),
                      BRIEF_CAP_LEDGER_INR=repr(start + limit))
    try:
        yield {"brief_id": str(brief_id), "cap_inr": limit, "ledger_at_start_inr": start}
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def entry_tags() -> dict:
    """Fields added to a ledger entry recorded now: brief spend is marked
    with its category and id; growth entries keep their historical shape."""
    if category() == BRIEF:
        return {"category": BRIEF, "brief_id": os.environ.get("BRIEF_ID") or ""}
    return {}


def spent_by_category(entries: list[dict]) -> dict:
    out = {GROWTH: 0.0, BRIEF: 0.0}
    for e in entries:
        out[BRIEF if e.get("category") == BRIEF else GROWTH] += float(e.get("cost_inr", 0.0))
    return {k: round(v, 2) for k, v in out.items()}


def pending_commitments() -> list[dict]:
    """Batches submitted but not yet collected (so not yet in the ledger):
    weekly-growth pending.json, queued-library extraction states, and
    follow-on scorer batch states. Their projections are money already
    committed; they are billed once, when collected."""
    out = []
    domains = _REPO_ROOT / "data" / "domains"
    for p in sorted(domains.glob("*/grow/pending.json")) + sorted(domains.glob("*/extractions/batch_state.json")) \
            + sorted(domains.glob("*/reasoning/*_batch_state.json")):
        try:
            st = json.loads(p.read_text())
        except Exception:  # noqa: BLE001
            continue
        if st.get("ledger_recorded") or st.get("provider") == "anthropic":     # Anthropic: its own account
            continue
        out.append({"file": str(p.relative_to(_REPO_ROOT)), "batch_id": st.get("batch_id"),
                    "projected_inr": round(float(st.get("projected_inr") or 0.0), 4),
                    "papers": st.get("n_submitted") or len(st.get("entries") or []) or st.get("n")})
    return out


def pending_inr() -> float:
    return round(sum(c["projected_inr"] for c in pending_commitments()), 4)


def status(today: dt.date | None = None, manual_cap_inr: float | None = None) -> dict:
    """Everything a run or a report needs, computed from the ledger + config.
    run_budget_inr: what one growth run may commit now (plan.run_budget_inr)."""
    from backend.app.extraction.spend_ledger import SpendLedger
    cfg = load() or {}
    snap = SpendLedger.load().snapshot()
    led = SpendLedger.load()._read()
    rem = remaining_inr(cfg, snap["cumulative_inr"], led.entries) if cfg else snap["remaining_inr"]
    pend = pending_inr()
    avail = max(0.0, rem - pend)
    out = {"ceiling_inr": ceiling_inr(cfg) if cfg else snap["cap_inr"],
           "ledger_inr": round(snap["cumulative_inr"], 2), "remaining_inr": round(rem, 2),
           # submitted, not yet billed: committed money that remaining_inr
           # does not yet show (counted once here, billed once when collected)
           "pending_inr": round(pend, 2), "available_inr": round(avail, 2),
           "console_spent_inr": cfg.get("console_spent_inr"),
           "console_spent_date": cfg.get("console_spent_date")}
    from backend.app.grow import plan
    st = plan.load()
    out["per_run_cost_cap_inr"] = st.per_run_cost_cap_inr
    out["target_papers_per_run"] = st.target_papers_per_run
    out["run_budget_inr"] = plan.run_budget_inr(st, avail, manual_cap_inr)
    out["brief_cap_inr"] = brief_cap_inr(cfg)
    out["spent_by_category_inr"] = spent_by_category(led.entries)
    return out


if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
