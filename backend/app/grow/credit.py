"""The provider refuses for lack of credit (Gemini or Anthropic), mid-run.

`wrap` puts one guard in front of each paid client. The first refusal that is
about money (not an ordinary rate limit) is turned into ProviderRefused, a
SpendCapExceededError: every paid step already stops cleanly on that class,
so the run goes on with its free steps. After it, nothing paid is started at
that provider again in this run; a batch that was already paid for is still
polled and collected if the provider answers.

What providers send (the status code alone does not tell):
  Gemini     429 or 402 "Your prepayment credits are depleted", 429 "Your
             project has exceeded its monthly spending cap", 400/403 "billing
             ... enable"; an ordinary rate limit is ALSO a 429 that says
             "check your plan and billing details", and is not a refusal
  Anthropic  400 "Your credit balance is too low to access the Anthropic
             API", 400 "You have reached your specified API usage limits",
             402 billing_error
Messages here are our own fixed words: a raw HTTP error carries the request
URL, and with it the key.
"""
from __future__ import annotations

import re

from backend.app.extraction.spend_ledger import SpendCapExceededError

NAMES = {"gemini": "Gemini (Google)", "anthropic": "Claude (Anthropic)"}

_NO_CREDIT = re.compile(
    r"credit balance is too low|credits? (?:are|is|have been) (?:depleted|exhausted|used up)"
    r"|(?:exceeded|reached) (?:its|your|the) (?:monthly )?(?:spending cap|spend(?:ing)? limit)"
    r"|reached your specified (?:workspace )?api usage limits|billing_error|insufficient (?:credit|funds|balance)"
    r"|billing (?:to be enabled|is disabled|has not been enabled|account .{0,40}disabled)|enable billing", re.I)


class ProviderRefused(SpendCapExceededError):
    """The provider itself refuses paid calls. Nothing was charged for the refused call."""

    def __init__(self, provider: str, why: str):
        RuntimeError.__init__(self, f"{NAMES.get(provider, provider)} refused: {why}")
        self.provider, self.why = provider, why


def refusal(e: Exception) -> str | None:
    """Why this error means "no money at the provider", in our words, or None (an ordinary error)."""
    from backend.app.extraction.llm_client import DailyQuotaError
    if isinstance(e, DailyQuotaError):
        return "the account's daily quota is used up"
    resp = getattr(e, "response", None)
    code = getattr(resp, "status_code", None) or getattr(e, "status_code", None)
    if code == 402:
        return "no credit left (402)"
    if code not in (400, 403, 429):
        return None
    try:
        body = resp.text if resp is not None else ""
    except Exception:  # noqa: BLE001  (a streamed body that was never read)
        body = ""
    body += " " + str(getattr(e, "body", "") or "")
    return f"no credit left ({code})" if _NO_CREDIT.search(body) else None


class Purse:
    """Which providers have refused in this run (shared by every guard)."""

    def __init__(self):
        self.refused: dict[str, str] = {}

    def refuse(self, provider: str, why: str) -> ProviderRefused:
        self.refused.setdefault(provider, why)
        return ProviderRefused(provider, self.refused[provider])


class Guard:
    """A paid client. A refusal from any call is recorded; after it the `paid` calls (those that start
    paid work) are not made again, the others (polling, collecting) still are."""

    def __init__(self, inner, provider: str, purse: Purse, paid: tuple[str, ...]):
        self._inner, self._provider, self._purse, self._paid = inner, provider, purse, paid

    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr

        def call(*a, **k):
            if name in self._paid and self._provider in self._purse.refused:
                raise self._purse.refuse(self._provider, "")
            try:
                return attr(*a, **k)
            except SpendCapExceededError:
                raise
            except Exception as e:
                why = refusal(e)
                if why is None:
                    raise
                raise self._purse.refuse(self._provider, why) from None
        return call


def wrap(cl):
    """Guard every paid client of a run. `cl.purse.refused` then says who refused, and why."""
    purse = cl.purse or Purse()
    cl.purse = purse
    cl.llm = Guard(cl.llm, "gemini", purse, ("generate",))
    cl.embed = Guard(cl.embed, "gemini", purse, ("embed",))
    cl.batch = Guard(cl.batch, "gemini", purse, ("submit",))
    if cl.haiku is not None:
        cl.haiku = Guard(cl.haiku, "anthropic", purse, ("submit",))
    return cl
