"""Multi-library snapshot exporter.

Extends the LLM-cal-only exporter (backend/app/api/export.py) to produce
per-library subdirectories under `frontend/public/data/library/<slug>/`
plus a top-level `libraries.json` manifest the frontend uses for the
selector.

For each library:
  - meta.json, papers.json, opportunities.json, stats.json,
    search-index.json, language.json, plus per-paper and per-opportunity
    directories.

The LLM-cal library keeps writing to the ROOT `frontend/public/data/`
too, for backward compatibility with any deployed URL that already
points there — the multi-library selector treats it as the default.

Usage:
    python -m backend.app.api.multi_library_export
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from backend.app.api import export as llm_cal_export  # noqa: E402


DEFAULT_ROOT = REPO_ROOT / "frontend" / "public" / "data"


def _site_dir(lib_dir) -> str:
    """The directory's URL path under frontend/public ("/data/library/<slug>")."""
    from pathlib import Path
    parts = Path(lib_dir).resolve().parts
    return "/" + "/".join(parts[parts.index("public") + 1:]) if "public" in parts else ""


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


# ---- Library manifests ---------------------------------------------------
# The one place that lists all three libraries. If a fourth is added, the
# manifest grows here and the frontend selector picks it up automatically.

# what a pair checked a second time was read against (contradiction_recheck.json), in the reader's words
AGAINST = {"full text": "AI-checked against the full text of both papers", "abstracts": "AI-checked against the abstracts",
           "full text of one paper": "AI-checked against the full text of one paper and the abstract of the other"}


def _doubt_for(slug: str, a_pid: str | None, b_pid: str | None, verdict: str) -> str | None:
    p = REPO_ROOT / "data" / "domains" / slug / "reasoning" / "audit_doubts.json"
    if not p.exists():
        return None
    for it in json.loads(p.read_text())["items"]:
        if ({it.get("a_paper_id"), it.get("b_paper_id")} == {a_pid, b_pid}
                and it.get("verdict") == verdict):
            return it["text"]
    return None


def _audit_doubts(slug: str) -> list[str]:
    p = REPO_ROOT / "data" / "domains" / slug / "reasoning" / "audit_doubts.json"
    if not p.exists():
        return []
    from backend.app.api.contradiction_audit import load_current
    rows = load_current(slug).get("verdicts", [])
    out = []
    for it in json.loads(p.read_text())["items"]:
        now = rows[it["audit_pair"] - 1] if it.get("audit_pair") else None
        if now and now["verdict"] != it["verdict"]:      # a doubt that a later check settled says so
            out.append(f"{it['text'].split(' The verdict is unchanged')[0]} It was read again on {now['rechecked']} and "
                       f"set aside: {now['reason']}")
        else:
            out.append(it["text"])
    return out


def _prelabel_count(slug: str) -> int:
    """Paper count from the library's corpus file (a merge changes it)."""
    f = REPO_ROOT / "data" / "domains" / slug / "prelabelled.json"
    return len(json.loads(f.read_text())["entries"])


def _manifest(lib: dict) -> dict:
    """One library's entry in libraries.json, from data/library_registry.json."""
    keys = ("slug", "name", "short_name", "blurb", "is_default", "not_advice_note", "health_adjacent")
    m = {k: lib[k] for k in keys}
    m["n_papers"] = 113 if lib["slug"] == "llm-calibration" else _prelabel_count(lib["slug"])
    return m


def libraries() -> list[dict]:
    from backend.app.api import registry
    return [_manifest(l) for l in registry.built()]


# ---- Per-library snapshot writer -----------------------------------------

