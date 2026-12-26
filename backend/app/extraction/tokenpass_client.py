"""Token-pass extraction provider: Vercel AI Gateway, locked to the Token Pass. For tests only so far.

Wired, NOT usable yet. A real call is refused unless ALL of these hold:
  - config/tokenpass.json carries the owner's go for this purpose ("go test 4");
  - for anything except Test 4 itself, that model passed Test 4 (data/qa/test4/scores.json);
  - it runs on the owner's Mac: never in CI, never inside pytest;
  - RESEARCHMAP_TOKENPASS_KEY is set (local .env, read through config.py; never printed or logged).

It cannot spend money by falling back to another provider:
  - the address is fixed in code (URL), and no setting changes it;
  - every request says providerOptions.gateway.only = ["token-pass"], which Vercel documents as a hard filter that never
    fails over, and names no fallback models;
  - the answer must say that token-pass served it (finalProvider; resolvedProvider can read token-pass even after a
    failover, so it is not used). Any other provider, or none named, stops the run and the answer is not saved;
  - 402, 403 and 429 stop the run. Nothing is retried after them.

Allowance (config/tokenpass.json; docs read 2026-12-26): each model's list-price use counts against a per-model equivalent
of the month's allowance, and a 5-hour window allows 20% of the month. `Allowance` refuses a call whose worst case would
pass the limits, counting every recorded call of the last 5 hours (a rolling window: never looser than Vercel's fixed one).

Ledger: data/spend_ledger_tokenpass.json, separate from Gemini's and Anthropic's, append-only, written only here.
This module turns prompts into raw text plus usage; parsing, checks and every judgement stay in code elsewhere.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from backend.app.extraction.llm_client import LLMClient, Validator

_REPO_ROOT = Path(__file__).resolve().parents[3]
URL = "https://ai-gateway.vercel.sh/v1/chat/completions"
KEY_ENV = "RESEARCHMAP_TOKENPASS_KEY"
PROVIDER = "tokenpass"
PROVIDER_SLUG = "token-pass"             # Vercel's name for the provider the Token Pass pays for
MODELS = ("zai/glm-5.4", "zai/glm-5.3", "deepseek/deepseek-v4.1-flash")   # the owner's list; all three covered on 2026-12-26
MAX_TOKENS = 16_000
STOP_STATUS = (402, 403, 429)
CONFIG = _REPO_ROOT / "config" / "tokenpass.json"
SCORES = _REPO_ROOT / "data" / "qa" / "test4" / "scores.json"
WINDOW_S, MONTH_S = 5 * 3600, 31 * 86400


class TokenPassRefused(RuntimeError):
    """Nothing was sent."""


class TokenPassStop(RuntimeError):
    """The run must stop now. Everything answered before this is already saved."""


class TokenPassRejected(RuntimeError):
    """This one request was refused as unusable (HTTP 400, 413 or 422): no answer, so it counts as an invalid output."""


class TokenPassNoAnswer(RuntimeError):
    """This one request got no answer after every try (time-outs or HTTP 5xx). The caller decides whether to go on."""


@dataclass(frozen=True)
class Answer:
    text: str
    usage: dict
    model: str                               # what was asked for
    finish_reason: str | None
    served: dict                             # what answered: provider, model, snapshot, generation id, as the gateway named them


# ------------------------------------------------------------------ permission

def config() -> dict:
    return json.loads(CONFIG.read_text())


def cache_model_id(model: str) -> str:
    """'tokenpass:zai/glm-5.4': the model part of keys, provenance and the ledger."""
    return f"{PROVIDER}:{model}"


def check_go(purpose: str, model: str, cfg: dict | None = None) -> None:
    """The owner's go for this purpose, in config/tokenpass.json on disk, with their words and the date. Default: refuse."""
    go = ((cfg or config()).get("go") or {}).get(purpose)
    if not (isinstance(go, dict) and go.get("date") and go.get("owner_words")):
        raise TokenPassRefused(f"no owner go for {purpose!r} in config/tokenpass.json; nothing sent")
    if purpose != "test4":
        res = json.loads(SCORES.read_text())["results"] if SCORES.exists() else {}
        if not (res.get(model) or {}).get("allowed", {}).get(purpose):
            raise TokenPassRefused(f"{model} has not passed Test 4 for {purpose!r}; nothing sent")


