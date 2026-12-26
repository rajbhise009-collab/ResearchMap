"""The token-pass provider (backend/app/extraction/tokenpass_client.py): mocks only. A real connection fails the test."""
from __future__ import annotations

import json
import socket
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from backend.app.extraction import providers
from backend.app.extraction import tokenpass_client as TP

REPO = Path(__file__).resolve().parents[3]
DS = "deepseek/deepseek-v4.1-flash"
GO = {"date": "2026-01-01", "owner_words": "x"}


COMMITTED = TP.config


@pytest.fixture(autouse=True)
def fixed_config(monkeypatch):
    """No go and the $5 plan, whatever the committed file says by then: the owner's go must not break a test."""
    cfg = {**COMMITTED(), "plan": "token-pass", "go": {"test4": None, "fulltext_reread": None, "second_read": None}}
    monkeypatch.setattr(TP, "config", lambda: json.loads(json.dumps(cfg)))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a test tried to open a real connection")
    for f in ("connect", "connect_ex"):
        monkeypatch.setattr(socket.socket, f, refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def answer(provider="token-pass", text='{"a": 1}', usage=(100, 50), model=DS, where="message", **meta):
    gw = {"gateway": {"routing": {"resolvedProvider": "token-pass", "finalProvider": provider, **meta}}}
    b = {"model": model, "choices": [{"message": {"content": text}, "finish_reason": "stop"}]}
    if usage:
        b["usage"] = {"prompt_tokens": usage[0], "completion_tokens": usage[1]}
    if where == "message":
        b["choices"][0]["message"]["provider_metadata"] = gw
    elif where == "top":
        b["providerMetadata"] = gw
    return httpx.Response(200, json=b)


def client(*replies, model=DS, **kw):
    seen, q = [], list(replies)

    def handle(req):
        seen.append(req)
        r = q.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    c = TP.TokenPassClient(model, purpose="test4", stage="t", transport=httpx.MockTransport(handle), sleep=lambda s: None, **kw)
    return c, seen


def entries():
    return TP.Allowance.entries()


# ---------------------------------------------------------------- what is sent, and where

def test_request_goes_to_the_fixed_address_and_only_to_the_token_pass():
    c, seen = client(answer())
    a = c.ask("hello", key="k")
    assert a.text == '{"a": 1}' and c.name == f"tokenpass:{DS}"
    r, body = seen[0], json.loads(seen[0].content)
    assert str(r.url) == TP.URL == "https://ai-gateway.vercel.sh/v1/chat/completions"
    assert body["providerOptions"] == {"gateway": {"only": ["token-pass"]}}
    assert not {"models", "order", "fallbacks"} & set(body) and body["stream"] is False
    assert entries()[0]["cost_inr"] == 0.0 and entries()[0]["prompt_tokens"] == 100


def test_no_setting_changes_the_address(monkeypatch):
    for k in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "AI_GATEWAY_BASE_URL", "OPENAI_BASE_URL"):
        monkeypatch.setenv(k, "http://127.0.0.1:9")
    c, seen = client(answer())
    c.ask("x")
    assert str(seen[0].url) == TP.URL and c._http.trust_env is False and c._http.follow_redirects is False
    src = (REPO / "backend/app/extraction/tokenpass_client.py").read_text()
    assert src.count("https://") == 1


def test_only_the_three_models():
    assert set(TP.MODELS) == {"zai/glm-5.4", "zai/glm-5.3", DS} == set(TP.config()["models"])
    for m in ("zai/glm-5.3-flash", "openai/gpt-6-astra", "deepseek/deepseek-v4.1-flash-1017"):
        with pytest.raises(TP.TokenPassRefused):
            TP.request_body(m, "x")
        with pytest.raises(TP.TokenPassRefused):
            TP.TokenPassClient(m, purpose="test4", stage="t", transport=httpx.MockTransport(lambda r: answer()))