def write_llm_calibration_snapshot(out_root: Path) -> dict:
    """Reuse the existing LLM-cal exporter into a per-library subdir.
    Also keeps the root snapshot up-to-date so the current frontend keeps
    working during the multi-library transition."""
    # 1. Existing root path (unchanged behaviour)
    llm_cal_export.export(out_root)
    # 2. Per-library copy
    lib_dir = out_root / "library" / "llm-calibration"
    llm_cal_export.export(lib_dir)
    # Its "Changed since" list too (the library page asks every library for
    # one; this library does not grow, so it is normally empty).
    from backend.app.api import retirement
    ch = json.dumps(retirement.changes("llm-calibration", retirement.load("llm-calibration")))
    for d in (out_root, lib_dir):
        (d / "changes.json").write_text(ch)
    return {"slug": "llm-calibration", "root_and_library_dir": True}


def _disagreement_caveats(paper_ids: list, entries: list[dict], opp_id: str) -> list[dict]:
    """Caveats for a disagreement card through the SAME rules as every other
    card type (backend/app/ranking/assemble.py `_caveats`): e.g. a pair that
    rests on a summary-only paper carries `mixed_fidelity`. Was a hard-coded
    empty list, so disagreements never carried a caveat."""
    from types import SimpleNamespace
    from backend.app.ranking.assemble import _caveats
    from backend.app.ranking.schema import SupportingPaper
    by_pid = {f"openalex:{e['wid']}": e for e in entries}
    supporting = []
    for pid in paper_ids:
        e = by_pid.get(pid or "")
        if e is None:
            continue
        full = e.get("input_source") == "fulltext"
        supporting.append(SupportingPaper(
            paper_id=pid, title=e.get("title"), year=e.get("year"),
            input_source="fulltext" if full else "abstract", abstract_only=not full,
            domain_centrality=e.get("domain_centrality") or "core"))
    opp = SimpleNamespace(id=opp_id, component_scores={})
    return [cv.model_dump(mode="json")
            for cv in _caveats("unresolved_contradictions", opp, supporting, None, len(entries))]


