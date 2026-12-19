"""Anthropic (Haiku) provider: fully mocked, key unset, no network."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

import pytest

from backend.app.extraction import anthropic_client as A
from backend.app.extraction import anthropic_money as M
from backend.app.extraction import providers


@pytest.fixture
def money_cfg(tmp_path, monkeypatch):
    cfg = {"account_total_inr": 2000, "safety_buffer_inr": 50,
           "anthropic": {"account_total_usd": 5.0, "safety_buffer_usd": 0.5, "quality_test_cap_inr": 150,
                         "batch_prices_usd_per_mtok": {"input": 0.05, "output": 0.25,
                                                        "input_over_100k_prompt": 0.25,
                                                        "output_over_100k_prompt": 1.25}}}
    p = tmp_path / "money.json"
    p.write_text(json.dumps(cfg))
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(p))
    monkeypatch.setenv("RM_ANTHROPIC_LEDGER_PATH", str(tmp_path / "ledger_anthropic.json"))
    return cfg


def test_key_is_unset_in_tests_and_client_refuses():
    assert not os.environ.get(A.KEY_ENV)
    with pytest.raises(A.AnthropicKeyMissing):
        A.make_sdk_client()
    assert A.key_fingerprint() == "(unset)"


def test_fingerprint_never_shows_more_than_seven_chars(monkeypatch):
    monkeypatch.setenv(A.KEY_ENV, "sk-ant-secretsecretsecret")
    assert A.key_fingerprint() == "sk-ant-…"


def test_request_shape_is_haiku_low_effort_structured():
    from backend.app.models import PaperExtraction
    s = A.strict_schema(PaperExtraction)
    p = A.request_params("PROMPT", s)
    assert p["model"] == "claude-haiku-5-5" and p["output_config"]["effort"] == "low"
    assert p["output_config"]["format"]["type"] == "json_schema"
    assert "max_tokens" not in A.count_params("PROMPT", s)
    blob = json.dumps(s)
    assert "$ref" not in blob and '"minimum"' not in blob

    def closed(n):
        if isinstance(n, dict):
            if n.get("type") == "object" and "properties" in n:
                assert n["additionalProperties"] is False
                assert n["required"] == sorted(n["properties"])
            for v in n.values():
                closed(v)
        elif isinstance(n, list):
            for v in n:
                closed(v)
    closed(s)


def test_provider_recorded_in_model_identity():
    assert A.cache_model_id() == "anthropic:claude-haiku-5-5"
    assert A.AnthropicBatchClient.name == "anthropic:claude-haiku-5-5"


def test_chunking_is_deterministic_and_lossless():
    text = "\n\n".join(f"Paragraph {i} " + "word " * (50 + i % 7) for i in range(200))
    a, b = A.chunk_text(text, 4), A.chunk_text(text, 4)
    assert a == b and len(a) == 4
    assert "".join(a).replace("\n", "") == text.replace("\n", "")


def test_chunks_needed_keeps_every_request_under_the_limit():
    assert A.chunks_needed(50_000, 45_000) == 1
    n = A.chunks_needed(160_000, 155_000)
    assert (160_000 - 155_000) + 155_000 * 1.05 / n <= A.CHUNK_LIMIT_TOKENS
    with pytest.raises(ValueError):
        A.chunks_needed(200_000, 10_000)


def test_merge_is_mechanical_and_order_stable():
    p1 = {"paper_id": "x", "claims": [{"text": "A works."}, {"text": "B fails."}], "limitations": []}
    p2 = {"paper_id": "x", "claims": [{"text": "a  WORKS."}, {"text": "C holds."}], "limitations": [{"text": "small n"}]}
    m = A.merge_extractions([p1, p2])
    assert [c["text"] for c in m["claims"]] == ["A works.", "B fails.", "C holds."]
    assert m["limitations"] == [{"text": "small n"}]
    assert A.merge_extractions([p1, p2]) == m


def test_custom_ids_are_valid_and_unique():
    ids = {A._custom_id(f"A|openalex:W{i}#{i % 3}") for i in range(500)}
    assert len(ids) == 500
    assert all(len(i) <= 64 and all(c.isalnum() or c in "_-" for c in i) for i in ids)


def test_provider_switch_defaults_to_gemini_and_refuses_unknown(monkeypatch):
    monkeypatch.delenv("EXTRACTION_PROVIDER", raising=False)
    assert providers.provider_from_env() == "gemini"
    monkeypatch.setenv("EXTRACTION_PROVIDER", "openai")
    with pytest.raises(ValueError):
        providers.provider_from_env()
    fake = object()
    c = providers.batch_client_for("anthropic", sdk=fake)
    assert isinstance(c, A.AnthropicBatchClient)


def test_weekly_grow_stops_cleanly_for_anthropic(monkeypatch):
    from backend.app.grow.clients import real_clients
    from backend.app.grow.core import GrowStop
    monkeypatch.setenv("EXTRACTION_PROVIDER", "anthropic")
    with pytest.raises(GrowStop):
        real_clients()


def test_money_guard_refuses_without_pay_over_cap_and_over_account(money_cfg):
    with pytest.raises(M.AnthropicSpendRefused, match="--pay"):
        M.guard(0.01, pay=False, cap_inr=150)
    with pytest.raises(M.AnthropicSpendRefused, match="step cap"):
        M.guard(1.9, pay=True, cap_inr=150)            # 1.9 * 84 = ₹159.6
    with pytest.raises(M.AnthropicSpendRefused, match="remaining"):
        M.guard(4.6, pay=True, cap_inr=None)            # ceiling is $4.50
    assert M.guard(1.0, pay=True, cap_inr=150)["projected_inr"] == 84.0


def test_money_refuses_without_anthropic_entry(tmp_path, monkeypatch):
    p = tmp_path / "money.json"
    p.write_text(json.dumps({"account_total_inr": 2000, "safety_buffer_inr": 50}))
    monkeypatch.setenv("MONEY_CONFIG_PATH", str(p))
    with pytest.raises(M.AnthropicSpendRefused):
        M.guard(0.0, pay=True, cap_inr=150)


def test_prices_by_prompt_tier(money_cfg):
    assert M.request_cost_usd(100_000, 1_000) == pytest.approx((100_000 * 0.05 + 1_000 * 0.25) / 1e6)
    assert M.request_cost_usd(100_001, 1_000) == pytest.approx((100_001 * 0.25 + 1_000 * 1.25) / 1e6)


def test_record_batch_appends_provider_and_model_and_reduces_remaining(money_cfg, tmp_path):
    from backend.app.extraction import spend_ledger
    before_gemini = spend_ledger.default_ledger_path()
    res = {"k1": ("{}", {"input_tokens": 10_000, "output_tokens": 2_000}),
           "k2": ("{}", {"input_tokens": 120_000, "output_tokens": 1_000})}
    usd = M.record_batch(res, stage="haiku_ab", model=A.cache_model_id())
    led = json.loads(M.ledger_path().read_text())
    assert [e["key"] for e in led["entries"]] == ["k1", "k2"]
    assert all(e["provider"] == "anthropic" and e["model"] == "anthropic:claude-haiku-5-5" for e in led["entries"])
    assert usd == pytest.approx(M.request_cost_usd(10_000, 2_000) + M.request_cost_usd(120_000, 1_000))
    assert M.remaining_usd() == pytest.approx(4.5 - usd)
    M.record_batch({"k3": ("{}", {"input_tokens": 1, "output_tokens": 1})}, stage="haiku_ab", model="m")
    assert len(json.loads(M.ledger_path().read_text())["entries"]) == 3     # append-only
    assert M.ledger_path() != before_gemini


def test_batch_client_round_trip_with_fake_sdk():
    calls = {}

    class Batches:
        def create(self, requests):
            calls["requests"] = requests
            return SimpleNamespace(id="msgbatch_1")

        def retrieve(self, bid):
            return SimpleNamespace(processing_status="ended", request_counts=None)

        def results(self, bid):
            ok = SimpleNamespace(custom_id=A._custom_id("openalex:W1"),
                                 result=SimpleNamespace(type="succeeded", message=SimpleNamespace(
                                     content=[SimpleNamespace(type="text", text='{"a": 1}')],
                                     usage=SimpleNamespace(model_dump=lambda: {"input_tokens": 5, "output_tokens": 7}))))
            bad = SimpleNamespace(custom_id=A._custom_id("openalex:W2"), result=SimpleNamespace(type="errored"))
            return [ok, bad]

    sdk = SimpleNamespace(messages=SimpleNamespace(batches=Batches()))
    c = A.AnthropicBatchClient(schema={"type": "object"}, sdk=sdk)
    bid = c.submit({"openalex:W1": "P1", "openalex:W2": "P2"})
    assert bid == "msgbatch_1"
    assert calls["requests"][0]["params"]["model"] == "claude-haiku-5-5"
    job = c.wait(bid, poll_interval_s=0)
    out = c.results_with_usage(job)
    assert out == {"openalex:W1": ('{"a": 1}', {"input_tokens": 5, "output_tokens": 7})}   # errored omitted


def test_usage_to_ledger_bills_all_input_and_output():
    u = A.usage_to_ledger({"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 9})
    assert u == {"prompt_tokens": 15, "candidates_tokens": 9, "thoughts_tokens": 0}


def test_strict_schema_keeps_every_model_field_including_description():
    """Regression (2026-12-20): stripping the 'description' annotation also
    dropped data fields named 'description' (Evidence, Methodology)."""
    from backend.app.extraction.anthropic_client import strict_schema
    from backend.app.models import PaperExtraction
    sch = strict_schema(PaperExtraction)
    defs = PaperExtraction.model_json_schema()["$defs"]
    for top, model in (("evidence", "Evidence"), ("methodologies", "Methodology"), ("claims", "Claim"),
                       ("limitations", "Limitation"), ("future_work", "FutureWork")):
        got = set(sch["properties"][top]["items"]["properties"])
        assert got == set(defs[model]["properties"]), (top, set(defs[model]["properties"]) - got)