# ---------------------------------------------------------------- default is refuse

def test_committed_config_is_well_formed_and_every_go_carries_the_owners_words():
    cfg = COMMITTED()
    assert set(cfg["go"]) == {"test4", "fulltext_reread", "second_read"} and cfg["plan"] in ("token-pass", "token-pass-plus")
    for go in cfg["go"].values():
        assert go is None or (go["date"] and go["owner_words"])
    assert cfg["stop_at_window_share"] < 0.20 and cfg["stop_at_month_share"] < 1


def test_without_a_go_nothing_real_can_be_built(monkeypatch):
    for purpose in ("test4", "fulltext_reread", "second_read", "anything"):
        with pytest.raises(TP.TokenPassRefused):
            TP.check_go(purpose, DS)
    with pytest.raises(TP.TokenPassRefused, match="never in CI or a test"):
        TP.TokenPassClient(DS, purpose="test4", stage="t")
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with monkeypatch.context() as m:
        m.setattr(TP, "_key", lambda: pytest.fail("read the key before the go"))
        with pytest.raises(TP.TokenPassRefused, match="no owner go"):
            TP.TokenPassClient(DS, purpose="test4", stage="t")
    monkeypatch.setattr(TP, "config", lambda: {"go": {"test4": GO}})
    with pytest.raises(TP.TokenPassRefused, match="is not set"):          # the go is there, the key is not
        TP.TokenPassClient(DS, purpose="test4", stage="t")
    monkeypatch.setenv("CI", "true")
    with pytest.raises(TP.TokenPassRefused, match="never in CI"):
        TP.TokenPassClient(DS, purpose="test4", stage="t")


def test_other_jobs_need_a_passed_test_4_as_well_as_the_go(monkeypatch, tmp_path):
    cfg = {"go": {"fulltext_reread": GO, "second_read": {"date": "", "owner_words": "x"}}}
    monkeypatch.setattr(TP, "SCORES", tmp_path / "s.json")
    with pytest.raises(TP.TokenPassRefused, match="has not passed"):
        TP.check_go("fulltext_reread", DS, cfg)
    (tmp_path / "s.json").write_text(json.dumps({"results": {DS: {"allowed": {"fulltext_reread": True, "second_read": True}}}}))
    TP.check_go("fulltext_reread", DS, cfg)
    with pytest.raises(TP.TokenPassRefused, match="has not passed"):
        TP.check_go("fulltext_reread", "zai/glm-5.4", cfg)
    with pytest.raises(TP.TokenPassRefused, match="no owner go"):         # a go without a date is not a go
        TP.check_go("second_read", DS, cfg)


def test_a_production_run_cannot_choose_it(monkeypatch):
    monkeypatch.setenv("EXTRACTION_PROVIDER", "tokenpass")
    with pytest.raises(ValueError, match="has not passed Test 4"):
        providers.provider_from_env()
    with pytest.raises(ValueError):
        providers.batch_client_for("tokenpass")


def test_the_key_comes_from_one_place_and_never_shows(monkeypatch):
    from backend.app import config as cfg
    monkeypatch.setenv(TP.KEY_ENV, "sk-secret-123")
    cfg.get_settings.cache_clear()
    assert TP._key() == "sk-secret-123" and "secret" not in repr(cfg.get_settings())
    monkeypatch.setenv(TP.KEY_ENV, "")
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "sk-elsewhere-456")
    cfg.get_settings.cache_clear()
    with pytest.raises(TP.TokenPassRefused) as e:
        TP._key()
    assert "elsewhere" not in str(e.value)
    from tools.grow import run_weekly as W
    assert TP.KEY_ENV in W.SECRET_ENV


# ---------------------------------------------------------------- stops