def write_multi_domain_snapshot(slug: str, out_root: Path, registry_root: Path | None = None) -> dict:
    """Write a domain's snapshot under out_root/library/<slug>/. Reads
    from data/domains/<slug>/ prelabel + extractions + reasoning.

    Emits the same file set as the LLM-cal snapshot so the frontend can
    read from any library with one code path:
      meta.json, papers.json, stats.json, search-index.json,
      language.json, findings.json, relationships.json, opportunities.json
      + paper/{wid}.json per paper (with extraction embedded)
      + opportunity/{slug}.json per confirmed contradiction (as a
        contradiction-typed gap card).
    """
    from backend.app.corpus.multi_domain import _prelabel_path
    from backend.app.corpus.multi_domain_reason import (
        DOMAINS,   # aliased to accept full or short slug
        assertion_strength_distribution,
        gap_type_counts,
        load_extractions,
    )
    from backend.app.api import language as lang_mod

    if slug not in DOMAINS:
        raise KeyError(slug)

    lib_dir = out_root / "library" / slug
    lib_dir.mkdir(parents=True, exist_ok=True)

    prelabel = json.loads(_prelabel_path(DOMAINS[slug]).read_text())
    entries = prelabel["entries"]
    exts = load_extractions(slug)
    ext_by_pid = {e.paper_id: e for e in exts}

    # meta.json
    (lib_dir / "meta.json").write_text(json.dumps({
        "slug": slug,
        "schema_version": "1.0.0",
        "n_papers": len(entries),
    }, indent=2))

    # papers.json (summary list). Authors and open-access status come from OpenAlex via the committed
    # store (backend/app/corpus/paper_meta.py); the excerpt is the opening of the stored abstract.
    from backend.app.corpus import paper_meta
    meta_store = paper_meta.load()
    meta = {e["wid"]: paper_meta.for_paper(e["wid"], slug, meta_store) for e in entries}
    papers = [
        {
            "paper_id": e.get("openalex_id") or f"openalex:{e['wid']}",
            "wid": e["wid"],
            "title": e.get("title"),
            "year": e.get("year"),
            "doi": e.get("doi"),
            "venue": e.get("venue"),
            "domain_centrality": e.get("domain_centrality"),
            "input_source": e.get("input_source"),
            "abstract_only": e.get("input_source") != "fulltext",
            **paper_meta.summary(meta[e["wid"]]),
            "excerpt": paper_meta.excerpt(lang_mod.public_abstract(e.get("abstract"))),
        }
        for e in entries
    ]
    (lib_dir / "papers.json").write_text(json.dumps(
        {"total": len(papers), "items": papers}, separators=(",", ":")))

    # per-paper detail: paper/{wid}.json with full extraction embedded
    paper_dir = lib_dir / "paper"
    paper_dir.mkdir(exist_ok=True)
    _keep = {f"{e['wid']}.json" for e in entries}
    from backend.app.quality.gate import withheld_for
    _withheld = withheld_for(REPO_ROOT / "data" / "domains" / slug / "withheld.jsonl")
    for e in entries:
        pid = f"openalex:{e['wid']}"
        ext = ext_by_pid.get(pid)
        detail = {
            "paper_id": pid, "wid": e["wid"],
            "title": e.get("title"), "year": e.get("year"),
            "doi": e.get("doi"), "venue": e.get("venue"),
            "domain_centrality": e.get("domain_centrality"),
            "input_source": e.get("input_source"),
            "abstract_only": e.get("input_source") != "fulltext",
            "abstract": lang_mod.public_abstract(e.get("abstract")),
            **meta[e["wid"]],
            # Population, design, exposure, outcomes... from the study-design pass, when it ran on this paper.
            "study_design": paper_meta.study_design(slug, e["wid"]),
            # Records merged into this one (docs/merge-policy.md provenance).
            "merged_from": e.get("merged_from", []),
            # values the validation gate withheld (docs/decisions.md 2026-12-20): shown as "not verified"
            "not_verified": _withheld.get(pid, []),
            "claims": [c.model_dump() for c in (ext.claims or [])] if ext else [],
            "limitations": [l.model_dump() for l in (ext.limitations or [])] if ext else [],
            "future_work": [f.model_dump() for f in (ext.future_work or [])] if ext else [],
            "methodologies": [m.model_dump() for m in (ext.methodologies or [])] if ext else [],
            "cites": [], "cited_by": [],
            "consumer": lang_mod.consumer_paper({
                "abstract_only": e.get("input_source") != "fulltext",
            }),
        }
        (paper_dir / f"{e['wid']}.json").write_text(json.dumps(detail))

    # opportunities.json + per-opportunity detail with per-pair audit
    # verdicts attached. Genuine ones headline; artifact + duplicate go
    # in the "set aside" section on the UI. Never hidden.
    from backend.app.api.contradiction_audit import (
        attach_verdicts, audit_summary,
    )
    from backend.app.api.cites_both import load_cites_both, _wid as _oawid
    cites_both = load_cites_both(slug) or {"records": []}
    # Build a lookup keyed by canonical (a_wid, b_wid) sorted pair for
    # attaching cites-both to each contradiction card.
    cb_by_pair = {}
    for rec in cites_both.get("records", []):
        key = tuple(sorted([_oawid(rec["a_paper_id"]),
                             _oawid(rec["b_paper_id"])]))
        cb_by_pair[key] = rec
    contra_path = REPO_ROOT / "data" / "domains" / slug / "reasoning" / "contradictions.json"
    contradictions = []
    if contra_path.exists():
        contradictions = json.loads(contra_path.read_text()).get("items", [])
    audited_contradictions = attach_verdicts(slug, contradictions)
    audit_counts = audit_summary(slug, contradictions)

    from backend.app.api.contradiction_titles import (
        make_title, make_verdict_label, make_set_aside_title, dedupe_titles_both,
    )

    _verdict_strength = {
        "genuine": "Worth a look",
        "artifact": "Unverified lead",
        "duplicate": "Unverified lead",
        "unaudited": "Unverified lead",
    }

    # Pre-derive per-pair titles so collisions are resolved before any
    # downstream consumer sees them. The distinguisher is the first clause
    # of the audit `reason` — only appended when a title would otherwise
    # collide (never a number).
    pre_titled = []
    for c in audited_contradictions:
        verdict = c["audit"]["verdict"]
        topic = c["audit"].get("topic") or None
        a_text = c.get("a_text", "")
        b_text = c.get("b_text", "")
        if verdict in ("artifact", "duplicate"):
            # a pair that has its own written question keeps it, after the words that say how it was judged
            base = ((f"Possible disagreement (less sure): {c['display_title']}" if c["audit"].get("less_sure") else f"Set aside: {c['display_title']}")
                    if c.get("display_title") else make_set_aside_title(verdict, topic, a_text, b_text, c["audit"].get("less_sure", False)))
        else:
            base = c.get("display_title") or make_title(topic, a_text, b_text)
        # The whole first sentence of the reason; dedupe_titles_both cuts it
        # at a word boundary for the short title and keeps it whole for
        # `title_full` (shown on hover and on the record page).
        pre_titled.append((base, c["audit"].get("reason") or ""))
    resolved_pairs = dedupe_titles_both(pre_titled)
    resolved_titles = [short for short, _ in resolved_pairs]

    opp_dir = lib_dir / "opportunity"
    opp_dir.mkdir(exist_ok=True)
    opportunity_summaries = []
    for i, (c, (headline, headline_full)) in enumerate(
            zip(audited_contradictions, resolved_pairs), 1):
        opp_slug = (f"opp-contra-{slug}-{i:02d}-"
                    f"{_slug(c['a_paper_id'])}-{_slug(c['b_paper_id'])}")[:120]
        verdict = c["audit"]["verdict"]
        pair_key = tuple(sorted([_oawid(c.get("a_paper_id", "")),
                                    _oawid(c.get("b_paper_id", ""))]))
        cites_both_rec = cb_by_pair.get(pair_key)
        raw_caveats = _disagreement_caveats(
            [c.get("a_paper_id"), c.get("b_paper_id")], entries, opp_slug)
        card = {
            "id": opp_slug, "slug": opp_slug, "rank": i,
            "gap_type": "disagreement",
            "scorer": "unresolved_contradictions",
            "caveats": raw_caveats,
            "title": headline,
            # only when the short title was cut: the whole title
            **({"title_full": headline_full} if headline_full != headline else {}),
            "similarity": c.get("similarity"),
            "explanation": c.get("explanation"),
            "a_paper_id": c.get("a_paper_id"), "b_paper_id": c.get("b_paper_id"),
            "a_text": c.get("a_text"), "b_text": c.get("b_text"),
            "supporting_papers": [
                {"paper_id": c.get("a_paper_id"),
                 "title": next((e.get("title") for e in entries
                                if f"openalex:{e['wid']}" == c.get("a_paper_id")), None)},
                {"paper_id": c.get("b_paper_id"),
                 "title": next((e.get("title") for e in entries
                                if f"openalex:{e['wid']}" == c.get("b_paper_id")), None)},
            ],
            "supporting_paper_ids": [c.get("a_paper_id"), c.get("b_paper_id")],
            "confidence_tier": "medium" if verdict == "genuine" else "low",
            "confirm_status": None,
            "audit": c["audit"],  # verdict + reason + basis + date
            "cites_both": ({"query_date": cites_both.get("query_date"),
                             "total": cites_both_rec["total_cites_both"],
                             "top": cites_both_rec["top"]}
                            if cites_both_rec else None),
            "consumer": {
                "headline": headline,
                **({"headline_full": headline_full} if headline_full != headline else {}),
                **({"title_by": "ai"} if c.get("display_title") and headline.endswith(c["display_title"]) else {}),
                "kind": "A disagreement between papers",
                "kind_id": "disagreement",
                "strength": _verdict_strength.get(verdict, "Unverified lead"),
                "why": c.get("explanation", "")[:400],
                "verdict": verdict,
                "verdict_label": make_verdict_label(verdict, c["audit"].get("less_sure", False)),
                "verdict_reason": c["audit"].get("recheck_reason") or c["audit"].get("reason", ""),
                "verdict_basis": (AGAINST.get(c["audit"].get("checked_against")) or c["audit"].get("basis", "")),
                "verdict_topic": c["audit"].get("topic", ""),
                # Our own published doubt about this verdict, if any
                # (reasoning/audit_doubts.json); the verdict is unchanged.
                "verdict_doubt": _doubt_for(slug, c.get("a_paper_id"), c.get("b_paper_id"), verdict),
                # Same rules and wording as every other card type
                # (ranking/assemble.py _caveats -> language.caveats_for).
                "caveats": lang_mod.caveats_for({
                    "scorer": "unresolved_contradictions", "caveats": raw_caveats,
                    "library_papers": len(entries)}),
                "paper_count": 2,
            },
        }
        (opp_dir / f"{opp_slug}.json").write_text(json.dumps(card))
        opportunity_summaries.append({
            "id": opp_slug, "slug": opp_slug, "rank": i,
            "gap_type": "disagreement", "consumer": card["consumer"],
            "verdict": verdict,
            **({"claims": [c.get("a_text"), c.get("b_text")]} if verdict == "artifact" else {}),
            **({"less_sure": True} if c["audit"].get("less_sure") else {}),
        })
    # Phase-4 scorer cards (persistent limitations, structural holes and,
    # where the matcher ran, orphaned future work) — same scorers and
    # translation as LLM calibration (backend/app/api/library_cards.py).
    from backend.app.api.library_cards import scorer_cards
    extra_cards, extra_yields, skipped_scorers = scorer_cards(slug)
    for j, card in enumerate(extra_cards, len(opportunity_summaries) + 1):
        (opp_dir / f"{card['slug']}.json").write_text(json.dumps(card))
        opportunity_summaries.append({
            "id": card["slug"], "slug": card["slug"], "rank": j,
            "gap_type": card["gap_type"], "consumer": card["consumer"],
            **({"verdict": card["verdict"]} if card.get("verdict") else {}),
        })
    # Next steps partly taken up, or with too few later papers to judge: listed on /gaps/, never counted.
    from backend.app.api.clues import next_step_clues
    from backend.app.reasoning.library_corpus import load_library_corpus
    clues = next_step_clues(load_library_corpus(slug))
    (lib_dir / "clues.json").write_text(json.dumps(clues))
    (lib_dir / "opportunities.json").write_text(json.dumps({
        "schema_version": "1.0.0",
        "total": len(opportunity_summaries),
        "clues": {k: len(clues[k]) for k in ("partly", "too_few")},
        "audit": audit_counts,
        "items": opportunity_summaries,
    }))

    # stats.json — with EXTRACTION COVERAGE plainly stated so the UI
    # can render "Claims read from N of M papers" instead of the raw
    # "M papers" number that hides partial extraction. Two separate
    # lines so the UI never has to parse them apart:
    # - coverage_note: ALWAYS shown; the plain "N of M read" + "we
    #   stopped reading to stay within budget" sentence when partial.
    # - zero_note:    ONLY shown on libraries whose confirmed-
    #   contradictions count is 0 (so Diet, which has 5 confirmed,
    #   never sees it). Phrases "zero" as a floor — unread papers
    #   could hold disagreements — not a ceiling, which was backwards.
    n_full = sum(1 for e in entries if e.get("input_source") == "fulltext")
    n_extracted = len(exts)
    n_missing = len(entries) - n_extracted
    coverage_note = (
        f"Claims read from {n_extracted} of {len(entries)} papers."
        + (f" We stopped reading to stay within budget, so the remaining "
           f"{n_missing} papers are not reflected in these results."
           if n_missing > 0 else "")
    )
    # What the disagreement check has actually covered, from
    # reasoning/coverage.json (written by the classifier run). Absent file
    # => we cannot say, so we say nothing rather than imply completeness.
    cov_path = REPO_ROOT / "data" / "domains" / slug / "reasoning" / "coverage.json"
    cov = json.loads(cov_path.read_text()) if cov_path.exists() else None
    check_note = None
    check_block = None
    if cov:
        pending = int(cov.get("papers_with_pending_pairs", 0))
        covered = n_extracted - pending
        check_block = {k: cov.get(k) for k in (
            "shortlist_pairs", "classified_pairs", "unclassified_pairs",
            "papers_with_pending_pairs", "complete", "date", "shortlist_settings")}
        check_block["papers_covered"] = covered
        if cov.get("complete"):
            check_note = ("The disagreement check compared every pair of closely "
                          "similar claims from different papers.")
        else:
            check_note = (f"The disagreement check has covered {covered} of the "
                          f"{n_extracted} papers read. Claim pairs involving the "
                          f"other {pending} are still pending "
                          f"({cov['unclassified_pairs']} pairs not yet checked).")
    incomplete_check = bool(cov) and not cov.get("complete")
    zero_note = (
        ("Zero here means none were found among the claim pairs checked so "
         "far. It does not mean none exist." if incomplete_check else
         "Zero here means none were found among the papers read. "
         "It does not mean none exist.")
        if audit_counts["confirmed"] == 0 else None
    )
    strength = assertion_strength_distribution(exts) if exts else {}
    gap = gap_type_counts(exts) if exts else {}


    (lib_dir / "stats.json").write_text(json.dumps({
        "papers": len(entries), "full_text": n_full,
        "abstract_only": len(entries) - n_full,
        "n_extractions": n_extracted,
        "extraction_coverage_note": coverage_note,
        "zero_finding_note": zero_note,
        "disagreement_check_note": check_note,
        # Plain-language doubts about our own audit (never a verdict change):
        # backend/app/corpus/audit_doubts.py -> reasoning/audit_doubts.json.
        "audit_doubts": _audit_doubts(slug),
        "disagreement_check": check_block,
        "extraction_coverage_share": (n_extracted / len(entries)) if entries else 0.0,
        "assertion_strength": strength,
        "gap_type_counts": gap,
        "n_confirmed_contradictions": audit_counts["confirmed"],
        "raw_flagged_contradictions": audit_counts["raw_flagged"],
        "contradiction_audit": audit_counts,
        "scorer_yields": {
            "unresolved_contradictions": audit_counts["confirmed"],
            **extra_yields,
        },
        "scorers_skipped": skipped_scorers,
        "core": sum(1 for e in entries if e.get("domain_centrality") == "core"),
        "peripheral": sum(1 for e in entries
                           if e.get("domain_centrality") == "peripheral"),
        "manifest_hash": None,
        "relationships": len(contradictions),
        "note": (f"Multi-domain library — claims extracted from {n_extracted} "
                 f"of {len(entries)} papers. Scorers run: disagreement check "
                 "(audited by AI during the build), " + ", ".join(
                     k.replace("_", " ") for k, v in extra_yields.items()
                     if k != "structural_holes_substantive")
                 + (". Skipped: " + ", ".join(k.replace("_", " ") for k in skipped_scorers)
                    if skipped_scorers else "") + "."),
    }, indent=2))

    # search-index.json — same shape as the LLM-cal library uses. The
    # frontend's `search()` reads `doc.terms` as a {token→weight} dict
    # and reads `doc.type`/`ref`/`title`/`kind`/`strength`; the earlier
    # Retire, never remove (backend/app/api/retirement.py): a paper or a
    # result that left the library keeps its page, with a dated status line,
    # outside every list and count; changes.json is its "Changed since" list.
    from backend.app.api import retirement
    _keep_opp = {f"{o['slug']}.json" for o in opportunity_summaries}
    _reg = retirement.load(slug)
    retirement.retire_dir(slug, paper_dir, _keep, "paper", reg=_reg)
    retirement.retire_dir(slug, opp_dir, _keep_opp, "result", reg=_reg, library_papers=len(entries))
    retirement.save(slug, _reg, registry_root)   # a test passes its own folder, so the repository's record is left alone
    (lib_dir / "changes.json").write_text(json.dumps(retirement.changes(slug, _reg)))
    # Retraction flags (data/retractions.json, OpenAlex is_retracted): on the
    # flagged papers and every result built on them; nothing on the others.
    from backend.app.corpus import retractions
    retractions.annotate_dir(lib_dir)
    # per-library builder wrote `wid` and a sorted-list `terms`, which
    # Quick Search silently matched zero hits against. Build the real
    # shape by reusing `search_index.build_index` over the opportunity
    # cards + paper detail records this library just produced.
    from backend.app.api.search_index import build_index as _build_real_idx
    _opp_cards_for_idx = []
    for _summary in opportunity_summaries:
        _p = (opp_dir / f"{_summary['slug']}.json")
        _opp_cards_for_idx.append(json.loads(_p.read_text()))
    _paper_details_for_idx = []
    for _e in entries:
        _p = (paper_dir / f"{_e['wid']}.json")
        if _p.exists():
            _paper_details_for_idx.append(json.loads(_p.read_text()))
    idx = _build_real_idx(_opp_cards_for_idx, _paper_details_for_idx)
    from backend.app.api.search_index import write_index
    write_index(lib_dir, idx, site_dir=_site_dir(lib_dir))

    # language.json — copy the shared translation layer so the frontend
    # loads the same shape from any library.
    (lib_dir / "language.json").write_text(json.dumps(lang_mod.language_pack()))

    # findings.json — reuse the shared findings docs (multi-domain, etc.)
    from backend.app.api import data as data_mod
    (lib_dir / "findings.json").write_text(json.dumps({
        "items": data_mod.findings(),
    }))

    # relationships.json is not deployed: no page reads it, and the claim
    # relationships stay in the repo (data/), not on the public site
    # (backend/tests/api/test_public_surface.py). Remove any old copy.
    (lib_dir / "relationships.json").unlink(missing_ok=True)

    return {"slug": slug, "n_papers": len(entries),
            "n_extractions": len(exts),
            "n_paper_files": len(entries),
            "n_opportunity_files": len(opportunity_summaries)}


