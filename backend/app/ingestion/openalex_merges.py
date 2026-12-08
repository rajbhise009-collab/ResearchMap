"""OpenAlex merge redirects we refuse to follow.

OpenAlex merges duplicate works: the old id then redirects to the surviving
id. Sometimes the surviving record is a different work. For the ids listed
in data/openalex/rejected_merges.json (owner decisions), we keep our own
metadata and never take the redirect target's title, flags or id.
Deterministic; no API call.
"""
from __future__ import annotations

import json
from functools import lru_cache

from backend.app.config import REPO_ROOT

PATH = REPO_ROOT / "data" / "openalex" / "rejected_merges.json"


def _native(wid: str) -> str:
    return wid.rsplit("/", 1)[-1].rsplit(":", 1)[-1].upper()


@lru_cache(maxsize=1)
def rejected() -> dict[str, dict]:
    return json.loads(PATH.read_text())["rejected"] if PATH.exists() else {}


def is_rejected(wid: str) -> bool:
    return _native(wid) in rejected()


def follow(requested: str, returned: str) -> bool:
    """True if a record returned for `requested` may be used. A redirect
    (returned id differs) from a rejected id is refused; anything else is
    allowed."""
    req, ret = _native(requested), _native(returned)
    return req == ret or req not in rejected()
