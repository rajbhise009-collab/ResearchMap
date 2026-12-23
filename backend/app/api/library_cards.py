"""Phase-4 scorer cards for a multi-domain library — the same scorers,
thresholds, card assembly and plain-language translation as LLM
calibration (ranking.assemble + api.language). Deterministic; reads files;
never calls an LLM.

Which scorers run is decided by what data exists, never assumed:
  - persistent limitations: always (free, code only)
  - structural holes: always; k = max(2, round(sqrt N)) (the scaling study's
    correction), top 15, each lead labelled by its saved LLM confirmation
  - orphaned future work: only if the two-stage matcher's verdicts exist
    (reasoning/fw_addressals.jsonl). Without them "unfollowed" would be
    unchecked, so the scorer is skipped and the reason is published.
  - unresolved contradictions: not here — the library's audited
    disagreement cards are produced by multi_library_export and unchanged.
  - disjoint bridging: off (as everywhere).
"""
from __future__ import annotations

import re
from pathlib import Path

from backend.app.api import language
from backend.app.api.contradiction_titles import VERDICT_WORDS
from backend.app.config import REPO_ROOT
from backend.app.provenance.labels import AI_READER

DOMAINS = REPO_ROOT / "data" / "domains"


def _slugify(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()


def scorer_plan(slug: str) -> tuple[list[str], dict[str, str]]:
    """(scorers to run, {skipped scorer: plain reason})."""
    run = ["persistent_limitations", "structural_holes"]
    skipped: dict[str, str] = {}
    addr = DOMAINS / slug / "reasoning" / "fw_addressals.jsonl"
    if addr.exists() and addr.read_text().strip():
        run.append("orphaned_future_work")
    else:
        skipped["orphaned_future_work"] = (
            "seeing whether later papers took up each paper's suggested next "
            "steps needs a paid language-model pass that did not fit this "
            "run's budget, so open questions are not listed for this library yet")
    return run, skipped


def _dedupe(cards: list[dict]) -> None:
    """Headlines unique within the library: a repeated headline gets the
    title of the paper the card is about (its first supporting paper)."""
    seen: dict[str, int] = {}
    for c in cards:
        h = c["consumer"]["headline"]
        seen[h] = seen.get(h, 0) + 1
    for c in cards:
        h = c["consumer"]["headline"]
        if seen[h] > 1:
            sp = (c.get("supporting_papers") or [{}])[0]
            c["consumer"]["headline"] = f"{h} ({(sp.get('title') or c['id'])[:80]})"


def _library_papers(slug: str) -> int:
    import json as _json
    from backend.app.config import REPO_ROOT
    return len(_json.loads((REPO_ROOT / "data" / "domains" / slug / "prelabelled.json").read_text())["entries"])


def _say_what_was_compared(d: dict, readers: list[str]) -> None:
    """The scorer counts every later paper near the topic; only the closest few were ever read against the item.
    Say how many (compared_papers) and by what. The measured precision belongs to the paid matcher alone."""
    n = d["compared_papers"] = len(readers)
    ai = any(r.startswith(AI_READER) for r in readers)
    how = (f"the {'closest was' if n == 1 else f'{n} closest were'} compared with it (by {'an AI in a build session' if ai else 'the two-stage matcher'}) and "
           "none addresses it" if n else "none has a finding close enough to its wording to be compared as a pair")
    d["explanation"] = re.sub(r"exist and none (?:of those compared )?addresses it \(two-stage matcher(; \d+ not compared yet)?\)",
                              lambda m: f"exist; {how}{m.group(1) or ''}", d["explanation"])
    d["explanation"] = d["explanation"].replace("is unaddressed by any later corpus paper",
                                                "has no later corpus paper found to address it")
    if ai or not n:
        note = "an AI compared the pairs in a build session, precision not measured" if n else "no pair was close enough to compare"
        d["explanation"] = d["explanation"].replace("the two-stage matcher's precision is limited (P≈0.64)", note)
        for cav in d["caveats"]:
            cav["detail"] = cav["detail"].replace("the two-stage matcher precision is ~0.64", note)


def scorer_cards(slug: str) -> tuple[list[dict], dict, dict[str, str]]:
    """(cards ready for the snapshot, yields per scorer, skipped scorers)."""
    from backend.app.ranking.assemble import build_evidence_cards
    from backend.app.reasoning.library_corpus import limitation_names, load_library_corpus
    from backend.app.reasoning import stable_holes
    from backend.app.reasoning.run_library_scorers import confirmations_path, uncompared_papers

    run, skipped = scorer_plan(slug)
    rc = load_library_corpus(slug)
    names = limitation_names(slug)
    broad = set(names) | set(names.values())
    cards = build_evidence_cards(
        rc, scorers=run, confirmations_path=confirmations_path(slug),
        # method-transfer leads: the library's stable registry, listed leads only
        # (a new lead is a hidden candidate until it holds in a second run)
        scorer_fns={"structural_holes": lambda corpus, **_kw: stable_holes.listed_opportunities(slug, corpus)})
    uncompared = uncompared_papers(slug, rc) if "orphaned_future_work" in run else {}
    read: dict[str, list[str]] = {}
    for a in rc.addressals:
        read.setdefault(a.future_work_id, []).append(a.detector_model or "")
    out = []
    for c in cards:
        # A method-transfer lead is shown only after the confirmation step
        # has looked at it (new leads wait for the next weekly run).
        if c.scorer == "structural_holes" and not c.confirm_status:
            continue
        d = c.model_dump(mode="json")
        d["slug"] = f"opp-{slug}-{_slugify(c.id.removeprefix('opp:'))}"
        d["library_papers"] = _library_papers(slug)
        m = uncompared.get(c.id.removeprefix("opp:orphan:")) if c.scorer == "orphaned_future_work" else None
        if m:
            d["uncompared_papers"] = m
            d["caveats"].insert(0, {"code": "newer_papers_not_compared", "label": "Newer papers not compared",
                                    "detail": f"{m} later, topically near paper(s) have not been through the matcher."})
            d["explanation"] = d["explanation"].replace(
                "is unaddressed by any later corpus paper", "is unaddressed by any later paper compared with it").replace(
                "none addresses it (two-stage matcher)",
                f"none of those compared addresses it (two-stage matcher; {m} not compared yet)")
        if c.scorer == "orphaned_future_work":
            _say_what_was_compared(d, read.get(c.id.removeprefix("opp:orphan:"), []))
        if c.scorer == "persistent_limitations" and c.id.removeprefix("opp:persist:") in broad and not any(
                v["code"] == "generic_category" for v in d["caveats"]):
            d["caveats"].append({"code": "generic_category", "label": "Generic category",
                                 "detail": "Several names for a general limit of study design are counted together here."})
        d["consumer"] = language.consumer_card(d)
        if d["consumer"].get("verdict"):
            d["verdict"] = d["consumer"]["verdict"]
        out.append(d)
    _dedupe(out)
    for d in out:
        low = d["consumer"]["headline"].lower()
        bad = [w for w in VERDICT_WORDS if re.search(rf"\b{w}\b", low)]
        if bad:
            raise ValueError(f"verdict word {bad} in headline {d['consumer']['headline']!r}")
    yields = {
        "persistent_limitations": sum(1 for d in out if d["scorer"] == "persistent_limitations"),
        "orphaned_future_work": sum(1 for d in out if d["scorer"] == "orphaned_future_work"),
        "structural_holes": sum(1 for d in out if d["scorer"] == "structural_holes"),
        "structural_holes_substantive": sum(1 for d in out if d["scorer"] == "structural_holes"
                                            and d.get("confirm_status") == "substantive"),
    }
    return out, yields, skipped


__all__ = ["scorer_cards", "scorer_plan"]