# ---- Cross-library router ------------------------------------------------


def libraries_manifest() -> dict:
    """Top-level `libraries.json`. The frontend uses this both to
    populate the selector and to know where to fetch each library's
    snapshot files."""
    libs = libraries()
    return {
        "libraries": [
            {**m, "snapshot_path":
                (f"/data/library/{m['slug']}"
                 if not m.get("is_default") else "/data")}
            for m in libs
        ],
        "default_slug": next(
            (m["slug"] for m in libs if m.get("is_default")),
            libs[0]["slug"],
        ),
    }


def main() -> int:
    out_root = DEFAULT_ROOT.resolve()   # absolute, so export.py's
                                          # relative_to(REPO_ROOT) print
                                          # in the LLM-cal reuse works.
    out_root.mkdir(parents=True, exist_ok=True)

    print("→ llm-calibration snapshot (root + library subdir)")
    r0 = write_llm_calibration_snapshot(out_root)
    print(f"  {json.dumps(r0)}")

    from backend.app.api import registry
    for slug in [l["slug"] for l in registry.built() if l["slug"] != "llm-calibration"]:
        print(f"→ {slug} snapshot")
        r = write_multi_domain_snapshot(slug, out_root)
        print(f"  {json.dumps(r)}")

    manifest = libraries_manifest()
    (out_root / "libraries.json").write_text(json.dumps(manifest, indent=2))
    print(f"→ libraries.json written ({len(manifest['libraries'])} libraries)")
    from backend.app.api import site_facts
    site_facts.build()
    print("→ site-facts.json written")
    from backend.app.api import briefs, matrix
    for slug_, n_p, n_f, n_c in matrix.write_all(out_root):
        print(f"→ {slug_} matrix: {n_p} papers x {n_f} findings, {n_c} cells")
    if out_root == DEFAULT_ROOT.resolve():
        for b in briefs.write():
            print(f"→ brief {b['slug']}: {len(b['results'])} results, {len(b['papers'])} papers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
