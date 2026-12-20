"""Anthropic (Claude Haiku) provider for extraction — Batch API only.

Wired, NOT enabled by default: the default provider stays Gemini everywhere
(`EXTRACTION_PROVIDER`, default "gemini"). Nothing here is reached unless a
caller asks for provider "anthropic" explicitly.

Credentials. The key is read ONLY from RESEARCHMAP_ANTHROPIC_KEY and passed to
the SDK explicitly. We never construct a zero-argument client: the SDK would
otherwise fall back to other environment credentials or a signed-in CLI
profile and could bill a different organization. The key is never printed or
logged; `key_fingerprint()` exposes at most its first 7 characters.

Same narrow contract as the Gemini clients: this module turns rendered prompts
into raw model text plus usage. Parsing, validation, caching and every
judgement stay in code elsewhere (LLMs EXTRACT, code REASONS).

Request shape (one place, so the free token counter measures exactly what a
paid batch would send — see `request_params`):
  model            claude-haiku-5-5 (the exact ID /v1/models returned)
  effort           low (output_config.effort)
  structured JSON  output_config.format = json_schema from the stage's
                   Pydantic model, with constraints the API does not accept
                   stripped (Pydantic re-validates everything afterwards)
  max_tokens       16000

Chunking. A Haiku 5.5 request whose prompt is over 100,000 tokens is billed at
5x the rate, so no request may exceed CHUNK_LIMIT_TOKENS (90K) of input.
`chunk_text` splits long paper text on paragraph boundaries, deterministically;
`merge_extractions` merges per-chunk results deterministically (see there).
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable

KEY_ENV = "RESEARCHMAP_ANTHROPIC_KEY"
PROVIDER = "anthropic"
MODEL_ID = "claude-haiku-5-5"
EFFORT = "low"
MAX_TOKENS = 16000
CHUNK_LIMIT_TOKENS = 90_000           # hard ceiling per request (input)
PRICE_TIER_BOUNDARY = 100_000          # Haiku 5.5: prompts over this pay 5x

# Schema keywords stripped before sending (structured outputs rejects or
# ignores them); Pydantic validates the full constraints on the way back.
_STRIP_KEYS = {"title", "default", "minimum", "maximum", "exclusiveMinimum",
               "exclusiveMaximum", "minLength", "maxLength", "pattern", "format",
               "minItems", "maxItems", "examples", "description"}


class AnthropicKeyMissing(RuntimeError):
    pass


def get_key() -> str:
    """The ResearchMap key, from its one variable. Raises if unset."""
    k = os.environ.get(KEY_ENV, "")
    if not k:
        raise AnthropicKeyMissing(
            f"{KEY_ENV} is not set; the anthropic provider has no other credential source.")
    return k


def key_fingerprint() -> str:
    k = os.environ.get(KEY_ENV, "")
    return (k[:7] + "…") if k else "(unset)"


def make_sdk_client(*, max_retries: int = 6):
    """An SDK client bound to RESEARCHMAP_ANTHROPIC_KEY — never zero-arg."""
    import anthropic  # imported here: business logic never imports the SDK
    return anthropic.Anthropic(api_key=get_key(), max_retries=max_retries)


# --- request shape ---------------------------------------------------------

def strict_schema(model_cls) -> dict:
    """JSON schema for structured outputs from a Pydantic model: $defs
    inlined, unsupported keywords stripped, every object closed
    (additionalProperties false) with all properties required."""
    raw = model_cls.model_json_schema()
    defs = raw.pop("$defs", {})

    def walk(node):
        if isinstance(node, list):
            return [walk(n) for n in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return walk(copy.deepcopy(defs[node["$ref"].rsplit("/", 1)[-1]]))
        # keywords are stripped; property NAMES are never stripped (a field
        # called "description" is data, not an annotation: fixed 2026-12-20)
        out = {k: ({pk: walk(pv) for pk, pv in v.items()} if k == "properties" and isinstance(v, dict) else walk(v))
               for k, v in node.items() if k not in _STRIP_KEYS}
        if out.get("type") == "object" and "properties" in out:
            out["additionalProperties"] = False
            out["required"] = sorted(out["properties"])
        return out

    return walk(raw)


def answer_schema(fields: Iterable[str]) -> dict:
    """Structured-output schema for the field-by-field answers the
    study-design and effect-size prompts ask for:
    {field: {"value": ..., "source_sentence": "..."}}. The value may be a
    string, number or list; code validates it afterwards (extract.validate)."""
    val = {"anyOf": [{"type": "string"}, {"type": "number"},
                     {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "number"}]}}]}
    fld = {"type": "object", "properties": {"value": val, "source_sentence": {"type": "string"}},
           "required": ["source_sentence", "value"], "additionalProperties": False}
    fields = sorted(fields)
    return {"type": "object", "properties": {f: fld for f in fields}, "required": fields,
            "additionalProperties": False}


def flat_answer_schema(fields: Iterable[str]) -> dict:
    """Simplified field-by-field schema (amendment 3, 2026-12-20): every value
    is flat text or a number, no lists and no anyOf, because the nested
    answer_schema compiled to a grammar the API refused as too large. A list
    (datasets) arrives as delimited text; `unflatten_answer` turns it back
    into a list before the unchanged code validation runs."""
    fld = {"type": "object",
           "properties": {"value": {"type": ["string", "number"]}, "source_sentence": {"type": "string"}},
           "required": ["source_sentence", "value"], "additionalProperties": False}
    fields = sorted(fields)
    return {"type": "object", "properties": {f: fld for f in fields}, "required": fields,
            "additionalProperties": False}


def unflatten_answer(text: str, list_fields: Iterable[str] = ("datasets",)) -> str:
    """Fixed rule (amendment 3) for a flat answer's list fields: a value that
    parses as a JSON array is that array; otherwise text is split on ';'
    (trimmed, empties dropped); an empty value or 'not reported' is left as
    is. A whole-number float becomes an int. Returns JSON text; text that is
    not a JSON object is returned unchanged (validation then rejects it)."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text
    if not isinstance(data, dict):
        return text
    for f, item in data.items():
        if not isinstance(item, dict):
            continue
        v = item.get("value")
        if isinstance(v, float) and v.is_integer():
            item["value"] = int(v)
        if f in set(list_fields) and isinstance(v, str) and v.strip() and v.strip().lower() != "not reported":
            vs = v.strip()
            parsed = None
            if vs.startswith("["):
                try:
                    parsed = json.loads(vs)
                except json.JSONDecodeError:
                    parsed = None
            item["value"] = ([str(x) for x in parsed] if isinstance(parsed, list)
                             else [x.strip() for x in vs.split(";") if x.strip()])
    return json.dumps(data)


