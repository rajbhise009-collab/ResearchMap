"""Anthropic key check (free) — reusable form of the Haiku task's step 0.

  .venv/bin/python tools/qa/key_check.py

  a. RESEARCHMAP_ANTHROPIC_KEY is present: prints its length and whether it
     starts with "sk-ant-" (never the value, never more than that).
  b. the generic Anthropic key variable is NOT set (setting it would switch
     Claude Code to API billing).
  c. GET /v1/models with the key: HTTP status, and whether claude-haiku-5-5
     is listed (exact ID as returned).
  d. one free POST /v1/messages/count_tokens on a short string: status.

Exit 0 only if a-d all pass. No generation; nothing is billed.
"""
from __future__ import annotations

import os

import httpx

KEY_ENV = "RESEARCHMAP_ANTHROPIC_KEY"
FORBIDDEN_ENV = "ANTHROPIC" + "_API_KEY"     # assembled: the repo never names it
MODEL = "claude-haiku-5-5"
API = "https://api.anthropic.com/v1"


def run() -> dict:
    out: dict = {}
    k = os.environ.get(KEY_ENV, "")
    out["a"] = {"present": bool(k), "length": len(k), "starts_sk_ant": k.startswith("sk-ant-"),
                "pass": bool(k) and k.startswith("sk-ant-")}
    out["b"] = {"generic_variable_set": FORBIDDEN_ENV in os.environ, "pass": FORBIDDEN_ENV not in os.environ}
    if not out["a"]["pass"] or not out["b"]["pass"]:
        return out
    h = {"x-api-key": k, "anthropic-version": "2023-06-01"}
    with httpx.Client(timeout=30) as c:
        try:
            r = c.get(f"{API}/models", params={"limit": 1000}, headers=h)
            ids = [m["id"] for m in r.json().get("data", [])] if r.status_code == 200 else []
            out["c"] = {"status": r.status_code, "model_listed": MODEL if MODEL in ids else None,
                        "pass": r.status_code == 200 and MODEL in ids}
        except httpx.HTTPError as e:
            out["c"] = {"status": None, "error": type(e).__name__, "pass": False}
        try:
            r = c.post(f"{API}/messages/count_tokens", headers=h,
                       json={"model": MODEL, "messages": [{"role": "user", "content": "Token count test string."}]})
            out["d"] = {"status": r.status_code, "pass": r.status_code == 200}
        except httpx.HTTPError as e:
            out["d"] = {"status": None, "error": type(e).__name__, "pass": False}
    return out


def main() -> int:
    res = run()
    for step in ("a", "b", "c", "d"):
        if step in res:
            print(step, {k: v for k, v in res[step].items()})
    ok = all(res.get(s, {}).get("pass") for s in ("a", "b", "c", "d"))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
