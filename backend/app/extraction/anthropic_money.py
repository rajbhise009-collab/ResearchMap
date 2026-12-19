"""Money rule for the Anthropic account (config/money.json "anthropic").

Separate from the Gemini rule on purpose: a different account with its own
credit balance. Gemini spend never counts here; Anthropic spend never counts
against the Gemini ceiling.

  ceiling   = account_total_usd - safety_buffer_usd           ($4.50)
  remaining = ceiling - spend recorded in the Anthropic ledger
  a call is refused unless --pay was given AND
      projected <= remaining  AND  projected <= the step's cap (e.g. the
      quality test's quality_test_cap_inr, ₹150)

The ledger (data/spend_ledger_anthropic.json) is append-only and written only
by `record_batch`; never by hand. Prices are batch prices, by prompt-length
tier (Haiku 5.5 bills a request whose prompt is over 100K tokens at 5x).
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from backend.app.extraction import money
from backend.app.extraction.spend_ledger import FX_USD_TO_INR

_REPO_ROOT = Path(__file__).resolve().parents[3]
TIER_BOUNDARY = 100_000


class AnthropicSpendRefused(RuntimeError):
    pass


def ledger_path() -> Path:
    # The override exists for tests only: outside pytest it is ignored, so
    # the real ledger cannot be pointed elsewhere to dodge the money rule.
    env = os.environ.get("RM_ANTHROPIC_LEDGER_PATH") if os.environ.get("PYTEST_CURRENT_TEST") else None
    return Path(env) if env else _REPO_ROOT / "data" / "spend_ledger_anthropic.json"


def config() -> dict:
    cfg = (money.load() or {}).get("anthropic")
    if not cfg:
        raise AnthropicSpendRefused('config/money.json has no "anthropic" entry; no Anthropic call is allowed.')
    return cfg


def request_cost_usd(prompt_tokens: int, output_tokens: int, cfg: dict | None = None) -> float:
    """Batch cost of ONE request, priced by its own prompt length."""
    p = (cfg or config())["batch_prices_usd_per_mtok"]
    if prompt_tokens > TIER_BOUNDARY:
        return (prompt_tokens * p["input_over_100k_prompt"] + output_tokens * p["output_over_100k_prompt"]) / 1e6
    return (prompt_tokens * p["input"] + output_tokens * p["output"]) / 1e6


def _entries() -> list[dict]:
    p = ledger_path()
    return json.loads(p.read_text()).get("entries", []) if p.exists() else []


def spent_usd() -> float:
    return sum(float(e["cost_usd"]) for e in _entries())


def remaining_usd(cfg: dict | None = None) -> float:
    cfg = cfg or config()
    return float(cfg["account_total_usd"]) - float(cfg["safety_buffer_usd"]) - spent_usd()


def guard(projected_usd: float, *, pay: bool, cap_inr: float | None) -> dict:
    """Refuse unless pay is set and the projection fits both the account's
    remaining money and the step cap. Returns the figures it checked."""
    cfg = config()
    rem = remaining_usd(cfg)
    facts = {"projected_usd": round(projected_usd, 4), "projected_inr": round(projected_usd * FX_USD_TO_INR, 2),
             "remaining_usd": round(rem, 4), "cap_inr": cap_inr}
    if not pay:
        raise AnthropicSpendRefused(f"dry run only: pass --pay to spend ({facts})")
    if projected_usd > rem:
        raise AnthropicSpendRefused(f"projection exceeds the Anthropic account's remaining money ({facts})")
    if cap_inr is not None and projected_usd * FX_USD_TO_INR > cap_inr:
        raise AnthropicSpendRefused(f"projection exceeds the step cap ({facts})")
    return facts


def record_batch(results: dict[str, tuple[str, dict]], *, stage: str, model: str,
                 provider: str = "anthropic", price_mult: float = 1.0) -> float:
    """Append one ledger entry per returned result, at batch prices by
    prompt tier. Returns USD recorded. Call once per collected batch."""
    from backend.app.extraction.anthropic_client import usage_to_ledger
    cfg = config()
    p = ledger_path()
    state = json.loads(p.read_text()) if p.exists() else {"provider": provider, "fx_usd_to_inr": FX_USD_TO_INR,
                                                         "entries": []}
    total = 0.0
    for key, (_text, usage) in sorted(results.items()):
        u = usage_to_ledger(usage)
        c = request_cost_usd(u["prompt_tokens"], u["candidates_tokens"], cfg) * price_mult   # 2.0 = standard (non-batch)
        state["entries"].append({"ts": time.time(), "stage": stage, "provider": provider, "model": model,
                                 "batch": True, "key": key, "prompt_tokens": u["prompt_tokens"],
                                 "output_tokens": u["candidates_tokens"], "cost_usd": c,
                                 "cost_inr": c * FX_USD_TO_INR})
        total += c
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1) + "\n")
    tmp.replace(p)
    return total


__all__ = ["AnthropicSpendRefused", "ledger_path", "config", "request_cost_usd", "spent_usd",
           "remaining_usd", "guard", "record_batch", "TIER_BOUNDARY"]