@pytest.mark.parametrize("status,kind", [(402, "insufficient_funds"), (403, "no_providers_available"), (429, "rate_limit_exceeded")])
def test_402_403_429_stop_at_once(status, kind):
    c, seen = client(httpx.Response(status, json={"error": {"type": kind, "message": "why"}}, headers={"Retry-After": "60"}))
    with pytest.raises(TP.TokenPassStop, match=rf"{status}: {kind}.*60 s"):
        c.ask("x")
    assert len(seen) == 1 and entries() == []


@pytest.mark.parametrize("reply", [answer("zai"), answer(None), answer(where="nowhere"),
                                   httpx.Response(200, text="not json"), httpx.Response(200, json=[1])])
def test_another_or_unnamed_provider_stops_and_is_recorded(reply):
    c, seen = client(reply)
    with pytest.raises(TP.TokenPassStop, match="not saved"):
        c.ask("x", key="k")
    assert len(seen) == 1 and "thrown away" in entries()[0]["note"]


def test_provider_is_read_from_final_provider_only():
    assert TP.answering_provider(answer("bedrock").json()) == "bedrock"      # resolvedProvider still says token-pass
    assert TP.answering_provider(answer(where="top").json()) == "token-pass"
    both = answer().json()
    both["providerMetadata"] = {"gateway": {"routing": {"finalProvider": "zai"}}}
    assert TP.answering_provider(both) is None                               # the two places disagree


def test_another_model_stops_but_a_dated_snapshot_of_the_same_one_does_not():
    for m in ("zai/glm-5.3-flash", "deepseek/deepseek-v4.1", "deepseek/deepseek-v4.1-flash-pro", "deepseek-v4.1-flash-1"):
        c, _ = client(answer(model=m))
        with pytest.raises(TP.TokenPassStop, match="answered by"):
            c.ask("x")
    assert not TP.same_model("zai/glm-5.3", "zai/glm-5.3-flash")
    for m in (DS, "deepseek-v4.1-flash", DS + "-1214", "deepseek-v4.1-flash-20261214"):
        c, _ = client(answer(model=m, canonicalSlug=DS + "-1214"))
        a = c.ask("x")
        assert a.served["model"] == m and a.served["snapshot"] == DS + "-1214" and a.served["provider"] == "token-pass"
    assert entries()[-1]["answered_by"] == "token-pass"


def test_server_errors_are_retried_then_given_up_and_a_lost_answer_counts_at_its_worst():
    c, seen = client(httpx.Response(503), httpx.ReadTimeout("t"), answer())
    assert c.ask("x").text == '{"a": 1}' and len(seen) == 3
    assert [e["output_tokens"] for e in entries()] == [TP.MAX_TOKENS, 50] and "worst case" in entries()[0]["note"]
    c, seen = client(*[httpx.Response(500)] * 3)
    with pytest.raises(TP.TokenPassNoAnswer, match="after 3 tries"):
        c.ask("x")


def test_unusable_request_is_not_a_stop_but_other_errors_are():
    c, _ = client(httpx.Response(400, json={"error": {"type": "invalid_request_error", "message": "too long"}}))
    with pytest.raises(TP.TokenPassRejected):
        c.ask("x")
    for s in (302, 401, 404):
        c, seen = client(httpx.Response(s, headers={"location": "https://example.invalid/"}))
        with pytest.raises(TP.TokenPassStop):
            c.ask("x")
        assert len(seen) == 1


# ---------------------------------------------------------------- allowance and ledger

def test_share_uses_each_models_own_month():
    cfg = TP.config()
    assert TP.share("zai/glm-5.4", 1_000_000, 0, cfg) == pytest.approx(1.20 / 75)
    assert TP.share(DS, 0, 1_000_000, {**cfg, "plan": "token-pass-plus"}) == pytest.approx(0.60 / 100)