def _key() -> str:
    from backend.app.config import get_settings
    k = get_settings().tokenpass_key
    k = k.get_secret_value().strip() if k else ""
    if not k:
        raise TokenPassRefused(f"{KEY_ENV} is not set in this checkout's .env; the tokenpass provider has no other key")
    return k


# ------------------------------------------------------------------ allowance and ledger

def ledger_path() -> Path:
    # the override exists for tests only: outside pytest it is ignored
    env = os.environ.get("RM_TOKENPASS_LEDGER_PATH") if os.environ.get("PYTEST_CURRENT_TEST") else None
    return Path(env) if env else _REPO_ROOT / "data" / "spend_ledger_tokenpass.json"


def list_usd(model: str, prompt_tokens: int, output_tokens: int, cfg: dict | None = None) -> float:
    """List price. Cached input is charged as normal input: how it counts is not documented, so never under-counted."""
    p = (cfg or config())["models"][model]
    return (prompt_tokens * p["input_usd_per_mtok"] + output_tokens * p["output_usd_per_mtok"]) / 1e6


def share(model: str, prompt_tokens: int, output_tokens: int, cfg: dict | None = None) -> float:
    """Part of one month's allowance this use takes (1.0 = the whole month)."""
    cfg = cfg or config()
    return list_usd(model, prompt_tokens, output_tokens, cfg) / cfg["models"][model]["month_equivalent_usd"][cfg["plan"]]


def tokens_upper(prompt: str) -> int:
    """More tokens than any of these models should count: 2.2 characters each (English text runs near 4)."""
    return int(len(prompt) / 2.2) + 50


