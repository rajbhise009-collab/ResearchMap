"""The /accuracy page's data: every figure read from committed data, never
typed into the page.

  python -m backend.app.api.accuracy      # writes frontend/public/data/accuracy.json

Sources: validation v1 (frontend/public/data/validation.json), the
registered benchmark (docs/benchmark-preregistration.md and its commit),
the method-transfer churn replay (data/qa/method_transfer_replay.json, from
tools/qa/replay_method_transfer.py), the owner's disagreement audits
(data/domains/*/reasoning/contradiction_audit.json), method-transfer
confirmations, recorded measurements (data/qa/measurements.json), the
site facts (coverage), retraction flags and Crossref events. What has not
been measured is listed as such. Deterministic; no LLM.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
DOMAINS = REPO_ROOT / "data" / "domains"
QA = REPO_ROOT / "data" / "qa"
PREREG = "docs/benchmark-preregistration.md"
PREREG_COMMIT = "726ed9938c6fe113519230a0073e192bf2840d7a"   # the registration (owner, 2026-12-08)


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _libs() -> list[dict]:
    return json.loads((PUB / "libraries.json").read_text())["libraries"]


def validation() -> dict:
    v = _j(PUB / "validation.json") or {}
    return {"verdict": v.get("verdict"), "plain": v.get("plain"), "n": v.get("n"),
            "addressed": v.get("addressed"), "n_required": v.get("n_required"), "power": v.get("power"),
            "rows": [{"ranking": "ResearchMap's ranking", "auc": v.get("engine_auc"), "ci": v.get("engine_auc_ci")},
                     {"ranking": "by citation count", "auc": v.get("citation_auc"), "ci": v.get("citation_auc_ci")},
                     {"ranking": "by recency", "auc": v.get("recency_auc"), "ci": None},
                     {"ranking": "chance", "auc": v.get("random_auc"), "ci": None}],
            "protocol_commit": v.get("protocol_commit"),
            "links": {"result": "/findings/validation-v1/", "protocol": "/findings/validation-protocol-v1/"}}


def benchmark() -> dict:
    exists = (REPO_ROOT / PREREG).exists()
    return {"status": "registered; not yet run" if exists else "not registered",
            "document": PREREG, "registration_commit": PREREG_COMMIT,
            "raters": "2 independent raters per item, PhD students or postdocs in the item's field, recruited by 2027-04-15",
            "rules": [{"rule": "G1", "measure": "status verdicts matching the raters' majority", "passes_if": "80% or more"},
                      {"rule": "G2", "measure": "'not addressed' verdicts the raters judge already addressed",
                       "passes_if": "20% or less"},
                      {"rule": "G3", "measure": "flagged disagreements the raters judge genuine", "passes_if": "70% or more"}]}


def lead_churn() -> dict | None:
    r = _j(QA / "method_transfer_replay.json")
    if not r:
        return None
    return {k: r[k] for k in ("runs", "before", "after", "summary", "measured_on", "method") if k in r}


def disagreement_audit() -> dict:
    by_lib, total, meta = {}, Counter(), None
    for lib in _libs():
        a = _j(DOMAINS / lib["slug"] / "reasoning" / "contradiction_audit.json")
        if not a:
            continue
        c = Counter(v.get("verdict") for v in a.get("verdicts") or [])
        by_lib[lib["slug"]] = dict(c)
        total.update(c)
        meta = meta or {"basis": a.get("basis"), "not_expert_review": a.get("not_expert_review")}
    n = sum(total.values())
    return {"audited": n, "by_verdict": dict(total), "by_library": by_lib,
            "genuine_share": round(total.get("genuine", 0) / n, 3) if n else None, **(meta or {})}


def method_transfer_confirmations() -> dict:
    c = Counter()
    for lib in _libs():
        for v in (_j(DOMAINS / lib["slug"] / "reasoning" / "structural_hole_confirmations.json") or {}).values():
            c[v.get("verdict")] += 1
    n = sum(c.values())
    return {"checked": n, "by_verdict": dict(c),
            "worth_a_look_share": round(c.get("substantive", 0) / n, 3) if n else None}


def coverage() -> dict:
    facts = (_j(PUB / "site-facts.json") or {}).get("libraries", [])
    rows = [{"library": f["slug"], "name": f.get("short_name") or f.get("name"), "papers": f["papers"],
             "full_text": f.get("full_text"), "abstract_only": f.get("abstract_only")} for f in facts]
    tot = {k: sum(r[k] or 0 for r in rows) for k in ("papers", "full_text", "abstract_only")}
    return {"libraries": rows, "total": tot}


def paper_flags() -> dict:
    rec = _j(REPO_ROOT / "data" / "retractions.json") or {}
    ev = [json.loads(l) for l in (REPO_ROOT / "data" / "corrections" / "events.jsonl").read_text().splitlines()
          if l.strip()] if (REPO_ROOT / "data" / "corrections" / "events.jsonl").exists() else []
    return {"retracted_openalex": len(rec.get("retracted", {})), "retraction_checked_on": rec.get("checked_on"),
            "crossref_events": len(ev), "crossref_by_type": dict(Counter(e["update_type"] for e in ev))}


NOT_MEASURED = [
    "Whether each extracted claim says what its paper says: no sample of claims has been checked against the "
    "papers by an independent reader.",
    "Agreement of independent experts with the site's verdicts: the benchmark is registered but not yet run.",
    "How many real open questions the site misses (recall).",
    "Study-design fields (population, design, sample size and others): defined, not yet extracted.",
    "The accuracy of briefs: none has been checked by an expert.",
]

LIMITATIONS = [
    "Libraries are small (tens to about a hundred papers each), so a paper outside a library can answer a "
    "question the site still lists as open.",
    "Many papers were read from the abstract only; abstracts state fewer limitations and open questions than "
    "full text.",
    "A language model reads the papers. It can misread, and its own confidence is never used to rank anything.",
    "Disagreements are audited by the builder, not by experts in the field.",
]


def build() -> dict:
    return {"status_line": "Not yet validated.", "validation_v1": validation(), "benchmark": benchmark(),
            "lead_churn": lead_churn(), "disagreement_audit": disagreement_audit(),
            "method_transfer_confirmations": method_transfer_confirmations(),
            "measurements": (_j(QA / "measurements.json") or {}).get("measurements", []),
            "coverage": coverage(), "paper_flags": paper_flags(),
            "not_yet_measured": NOT_MEASURED, "known_limitations": LIMITATIONS}


def main() -> int:
    out = build()
    (PUB / "accuracy.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"accuracy.json: validation {out['validation_v1']['verdict']}, {out['disagreement_audit']['audited']} "
          f"audited disagreements, churn {'yes' if out['lead_churn'] else 'not yet'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