def test_stops_before_20_percent_in_any_5_hours_and_opens_again():
    t = [1_000_000.0]
    al = TP.Allowance(now=lambda: t[0])
    big = int(0.185 * 50 / 0.60 * 1e6)                                       # 18.5% of a month on DeepSeek
    al.record(stage="s", key="a", model=DS, prompt_tokens=0, output_tokens=big)
    c, seen = client(answer(), answer(), allowance=al)
    c.ask("x")
    al.record(stage="s", key="b", model=DS, prompt_tokens=0, output_tokens=int(0.0049 * 50 / 0.60 * 1e6))
    with pytest.raises(TP.TokenPassStop, match="5-hour window"):
        c.ask("x")
    assert len(seen) == 1                                                    # nothing was sent
    t[0] += TP.WINDOW_S - 1
    with pytest.raises(TP.TokenPassStop):
        c.ask("x")
    t[0] += 2
    c.ask("x")
    for _ in range(4):                                                       # 4 more windows: the month closes it
        t[0] += TP.WINDOW_S + 1
        al.record(stage="s", key="c", model=DS, prompt_tokens=0, output_tokens=big)
    t[0] += TP.WINDOW_S + 1
    with pytest.raises(TP.TokenPassStop, match="month"):
        c.ask("x")


def test_calls_in_flight_count():
    al = TP.Allowance()
    big = int(0.1 * 50 / 0.60 * 1e6)
    held = al.hold(DS, "x", big)
    with pytest.raises(TP.TokenPassStop):
        al.hold(DS, "x", big)
    al.release(held)
    al.hold(DS, "x", big)


def test_ledger_is_its_own_file_and_append_only():
    from backend.app.extraction import anthropic_money, spend_ledger
    from backend.app.extraction.ledger_rules import append_only_violation
    c, _ = client(answer(), answer())
    c.ask("x")
    old = json.loads(TP.ledger_path().read_text())
    c.ask("y")
    new = json.loads(TP.ledger_path().read_text())
    assert append_only_violation(old, new) is None and len(new["entries"]) == 2
    assert len({TP.ledger_path(), spend_ledger.default_ledger_path(), anthropic_money.ledger_path()}) == 3
    assert not spend_ledger.default_ledger_path().exists() and not anthropic_money.ledger_path().exists()


def test_ledger_path_cannot_be_moved_outside_tests(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    assert TP.ledger_path() == REPO / "data" / "spend_ledger_tokenpass.json"


def test_ci_check_covers_the_tokenpass_ledger(tmp_path):
    w = tmp_path / "w"
    (w / "data").mkdir(parents=True)
    run = lambda *a: subprocess.run(["git", *a], cwd=w, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    run("init", "-q", "-b", "main")
    run("config", "user.name", "t")
    run("config", "user.email", "t@example.invalid")
    e = {"ts": 1, "cost_inr": 0.0, "allowance_share": 0.1}
    led = w / TP._REPO_ROOT.joinpath("data/spend_ledger_tokenpass.json").relative_to(TP._REPO_ROOT)
    (w / "data" / "spend_ledger.json").write_text(json.dumps({"cumulative_inr": 0, "entries": []}))
    run("add", "-A")
    run("commit", "-qm", "none yet")
    base = run("rev-parse", "HEAD")
    tools = tmp_path / "w" / "tools" / "ci"
    tools.mkdir(parents=True)
    (tools / "check_ledger.py").write_text((REPO / "tools" / "ci" / "check_ledger.py").read_text().replace(
        "sys.path.insert(0, str(ROOT))", f"sys.path.insert(0, {str(REPO)!r})"))

    def check():
        return subprocess.run([sys.executable, str(tools / "check_ledger.py"), base, "HEAD"], cwd=w, capture_output=True, text=True)
    led.write_text(json.dumps({"cumulative_inr": 0, "entries": [e]}))
    run("add", "data")
    run("commit", "-qm", "first use")
    assert check().returncode == 0
    led.write_text(json.dumps({"cumulative_inr": 0, "entries": [dict(e, allowance_share=0.0)]}))
    run("commit", "-qam", "rewrite")
    r = check()
    assert r.returncode == 1 and "changed" in r.stdout
