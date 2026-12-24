"""Contradiction-audit reader — maps raw-flagged pairs to hand-audited
verdicts (genuine / artifact / duplicate) so the UI can show only the
genuine ones headline and separate the set-aside pairs with reasons.

The lookup key is (a_paper_id, b_paper_id, a_text[:60], b_text[:60])
rather than an index so a re-run of the contradiction pass with
different pair ordering doesn't invalidate the audit. Verdicts live in
`data/domains/<slug>/reasoning/contradiction_audit.json`.
"""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.api import display_titles
from backend.app.config import REPO_ROOT

_UNAUDITED_DEFAULT = {"verdict": "unaudited",
                       "reason": "No audit recorded for this pair.",
                       "basis": None}


def _audit_path(slug: str) -> Path:
    return (REPO_ROOT / "data" / "domains" / slug / "reasoning"
            / "contradiction_audit.json")


def _norm(text: str, n: int | None = 60) -> str:
    return " ".join((text or "").split())[:n].strip()


def load_audit(slug: str) -> dict:
    p = _audit_path(slug)
    if not p.exists():
        return {"domain": slug, "verdicts": [], "basis": None}
    return json.loads(p.read_text())


def _key(a_pid: str, b_pid: str, a_text: str, b_text: str) -> tuple:
    """Canonical key. Unordered pair (sorted), plus first ~60 chars of
    each text so a rerun with reordered pairs still maps."""
    a, b = sorted([(a_pid, _norm(a_text)), (b_pid, _norm(b_text))])
    return (a[0], b[0], a[1], b[1])


def _full_key(a_pid: str, b_pid: str, a_text: str, b_text: str) -> tuple:
    """Whole claim texts, for pairs of one paper pair whose claims share their first 60 characters."""
    a, b = sorted([(a_pid, _norm(a_text, None)), (b_pid, _norm(b_text, None))])
    return ("full", a[0], b[0], a[1], b[1])


RECHECK = "contradiction_recheck.json"


def layer_recheck(audit: dict, recheck: dict | None) -> dict:
    """The audit as it stands now. The audit file is append-only: an entry is never rewritten. A later check of the same pair is
    its own dated record in contradiction_recheck.json and is laid over it here, on a copy, with what it replaced under
    "previous". Rows keep their order and number."""
    if not recheck or not recheck.get("items"):
        return audit
    def key(v):
        return (_full_key if v.get("full_text") else _key)(v["a_paper_id"], v["b_paper_id"],
                                                          v.get("a_text_starts", ""), v.get("b_text_starts", ""))
    later = {key(i): i for i in recheck["items"]}
    out = []
    for v in audit.get("verdicts", []):
        r = later.get(key(v)) if "a_paper_id" in v else None
        if r:
            changed = r["verdict"] != v["verdict"]
            v = {**v, **{k: x for k, x in r.items() if k not in ("a_text_starts", "b_text_starts", "reason")},
                 **({"reason": r["reason"], "previous": {k: v.get(k) or audit.get(k) for k in ("verdict", "reason", "date", "basis")}}
                    if changed else {"recheck_reason": r["reason"], "date": v.get("date", audit.get("date")),
                                     "basis": v.get("basis", audit.get("basis"))})}
        out.append(v)
    return {**audit, "verdicts": out}


def load_current(slug: str) -> dict:
    """The audit with every later check laid over it: what the site shows and counts."""
    p = _audit_path(slug).with_name(RECHECK)
    return layer_recheck(load_audit(slug), json.loads(p.read_text()) if p.exists() else None)


def verdict_lookup(slug: str) -> dict[tuple, dict]:
    """Return a dict keyed by canonical pair-key → verdict record.
    Records include: verdict, reason, topic, basis, date (a verdict's own
    basis and date, when it has them, else the file's)."""
    audit = load_current(slug)
    basis = audit.get("basis")
    date = audit.get("date")
    out: dict[tuple, dict] = {}
    for v in audit.get("verdicts", []):
        key = _full_key if v.get("full_text") else _key
        k = key(v["a_paper_id"], v["b_paper_id"],
                v.get("a_text_starts", ""), v.get("b_text_starts", ""))
        out[k] = {
            "verdict": v.get("verdict", "unaudited"),
            "reason": v.get("reason", ""),
            "topic": v.get("topic", ""),
            "basis": v.get("basis", basis), "date": v.get("date", date),
            # a second read of a set-aside pair: it may still be a disagreement (listed as less sure, never counted)
            **({"less_sure": True} if v.get("second_read") == "less_sure" else {}),
            # the re-check (tools/launch/apply_recheck.py): what it was read against, and each paper's own words, by paper id
            # (its guess at why they differ stays in the re-check file: only the twelve in docs/launch/flagship-12.md were read again)
            **{f: v[f] for f in ("checked_against", "rechecked", "recheck_reason") if v.get(f)},
            **({"quotes": {v["a_paper_id"]: v["quotes"]["a"], v["b_paper_id"]: v["quotes"]["b"]}} if v.get("quotes") else {}),
        }
    return out


def attach_verdicts(slug: str, contradictions: list[dict]) -> list[dict]:
    """Given a list of raw-flagged contradiction records (with
    a_paper_id/b_paper_id/a_text/b_text) attach the verdict from the
    audit. Records without a match get 'unaudited'."""
    table = verdict_lookup(slug)
    out = []
    for c in contradictions:
        ids_texts = (c.get("a_paper_id", ""), c.get("b_paper_id", ""),
                     c.get("a_text", ""), c.get("b_text", ""))
        v = (table.get(_full_key(*ids_texts)) or table.get(_key(*ids_texts))
             or _UNAUDITED_DEFAULT.copy())
        merged = dict(c)
        merged["audit"] = v
        # the hand-written question title, while its two claims are still the ones it was written from
        title = display_titles.for_pair(slug, c)
        if title:
            merged["display_title"] = title
        out.append(merged)
    return out


def audit_summary(slug: str, contradictions: list[dict]) -> dict:
    """Counts: raw_flagged, genuine, artifact, duplicate, unaudited."""
    from collections import Counter
    attached = attach_verdicts(slug, contradictions)
    counts = Counter(c["audit"]["verdict"] for c in attached)
    return {
        "raw_flagged": len(contradictions),
        "genuine": counts.get("genuine", 0),
        "artifact": counts.get("artifact", 0),
        "duplicate": counts.get("duplicate", 0),
        "unaudited": counts.get("unaudited", 0),
        "confirmed": counts.get("genuine", 0),  # headline number
    }


__all__ = ["load_audit", "load_current", "layer_recheck", "verdict_lookup", "attach_verdicts",
            "audit_summary"]
