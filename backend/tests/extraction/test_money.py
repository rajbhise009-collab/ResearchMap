"""config/money.json is the only spending limit; enforced by SpendLedger."""
from __future__ import annotations

import datetime as dt
import json

import pytest

from backend.app.extraction import money
from backend.app.extraction.spend_ledger import SpendCapExceededError, SpendLedger


def _cfg(tmp_path, **kw):
    c = {"account_total_inr": 100, "safety_buffer_inr": 10, "console_spent_inr": None,
         "console_spent_date": None, **kw}
    p = tmp_path / "money.json"
    p.write_text(json.dumps(c))
    return p, c


def _ledger(tmp_path, entries):
    p = tmp_path / "ledger.json"
    usd = sum(e["cost_inr"] for e in entries) / 84.0
    p.write_text(json.dumps({"cap_inr": 5000, "cap_usd": 5000 / 84, "fx_usd_to_inr": 84.0,
                             "cumulative_usd": usd, "cumulative_inr": usd * 84, "entries": entries}))
    return p


def test_ceiling_is_account_minus_buffer_on_the_ledger(tmp_path):
    _p, c = _cfg(tmp_path)
    assert money.ceiling_inr(c) == 90
    assert money.remaining_inr(c, 30.0, []) == 60


def test_console_figure_replaces_ledger_up_to_its_date(tmp_path):
    _p, c = _cfg(tmp_path, console_spent_inr=20, console_spent_date="2026-10-01")
    before = dt.datetime(2026, 9, 30, tzinfo=money.IST).timestamp()
    after = dt.datetime(2026, 10, 3, tzinfo=money.IST).timestamp()
    entries = [{"ts": before, "cost_inr": 30.0}, {"ts": after, "cost_inr": 5.0}]
    assert money.remaining_inr(c, 35.0, entries) == pytest.approx(90 - 20 - 5)
    with pytest.raises(ValueError):
        money.remaining_inr({**c, "console_spent_date": None}, 35.0, entries)


def test_enforced_at_call_time(tmp_path, monkeypatch):
    mp, _c = _cfg(tmp_path)
    lp = _ledger(tmp_path, [{"ts": 1.0, "cost_inr": 89.0, "cost_usd": 89.0 / 84, "stage": "x"}])
    monkeypatch.setenv("SPEND_LEDGER_PATH", str(lp))
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(mp))
    SpendLedger.reset_for_tests()
    led = SpendLedger(lp)
    assert led.snapshot()["cap_inr"] == pytest.approx(90.0)
    with pytest.raises(SpendCapExceededError):
        led.check_headroom(prompt_tokens_est=2_000_000, output_tokens_est=2_000_000, batch=False, stage="t")


def test_run_budget_and_queued_affordability(tmp_path):
    """One run's budget: the per-run cap, lowered by a manual cap, never above
    the money available. A queued library needs its padded projection plus
    queued_reserve_runs runs of growth."""
    from backend.app.grow import plan
    gp = tmp_path / "growth.json"
    gp.write_text(json.dumps({"per_run_cost_cap_inr": 60, "queued_reserve_runs": 4}))
    st = plan.load(gp)
    assert plan.run_budget_inr(st, 120.0) == 60.0                 # the per-run cap
    assert plan.run_budget_inr(st, 10.0) == 10.0                  # never above the money available
    assert plan.run_budget_inr(st, 120.0, 25.0) == 25.0           # a manual cap can only lower it
    assert plan.run_budget_inr(st, 120.0, 90.0) == 60.0
    assert plan.run_budget_inr(st, -5.0) == 0.0
    assert plan.queued_affordable(20.0, 70.0, 10.0, st)           # 30 + 40 <= 70
    assert not plan.queued_affordable(21.0, 70.0, 10.0, st)