def preflight_formats(sdk, schemas: dict[str, dict]) -> dict[str, tuple[str | None, dict | None]]:
    """Compile each distinct output format against the real API before a
    paid batch: one minimal standard Messages request per schema (tiny
    prompt, max_tokens 16). count_tokens does not compile the grammar, so it
    cannot catch a format the API refuses. NOT free: an accepted check bills
    its few hundred input tokens at standard rates (about $0.0003); a refused
    one returns a 400. Returns {name: (None if accepted else the API's
    message, usage dict if billed)}; callers run it under the money guard
    and record the usage."""
    out: dict[str, tuple[str | None, dict | None]] = {}
    for name, schema in sorted(schemas.items()):
        try:
            resp = sdk.messages.create(**{**request_params("Reply with any JSON matching the format.", schema),
                                          "max_tokens": 16})
        except Exception as e:  # noqa: BLE001 — a 400 is the result; anything else propagates
            if getattr(e, "status_code", None) != 400:
                raise
            out[name] = (str(getattr(e, "message", None) or e)[:300], None)
            continue
        u = getattr(resp, "usage", None)
        usage = u.model_dump() if hasattr(u, "model_dump") else dict(u or {})
        out[name] = (None, usage)
    return out


def request_params(prompt: str, schema: dict | None, effort: str = EFFORT) -> dict:
    """The Messages API params for one extraction request."""
    p: dict = {
        "model": MODEL_ID,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
        "output_config": {"effort": effort},
    }
    if schema is not None:
        p["output_config"]["format"] = {"type": "json_schema", "schema": schema}
    return p


def count_params(prompt: str, schema: dict | None) -> dict:
    """The subset of request_params that /v1/messages/count_tokens takes."""
    p = request_params(prompt, schema)
    p.pop("max_tokens")
    return p


def cache_model_id() -> str:
    """Model identity used in cache keys / provenance / ledger:
    provider-qualified, like 'gemini:gemini-3.6-flash'."""
    return f"{PROVIDER}:{MODEL_ID}"


# --- chunking + deterministic merge ----------------------------------------

