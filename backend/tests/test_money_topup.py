import importlib.util
from pathlib import Path

import pytest

_s = importlib.util.spec_from_file_location("topup", Path(__file__).resolve().parents[2] / "tools" / "money" / "topup.py")
T = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T)
CFG = {"account_total_inr": 2000, "safety_buffer_inr": 50, "anthropic": {"account_total_usd": 5.0, "safety_buffer_usd": 0.5}}


def test_anthropic_topup_adds_usd_and_logs():
    new, line = T.apply(CFG, "anthropic", 25, "2026-12-21")
    assert new["anthropic"]["account_total_usd"] == 30.0 and new["account_total_inr"] == 2000
    assert new["topups"] == [{"date": "2026-12-21", "provider": "anthropic", "amount": 25, "unit": "usd"}]
    assert CFG["anthropic"]["account_total_usd"] == 5.0 and "$30.00" in line


def test_gemini_topup_adds_inr():
    new, _ = T.apply(CFG, "gemini", 12000, "2026-12-21")
    assert new["account_total_inr"] == 14000 and new["anthropic"]["account_total_usd"] == 5.0


def test_rejects_non_positive():
    with pytest.raises(ValueError):
        T.apply(CFG, "gemini", 0, "2026-12-21")
