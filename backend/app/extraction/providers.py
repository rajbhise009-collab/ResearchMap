"""Extraction provider switch: gemini (default, unchanged) | anthropic. (tokenpass exists for Test 4 only.)

The provider is chosen explicitly (EXTRACTION_PROVIDER or an argument); an
unknown value is refused, never mapped to a default. The provider and model
travel with every extraction through the client's `name`
('gemini:gemini-3.6-flash' / 'anthropic:claude-haiku-5-5'), which is the
model component of the cache key, the `extractor` provenance field and the
ledger `model`. Existing Gemini extractions are untouched: a different
provider is a different cache key, so nothing is overwritten.
"""
from __future__ import annotations

import os

PROVIDERS = ("gemini", "anthropic")
DEFAULT = "gemini"
# Never chosen by a setting: only tools/qa/test4.py builds this one, with the owner's go. A production run that asked for it
# must fail here, not fall through to a paid provider.
TEST_ONLY = ("tokenpass",)


def provider_from_env() -> str:
    p = (os.environ.get("EXTRACTION_PROVIDER") or DEFAULT).strip().lower()
    if p in TEST_ONLY:
        raise ValueError(f"EXTRACTION_PROVIDER={p} is refused: it has not passed Test 4 (docs/test4-preregistration.md)")
    if p not in PROVIDERS:
        raise ValueError(f"EXTRACTION_PROVIDER must be one of {PROVIDERS}, got {p!r}")
    return p


def batch_client_for(provider: str, *, gemini_model: str | None = None, schema: dict | None = None, sdk=None):
    if provider == "gemini":
        from backend.app.config import get_settings
        from backend.app.extraction.batch_client import GeminiBatchClient
        return GeminiBatchClient(model_name=gemini_model or get_settings().gemini_model)
    if provider == "anthropic":
        from backend.app.extraction.anthropic_client import AnthropicBatchClient
        return AnthropicBatchClient(schema=schema, sdk=sdk)
    if provider in TEST_ONLY:
        raise ValueError(f"{provider} has no batch API; use tokenpass_client.TokenPassClient")
    raise ValueError(f"unknown provider {provider!r}")
