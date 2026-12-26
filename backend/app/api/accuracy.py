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

from backend.app.api.contradiction_audit import RECHECK, layer_recheck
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
    by_lib, total, meta, less_sure = {}, Counter(), None, 0
    for lib in _libs():
        rd = DOMAINS / lib["slug"] / "reasoning"
        a = layer_recheck(_j(rd / "contradiction_audit.json") or {}, _j(rd / RECHECK))
        if not a.get("verdicts"):
            continue
        c = Counter(v.get("verdict") for v in a.get("verdicts") or [])
        by_lib[lib["slug"]] = dict(c)
        total.update(c)
        less_sure += sum(v.get("second_read") == "less_sure" for v in a.get("verdicts") or [])
        meta = meta or {"basis": a.get("basis"), "not_expert_review": a.get("not_expert_review")}
    n = sum(total.values())
    return {"audited": n, "by_verdict": dict(total), "by_library": by_lib, "less_sure": less_sure,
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


def brief_costs() -> list[dict]:
    """True cost of each brief made so far, from the spend ledger (entries
    tagged category brief, by brief id) and its recorded projection
    (data/spend_projections.jsonl). Model fees only; INR."""
    import datetime as dt
    led = _j(REPO_ROOT / "data" / "spend_ledger.json") or {}
    by: dict[str, list[dict]] = {}
    for e in led.get("entries", []):
        if e.get("category") == "brief" and e.get("brief_id"):
            by.setdefault(e["brief_id"], []).append(e)
    proj: dict[str, dict] = {}
    pp = REPO_ROOT / "data" / "spend_projections.jsonl"
    for line in (pp.read_text().splitlines() if pp.exists() else []):
        if line.strip():
            r = json.loads(line)
            if str(r.get("stage", "")).startswith("brief_extract_"):
                proj[r["stage"].removeprefix("brief_extract_")] = r
    out = []
    for bid, es in sorted(by.items(), key=lambda kv: min(e["ts"] for e in kv[1])):
        spent = sum(float(e["cost_inr"]) for e in es)
        pr = proj.get(bid) or {}
        out.append({"brief": bid, "made_on": dt.datetime.fromtimestamp(min(e["ts"] for e in es), dt.timezone(
                        dt.timedelta(hours=5, minutes=30))).date().isoformat(),
                    "papers_read": len(es), "projected_inr": pr.get("projected_inr"),
                    "padded_inr": pr.get("padded_inr"), "actual_inr": round(spent, 2),
                    "per_paper_inr": round(spent / len(es), 2),
                    "mode": "batch" if all(e.get("batch") for e in es) else "mixed"})
    return out


def studydesign_coverage() -> dict:
    root = REPO_ROOT / "data" / "studydesign"
    libs = {d.name: len(list(d.glob("W*.json"))) for d in sorted(root.iterdir()) if d.is_dir()} if root.exists() else {}
    return {k: v for k, v in libs.items() if v}


def not_measured() -> list[str]:
    sd = studydesign_coverage()
    sd_line = (f"Whether the study-design fields (population, design, sample size and others) are right: extracted for "
               f"{sum(sd.values())} papers in {len(sd)} libraries, each quote checked by code against the paper text, "
               "but no sample has been checked by an independent reader."
               if sd else "Study-design fields (population, design, sample size and others): defined, not yet extracted.")
    return [
        "Whether each extracted claim says what its paper says: no sample of claims has been checked against the "
        "papers by an independent reader.",
        "Agreement of independent experts with the site's verdicts: the benchmark is registered but not yet run.",
        "How many real open questions the site misses (recall).",
        sd_line,
        "The accuracy of briefs: none has been checked by an expert.",
    ]


NOT_MEASURED = not_measured()

def library_sizes() -> str:
    """"113 to 737": the smallest and largest library today, from the data (a fixed phrase went out of date)."""
    n = sorted(r["papers"] for r in coverage()["libraries"])
    return f"{n[0]} to {n[-1]}" if n and n[0] != n[-1] else str(n[0] if n else 0)


LIMITATIONS = [
    "Many papers were read from the abstract only; abstracts state fewer limitations and open questions than "
    "full text.",
    "A language model reads the papers. It can misread, and its own confidence is never used to rank anything.",
    "Disagreements were audited by AI during the build (Claude, in a build session), not by a person or an expert in the field.",
    "From December 2026, new papers are read by Claude Haiku 5.5, chosen for cost (about ₹828 instead of ₹11,653 for "
    "5,000 papers). In a pre-registered test it did not match the model used before (Gemini 3.6 Flash): it missed 3 "
    "of 7 bars, with more errors on population, sample size, follow-up and exposure, more numbers not found in the "
    "paper, and more misuse of \"not reported\". Code therefore checks every value against the paper text; a value "
    "it cannot find there is withheld and shown as \"not verified\".",
]


def build() -> dict:
    return {"status_line": "Not yet validated.", "validation_v1": validation(), "benchmark": benchmark(),
            "lead_churn": lead_churn(), "disagreement_audit": disagreement_audit(),
            "method_transfer_confirmations": method_transfer_confirmations(),
            "measurements": (_j(QA / "measurements.json") or {}).get("measurements", []),
            "coverage": coverage(), "paper_flags": paper_flags(),
            "brief_costs": brief_costs(),
            "not_yet_measured": not_measured(), "known_limitations": [
                f"Libraries are small ({library_sizes()} papers each), so a paper outside a library can answer a "
                "question the site still lists as open.", *LIMITATIONS]}


def main() -> int:
    out = build()
    (PUB / "accuracy.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"accuracy.json: validation {out['validation_v1']['verdict']}, {out['disagreement_audit']['audited']} "
          f"audited disagreements, churn {'yes' if out['lead_churn'] else 'not yet'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