def test_status_reports_the_run_budget(tmp_path, monkeypatch):
    mp, _c = _cfg(tmp_path, account_total_inr=1000)
    lp = _ledger(tmp_path, [{"ts": 1.0, "cost_inr": 50.0, "cost_usd": 50.0 / 84, "stage": "x"}])
    gp = tmp_path / "growth.json"
    gp.write_text(json.dumps({"per_run_cost_cap_inr": 30}))
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(mp))
    monkeypatch.setenv("SPEND_LEDGER_PATH", str(lp))
    monkeypatch.setenv("GROWTH_CONFIG_PATH", str(gp))
    monkeypatch.setattr(money, "_REPO_ROOT", tmp_path)            # no pending batches
    SpendLedger.reset_for_tests()
    st = money.status()
    assert st["remaining_inr"] == pytest.approx(940.0) and st["run_budget_inr"] == 30.0
    assert money.status(manual_cap_inr=12.0)["run_budget_inr"] == 12.0
    assert "weekly_budget_inr" not in st and "weeks_left" not in st


def test_run_cap_is_enforced_at_call_time(tmp_path, monkeypatch):
    """A manual weekly run's run_budget_inr becomes an absolute ledger cap."""
    mp, _c = _cfg(tmp_path, account_total_inr=1000)          # money rule: plenty left
    lp = _ledger(tmp_path, [{"ts": 1.0, "cost_inr": 50.0, "cost_usd": 50.0 / 84, "stage": "x"}])
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(mp))
    monkeypatch.setenv("RUN_CAP_LEDGER_INR", "75")           # this run may add ₹25
    led = SpendLedger(lp)
    assert led.snapshot()["cap_inr"] == pytest.approx(75.0)
    with pytest.raises(SpendCapExceededError):
        led.check_headroom(prompt_tokens_est=10_000_000, output_tokens_est=1_000_000, batch=False, stage="t")
    monkeypatch.delenv("RUN_CAP_LEDGER_INR")
    assert SpendLedger(lp).snapshot()["cap_inr"] == pytest.approx(990.0)    # scheduled runs: money rule only


# ---- separate caps: brief runs vs weekly growth (config/money.json brief_cap_inr)

def _setup(tmp_path, monkeypatch, *, spent: float, account: float = 1000, buffer: float = 50, **kw):
    mp, _c = _cfg(tmp_path, account_total_inr=account, safety_buffer_inr=buffer, **kw)
    lp = _ledger(tmp_path, [{"ts": 1.0, "cost_inr": spent, "cost_usd": spent / 84, "stage": "x"}])
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(mp))
    monkeypatch.setenv("SPEND_LEDGER_PATH", str(lp))
    monkeypatch.setattr(SpendLedger, "_instance", SpendLedger(lp))
    return SpendLedger._instance


def _spend(led: SpendLedger, inr: float, stage: str = "t") -> None:
    """Check, then record a call costing about `inr` (input tokens only)."""
    from backend.app.extraction.spend_ledger import compute_cost
    per_m = compute_cost(in_tokens=1_000_000, out_tokens=0, batch=False) * 84
    toks = int(inr / per_m * 1_000_000)
    led.check_headroom(prompt_tokens_est=toks, output_tokens_est=0, batch=False, stage=stage)
    led.record(stage=stage, model="m", batch=False, prompt_tokens=toks, candidates_tokens=0, thoughts_tokens=0)


def _cum(led) -> float:
    return led._read().cumulative_inr


def test_brief_cap_defaults_to_250_and_is_read_from_money_json(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, spent=0)
    assert money.brief_cap_inr() == 250.0
    _setup(tmp_path, monkeypatch, spent=0, brief_cap_inr=120)
    assert money.brief_cap_inr() == 120.0
    import pathlib
    real = json.loads((pathlib.Path(money._REPO_ROOT) / "config" / "money.json").read_text())
    assert real["brief_cap_inr"] == 250


def test_a_brief_cannot_exceed_its_cap(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=100, brief_cap_inr=250)
    with money.brief_budget("b1") as b:
        assert b["cap_inr"] == 250.0
        for _ in range(4):
            _spend(led, 60)                                      # 240 of 250
        with pytest.raises(SpendCapExceededError):
            _spend(led, 20)                                      # would be 260
        _spend(led, 9)                                           # 249: still inside
    assert _cum(led) - 100 == pytest.approx(249, abs=0.5)
    assert _cum(led) - 100 <= 250


def test_a_brief_cannot_exceed_the_ceiling(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=900, account=1000, buffer=50)    # 50 left, cap 250
    with money.brief_budget("b2"):
        _spend(led, 45)
        with pytest.raises(SpendCapExceededError):
            _spend(led, 10)
    assert _cum(led) <= 950 + 1e-6