def chunk_text(text: str, n_chunks: int) -> list[str]:
    """Split `text` into `n_chunks` pieces of roughly equal length on
    paragraph (blank-line) boundaries; falls back to line, then character
    boundaries for a paragraph longer than one chunk. Deterministic."""
    if n_chunks <= 1 or not text:
        return [text]
    target = max(1, len(text) // n_chunks)
    paras = text.split("\n\n")
    pieces: list[str] = []
    for para in paras:
        while len(para) > target:
            cut = para.rfind("\n", 0, target)
            cut = cut if cut > target // 2 else target
            pieces.append(para[:cut])
            para = para[cut:]
        pieces.append(para)
    chunks: list[str] = []
    cur = ""
    for piece in pieces:
        if cur and len(cur) + len(piece) + 2 > target and len(chunks) < n_chunks - 1:
            chunks.append(cur)
            cur = piece
        else:
            cur = f"{cur}\n\n{piece}" if cur else piece
    if cur:
        chunks.append(cur)
    return chunks


def chunks_needed(prompt_tokens: int, text_tokens: int,
                  limit: int = CHUNK_LIMIT_TOKENS) -> int:
    """How many text chunks keep every request under `limit`, given the
    whole prompt's tokens and the share that is paper text. Pads 5% per
    chunk for uneven splits."""
    if prompt_tokens <= limit:
        return 1
    overhead = max(0, prompt_tokens - text_tokens)
    room = limit - overhead
    if room <= 0:
        raise ValueError("prompt overhead alone exceeds the chunk limit")
    n = 1
    while text_tokens * 1.05 / n > room:
        n += 1
    return n


_LIST_FIELDS = ("claims", "methodologies", "limitations", "future_work")


def merge_extractions(parts: list[dict]) -> dict:
    """Merge per-chunk extraction JSON deterministically.

    Scalars come from the first chunk (which holds title/abstract). List
    fields are concatenated in chunk order; an item whose normalized text
    already appeared is dropped (first occurrence wins). No item is
    rewritten, ranked or judged — the merge is mechanical."""
    if not parts:
        raise ValueError("nothing to merge")
    out = copy.deepcopy(parts[0])
    for f in _LIST_FIELDS:
        seen: set[str] = set()
        merged = []
        for part in parts:
            for item in part.get(f) or []:
                key = _norm(json.dumps(item.get("text", item), sort_keys=True)
                            if isinstance(item, dict) else str(item))
                if key in seen:
                    continue
                seen.add(key)
                merged.append(item)
        if f in out or merged:
            out[f] = merged
    return out


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


# --- batch client ------------------------------------------------------------

@dataclass
class AnthropicBatchJob:
    batch_id: str
    state: str
    raw: dict = field(default_factory=dict)

    @property
    def done(self) -> bool:
        return self.state == "ended"

    @property
    def succeeded(self) -> bool:
        return self.state == "ended"


def usage_to_ledger(usage: dict) -> dict:
    """Anthropic usage -> the ledger's token fields. Thinking is part of
    output_tokens on this API, so it is billed in full."""
    inp = int(usage.get("input_tokens") or 0) + int(usage.get("cache_read_input_tokens") or 0) \
        + int(usage.get("cache_creation_input_tokens") or 0)
    return {"prompt_tokens": inp, "candidates_tokens": int(usage.get("output_tokens") or 0),
            "thoughts_tokens": 0}


class AnthropicBatchClient:
    """Same surface as GeminiBatchClient: submit / poll / wait /
    results_with_usage. `sdk` is injectable for tests (no network)."""

    name = cache_model_id()

    def __init__(self, *, schema: dict | None = None, sdk=None, effort: str = EFFORT) -> None:
        self._schema = schema
        self._sdk = sdk
        self._effort = effort

    @property
    def model_name(self) -> str:
        return MODEL_ID

    def _client(self):
        if self._sdk is None:
            self._sdk = make_sdk_client()
        return self._sdk

    def submit(self, requests: dict[str, str], *, display_name: str = "") -> str:
        reqs = [{"custom_id": _custom_id(k), "params": request_params(p, self._schema, self._effort)}
                for k, p in sorted(requests.items())]
        self._ids = {_custom_id(k): k for k in requests}
        batch = self._client().messages.batches.create(requests=reqs)
        return batch.id

    def poll(self, batch_id: str) -> AnthropicBatchJob:
        b = self._client().messages.batches.retrieve(batch_id)
        return AnthropicBatchJob(batch_id=batch_id, state=b.processing_status,
                                 raw={"request_counts": getattr(b, "request_counts", None)})

    def wait(self, batch_id: str, *, poll_interval_s: float = 60.0,
             timeout_s: float = 26 * 3600) -> AnthropicBatchJob:
        start = time.time()
        while True:
            job = self.poll(batch_id)
            if job.done or time.time() - start > timeout_s:
                return job
            time.sleep(poll_interval_s)

    def results_with_usage(self, job: AnthropicBatchJob,
                           key_of: Callable[[str], str] | None = None) -> dict[str, tuple[str, dict]]:
        """{key: (text, usage)} for succeeded results; errored/expired
        results are omitted (never replaced by a placeholder)."""
        out: dict[str, tuple[str, dict]] = {}
        ids = getattr(self, "_ids", {})
        for r in self._client().messages.batches.results(job.batch_id):
            if r.result.type != "succeeded":
                continue
            msg = r.result.message
            text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
            usage = msg.usage.model_dump() if hasattr(msg.usage, "model_dump") else dict(msg.usage)
            key = (key_of or (lambda c: ids.get(c, c)))(r.custom_id)
            out[key] = (text, usage)
        return out


def _custom_id(key: str) -> str:
    """Batch custom_id must be [a-zA-Z0-9_-]{1,64}; paper ids carry ':'."""
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in key)
    if len(safe) > 64:
        safe = safe[:51] + "_" + hashlib.sha256(key.encode()).hexdigest()[:12]
    return safe


__all__ = ["KEY_ENV", "PROVIDER", "MODEL_ID", "EFFORT", "CHUNK_LIMIT_TOKENS",
           "PRICE_TIER_BOUNDARY", "AnthropicKeyMissing", "get_key", "key_fingerprint",
           "make_sdk_client", "strict_schema", "answer_schema", "flat_answer_schema", "unflatten_answer", "preflight_formats", "request_params", "count_params",
           "cache_model_id", "chunk_text", "chunks_needed", "merge_extractions",
           "AnthropicBatchClient", "AnthropicBatchJob", "usage_to_ledger"]