class Allowance:
    """Refuses a call that could pass a limit, and records every answered one. Safe for the runner's threads."""

    def __init__(self, cfg: dict | None = None, now=time.time) -> None:
        self.cfg, self.now = cfg or config(), now
        self._lock, self._held = threading.Lock(), 0.0

    @staticmethod
    def entries() -> list[dict]:
        p = ledger_path()
        return json.loads(p.read_text()).get("entries", []) if p.exists() else []

    def used(self, seconds: float) -> float:
        t = self.now() - seconds
        return sum(float(e["allowance_share"]) for e in self.entries() if e["ts"] > t)

    def hold(self, model: str, prompt: str, max_tokens: int) -> float:
        worst = share(model, tokens_upper(prompt), max_tokens, self.cfg)
        with self._lock:
            for name, secs, cap in (("5-hour window", WINDOW_S, self.cfg["stop_at_window_share"]),
                                    ("month", MONTH_S, self.cfg["stop_at_month_share"])):
                used = self.used(secs) + self._held
                if used + worst > cap:
                    raise TokenPassStop(f"{name}: {used:.1%} of the month's allowance used or in flight, and this call could take "
                                        f"{worst:.2%}; the limit here is {cap:.0%}. Run the same command again later")
            self._held += worst
        return worst

    def release(self, held: float) -> None:
        with self._lock:
            self._held = max(0.0, self._held - held)

    def record(self, *, stage: str, key: str, model: str, prompt_tokens: int, output_tokens: int, note: str | None = None,
               answered_by: str | None = None) -> dict:
        """One line per request that may have been served. cost_inr is money: 0, the pass is prepaid."""
        from backend.app.extraction.ledger_rules import LedgerAppendOnlyError, append_only_violation
        e = {"ts": self.now(), "stage": stage, "provider": PROVIDER, "answered_by": answered_by, "model": cache_model_id(model), "key": key,
             "prompt_tokens": int(prompt_tokens), "output_tokens": int(output_tokens),
             "list_usd": list_usd(model, prompt_tokens, output_tokens, self.cfg),
             "allowance_share": share(model, prompt_tokens, output_tokens, self.cfg), "plan": self.cfg["plan"],
             "cost_inr": 0.0, **({"note": note} if note else {})}
        p = ledger_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, open(p.with_suffix(".lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            old = json.loads(p.read_text()) if p.exists() else None
            entries = (old or {"entries": []})["entries"] + [e]
            new = {"provider": PROVIDER, "note": "Token Pass use. Prepaid: cost_inr is 0; allowance_share is the part of one month's allowance.",
                   "cumulative_inr": sum(x["cost_inr"] for x in entries), "entries": entries}
            why = append_only_violation(old, new)
            if why:
                raise LedgerAppendOnlyError(f"{p}: {why}")
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(new, indent=1) + "\n")
            tmp.replace(p)
        return e


# ------------------------------------------------------------------ one request

def request_body(model: str, prompt: str, max_tokens: int = MAX_TOKENS) -> dict:
    if model not in MODELS:
        raise TokenPassRefused(f"{model!r} is not one of {MODELS}; nothing sent")
    return {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "stream": False,
            "response_format": {"type": "json_object"},                       # as the Gemini baseline: JSON mode, no schema
            "providerOptions": {"gateway": {"only": [PROVIDER_SLUG]}}}


def _dict(x) -> dict:
    return x if isinstance(x, dict) else {}


def answering_provider(body: dict) -> str | None:
    """Who served the answer, from both places Vercel documents. None if unnamed or if they disagree."""
    ch = body.get("choices")
    msg = _dict(_dict(ch[0]).get("message")) if isinstance(ch, list) and ch else {}
    found = {_dict(_dict(m.get("gateway")).get("routing")).get("finalProvider")
             for m in (msg.get("provider_metadata"), body.get("providerMetadata")) if isinstance(m, dict)}
    return found.pop() if len(found) == 1 else None


def same_model(asked: str, answered) -> bool:
    """The model asked for: its full name, the name without its maker, or either with a snapshot date. Never a sibling."""
    if answered is None:
        return True                          # Vercel's example shows the full name; a missing one is recorded, not guessed
    names = "|".join(re.escape(n) for n in (asked, asked.split("/", 1)[1]))
    return re.fullmatch(rf"(?:{names})(?:-\d{{4,8}})?", str(answered)) is not None


class TokenPassClient(LLMClient):
    """`transport` is for tests (httpx.MockTransport). Without one, every real-call condition is checked here, first."""

    def __init__(self, model: str, *, purpose: str, stage: str, transport=None, allowance: Allowance | None = None,
                 timeout_s: float = 600.0, sleep=time.sleep) -> None:
        import httpx
        if model not in MODELS:
            raise TokenPassRefused(f"{model!r} is not one of {MODELS}")
        if transport is None:
            if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("PYTEST_CURRENT_TEST"):
                raise TokenPassRefused("the tokenpass provider runs on the owner's Mac only, never in CI or a test")
            check_go(purpose, model)
            key = _key()
        else:
            key = "test-only"
        self.model, self.stage, self.name = model, stage, cache_model_id(model)
        self.allowance, self._sleep = allowance or Allowance(), sleep
        # trust_env off: no proxy or netrc setting can send the key elsewhere; redirects are never followed
        self._http = httpx.Client(transport=transport, timeout=timeout_s, trust_env=False, follow_redirects=False,
                                  headers={"Authorization": f"Bearer {key}"})

    def ask(self, prompt: str, *, key: str = "", max_tokens: int = MAX_TOKENS, tries: int = 3) -> Answer:
        import httpx
        body, last = request_body(self.model, prompt, max_tokens), ""
        for n in range(tries):
            held = self.allowance.hold(self.model, prompt, max_tokens)
            try:
                try:
                    r = self._http.post(URL, json=body)
                except httpx.TransportError as e:                    # it may still have been served: count the worst case
                    last = type(e).__name__
                    self._record(key, tokens_upper(prompt), max_tokens, note=f"no answer ({last}): counted at its worst case")
                else:
                    if r.status_code in STOP_STATUS:
                        raise TokenPassStop(f"HTTP {r.status_code}: {self._why(r)}")
                    if r.status_code == 200:
                        return self._read(r, key, prompt)
                    if r.status_code in (400, 413, 422):
                        raise TokenPassRejected(f"HTTP {r.status_code}: {self._why(r)}")
                    if r.status_code < 500:
                        raise TokenPassStop(f"HTTP {r.status_code}: {self._why(r)}")
                    last = f"HTTP {r.status_code}"
            finally:
                self.allowance.release(held)
            if n < tries - 1:
                self._sleep(5 * 3 ** n)
        raise TokenPassNoAnswer(f"no answer after {tries} tries ({last})")

    def _read(self, r, key: str, prompt: str) -> Answer:
        try:
            body = _dict(r.json())
        except ValueError:
            body = {}
        u, who = _dict(body.get("usage")), answering_provider(body)
        got = "prompt_tokens" in u and "completion_tokens" in u
        pt, ct = (int(u["prompt_tokens"]), int(u["completion_tokens"])) if got else (tokens_upper(prompt), MAX_TOKENS)
        if who != PROVIDER_SLUG:
            self._record(key, pt, ct, note=f"answered by {str(who)[:40]!r}, not {PROVIDER_SLUG}: answer thrown away, run stopped")
            raise TokenPassStop(f"the answer came from {who!r}, not {PROVIDER_SLUG!r}: not saved. Check the Vercel usage page for a charge")
        if not same_model(self.model, body.get("model")):
            self._record(key, pt, ct, note="another model answered: answer thrown away, run stopped")
            raise TokenPassStop(f"asked {self.model}, answered by {str(body.get('model'))[:60]!r}: not saved")
        self._record(key, pt, ct, answered_by=who, note=None if got else "no token counts in the answer: counted at its worst case")
        ch = _dict((body.get("choices") or [{}])[0])
        msg = _dict(ch.get("message"))
        gw = _dict(_dict(msg.get("provider_metadata") or body.get("providerMetadata")).get("gateway"))
        served = {"provider": who, "model": body.get("model"), "snapshot": _dict(gw.get("routing")).get("canonicalSlug"),
                  "generation_id": gw.get("generationId") or body.get("id")}
        return Answer(text=str(msg.get("content") or ""), usage=u, model=self.model, finish_reason=ch.get("finish_reason"), served=served)

    def _record(self, key: str, pt: int, ct: int, note: str | None, answered_by: str | None = None) -> None:
        self.allowance.record(stage=self.stage, key=key, model=self.model, prompt_tokens=pt, output_tokens=ct, note=note,
                              answered_by=answered_by)

    @staticmethod
    def _why(r) -> str:
        try:
            e = _dict(_dict(r.json()).get("error"))
            why = f"{e.get('type')}: {e.get('message')}"[:300]
        except ValueError:
            why = "no reason given"
        wait = r.headers.get("retry-after")
        return why + (f" (retry after {wait[:12]} s)" if wait else "")

    def generate(self, prompt: str, *, validate: Validator | None = None) -> str:
        text = self.ask(prompt).text
        if validate is not None:
            validate(text)
        return text


__all__ = ["URL", "KEY_ENV", "PROVIDER", "PROVIDER_SLUG", "MODELS", "MAX_TOKENS", "TokenPassRefused", "TokenPassStop", "TokenPassRejected", "TokenPassNoAnswer", "Answer",
           "Allowance", "TokenPassClient", "answering_provider", "cache_model_id", "check_go", "config", "ledger_path", "list_usd",
           "request_body", "same_model", "share", "tokens_upper"]