def test_a_manual_brief_cap_can_only_lower_it(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=0)
    with money.brief_budget("b3", cap_inr=40) as b:
        assert b["cap_inr"] == 40.0
        with pytest.raises(SpendCapExceededError):
            _spend(led, 41)
    with money.brief_budget("b4", cap_inr=10_000) as b:
        assert b["cap_inr"] == 250.0


def test_brief_spend_outside_brief_budget_is_refused(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=0)
    monkeypatch.setenv("SPEND_CATEGORY", "brief")                # no brief_budget(): no cap set
    with pytest.raises(SpendCapExceededError):
        _spend(led, 1)
    monkeypatch.setenv("SPEND_CATEGORY", "nonsense")
    with pytest.raises(ValueError):
        money.category()


def test_growth_keeps_its_own_cap_and_the_brief_cap_does_not_apply(tmp_path, monkeypatch):
    """A weekly run's per-run cap (RUN_CAP_LEDGER_INR) caps growth; a brief
    inside it is capped by its own cap instead, and growth's cap is back
    afterwards. Neither can pass the ceiling."""
    led = _setup(tmp_path, monkeypatch, spent=100)
    monkeypatch.setenv("RUN_CAP_LEDGER_INR", str(100 + 25))       # growth: ₹25 this run
    _spend(led, 20)
    with pytest.raises(SpendCapExceededError):
        _spend(led, 10)                                          # growth past its ₹25
    with money.brief_budget("b5"):
        _spend(led, 200)                                         # a brief: not limited to growth's ₹25
        with pytest.raises(SpendCapExceededError):
            _spend(led, 60)                                      # but limited to its own ₹250
    import os
    assert os.environ["RUN_CAP_LEDGER_INR"] == "125" and "SPEND_CATEGORY" not in os.environ
    with pytest.raises(SpendCapExceededError):
        _spend(led, 1)                                           # growth cap restored


def test_growth_cannot_exceed_the_ceiling_without_a_run_cap(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=940, account=1000, buffer=50)
    _spend(led, 9)
    with pytest.raises(SpendCapExceededError):
        _spend(led, 2)
    assert _cum(led) <= 950 + 1e-6


def test_brief_entries_are_tagged_and_totalled_separately(tmp_path, monkeypatch):
    led = _setup(tmp_path, monkeypatch, spent=10)
    with money.brief_budget("brief-2027-01"):
        _spend(led, 5)
    _spend(led, 3)
    ents = led._read().entries
    assert ents[1]["category"] == "brief" and ents[1]["brief_id"] == "brief-2027-01"
    assert "category" not in ents[2]                             # growth entries keep their shape
    by = money.spent_by_category(ents)
    assert by["brief"] == pytest.approx(5, abs=0.1) and by["growth"] == pytest.approx(13, abs=0.1)
    with pytest.raises(ValueError):
        with money.brief_budget(" "):
            pass


def test_console_reading_time_counts_spend_later_that_day(tmp_path, monkeypatch):
    """A reading taken mid-day (console_spent_at) counts the ledger spend
    recorded after that moment, the same day included; without it only
    spend after the end of console_spent_date counts."""
    import datetime as dt
    ist = money.IST
    before = dt.datetime(2026, 12, 9, 10, 0, tzinfo=ist).timestamp()
    after = dt.datetime(2026, 12, 9, 15, 0, tzinfo=ist).timestamp()
    entries = [{"ts": before, "cost_inr": 5.0}, {"ts": after, "cost_inr": 7.0}]
    _p, c = _cfg(tmp_path, console_spent_inr=20, console_spent_date="2026-12-09")
    assert money.remaining_inr(c, 12.0, entries) == 70.0                      # 90 - 20, today ignored
    c2 = {**c, "console_spent_at": "2026-12-09T14:30:00+05:30"}
    assert money.remaining_inr(c2, 12.0, entries) == 63.0                     # the 15:00 spend counts
    c3 = {**c, "console_spent_at": "2026-12-09T14:30:00"}                     # no zone = India time
    assert money.remaining_inr(c3, 12.0, entries) == 63.0
