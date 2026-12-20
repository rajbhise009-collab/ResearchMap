"""Validation gate (owner decision 2026-12-20): runs on every provider's output before anything is published.

Paper text and quotes are normalised the same way (Unicode NFKC, quotes and dashes, hyphens and line-break
hyphenation, PDF letter-spacing, whitespace, case). Then a value is WITHHELD when its quote is not in the paper,
when a number in it is not in its own quote (claims: not in the paper text, as claims carry no quote), or when it
fails a deterministic check (allowed design and direction values, whole-number sample size, "randomized" only when
the paper says random). A withheld value is marked "not verified" in data, logged with its reason, and shown as
"not verified" on pages; it is never shown as a finding.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

NOT_VERIFIED = "not verified"
NOT_REPORTED = "not reported"
_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_SPACED = re.compile(r"\b(?:[^\W\d_] ){3,}[^\W\d_]\b")          # "E X P E R I M E N T" (PDF letter-spacing)
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "‐": "-", "‑": "-",
                         "‒": "-", "–": "-", "—": "-", "−": "-", "­": ""})


def normalise(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s or "")).translate(_QUOTES)
    s = _SPACED.sub(lambda m: m.group(0).replace(" ", ""), s)
    s = re.sub(r"-\s*", "", s)                                   # hyphenation, line-break or not, on both sides
    return re.sub(r"\s+", " ", s).strip().lower()


def numbers(s: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(unicodedata.normalize("NFKC", str(s or "")))}


def quoted(quote: str, text: str) -> bool:
    """Every ' || '-separated sentence of the quote is in the text (after normalising both)."""
    parts = [normalise(p) for p in str(quote or "").split("||")]
    t = normalise(text)
    return bool(parts) and all(p and p in t for p in parts)


def check_field(field: str, value, quote: str, text: str, *, designs=None, directions=None) -> str | None:
    """Why this reported value must be withheld, or None."""
    if not quoted(quote, text):
        return "quote not in the paper text"
    if not numbers(value) <= numbers(quote):
        return "a number in the value is not in its quote"
    v = str(value).lower()
    if field == "design" and designs is not None and v not in designs:
        return f"design {value!r} is not an allowed value"
    if field == "design" and v == "randomized experiment" and "random" not in normalise(text):
        return "'randomized' but the paper never states randomization"
    if field == "result_direction" and directions is not None and v not in directions:
        return f"direction {value!r} is not an allowed value"
    if field == "sample_size" and not (isinstance(value, int) or str(value).isdigit()):
        return "sample size is not a whole number"
    return None


def gate_fields(fields: dict, text: str, *, paper_id: str, designs=None, directions=None) -> tuple[dict, list[dict]]:
    """Study-design fields ({field: {value, source_sentence, status}}) -> (gated fields, withheld entries)."""
    out, withheld = {}, []
    for f, fv in fields.items():
        fv = dict(fv)
        if fv.get("status") == "reported":
            why = check_field(f, fv.get("value"), fv.get("source_sentence"), text, designs=designs, directions=directions)
            if why:
                withheld.append({"paper_id": paper_id, "field": f, "value": fv.get("value"),
                                 "quote": fv.get("source_sentence"), "reason": why, "status": NOT_VERIFIED})
                fv = {"value": None, "source_sentence": None, "status": NOT_VERIFIED, "note": why}
        out[f] = fv
    return out, withheld


def gate_claims(ext: dict, text: str) -> tuple[dict, list[dict]]:
    """An extraction dict -> (extraction without withheld claims, withheld entries). A claim is withheld when a
    number in it is not in the paper text; its evidence goes with it."""
    have = numbers(text)
    keep, withheld = [], []
    for c in ext.get("claims") or []:
        missing = sorted(numbers(c.get("text", "")) - have)
        if missing:
            withheld.append({"paper_id": ext.get("paper_id"), "field": "claim", "claim_id": c.get("id"),
                             "value": c.get("text"), "reason": f"number(s) {', '.join(missing)} not in the paper text",
                             "status": NOT_VERIFIED})
        else:
            keep.append(c)
    gone = {w["claim_id"] for w in withheld}
    out = {**ext, "claims": keep, "evidence": [e for e in ext.get("evidence") or [] if e.get("claim_id") not in gone]}
    return out, withheld


def log_withheld(path: Path, entries: list[dict], *, run: str, provider: str) -> None:
    """Append every withheld value to the library's log (data/domains/<slug>/withheld.jsonl)."""
    if not entries:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with path.open("a") as fh:
        for e in entries:
            fh.write(json.dumps({**e, "run": run, "provider": provider, "logged_at": ts}, ensure_ascii=False) + "\n")


def withheld_for(path: Path) -> dict[str, list[dict]]:
    """paper_id -> its withheld values, from a library's log."""
    out: dict[str, list[dict]] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                out.setdefault(e["paper_id"], []).append({k: e.get(k) for k in ("field", "value", "reason", "status")})
    return out
