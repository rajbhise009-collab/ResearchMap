"""Bulk grow, stage 2: the paid disagreement check on the pairs bulk_grow found (never triggered by extraction).

  python tools/grow/bulk_pairs.py --libraries all --dry-run                 # free: pairs, tokens, cost per provider
  python tools/grow/bulk_pairs.py --libraries all --provider gemini --cap 500 --pay

Input: data/domains/<slug>/grow/bulk_pairs_pending.json (topic-blocked new-vs-existing pairs). Same pair prompt
(PAIR_PROMPT_MULTI), same verdict log (verdicts.jsonl) and same skip-if-already-paid rule as the library's
existing disagreement check. Re-running resumes; a batch is submitted and billed once. New disagreements stay
"Flagged by the system, not yet checked" in labels until audited; publishing queues them as Pending review.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

FX, PAD = 84.0, 1.5
HAIKU_OUT_PER_PAIR = 105 * 2        # measured: test-1 set C mean output per pair (x2 for thinking variance)


def pending(slug: str) -> list[dict]:
    from backend.app.grow import core
    p = core.grow_dir(slug) / "bulk_pairs_pending.json"
    return json.loads(p.read_text())["pairs"] if p.exists() else []


def todo(slug: str, pairs: list[dict]) -> list[dict]:
    from backend.app.corpus.multi_domain_reason import _pair_key, load_classified_keys
    done = load_classified_keys(slug)
    return [p for p in pairs if _pair_key(p["from"], p["to"]) not in done]


def prompts_for(slug: str, pairs: list[dict]) -> tuple[dict[str, str], dict[str, dict]]:
    from backend.app.corpus.multi_domain_reason import DOMAINS, PAIR_PROMPT_MULTI
    name = DOMAINS[slug].name
    prompts, base = {}, {}
    for p in pairs:
        k = f"{p['from']}||{p['to']}"
        prompts[k] = PAIR_PROMPT_MULTI.format(domain_name=name, a_paper_id=p["a_paper_id"], a_text=p["a_text"],
                                              b_paper_id=p["b_paper_id"], b_text=p["b_text"])
        base[k] = {"from_claim_id": p["from"], "to_claim_id": p["to"], "similarity": None,
                   "shared_terms": p.get("shared_terms"), "a_paper_id": p["a_paper_id"], "a_text": p["a_text"],
                   "b_paper_id": p["b_paper_id"], "b_text": p["b_text"], "source": "bulk_grow"}
    return prompts, base


def project(prompts: dict[str, str]) -> dict:
    from backend.app.extraction import anthropic_money as M
    from backend.app.extraction import pricing as P
    from backend.app.extraction.rate_limiter import estimate_tokens
    toks = [estimate_tokens(t) for t in prompts.values()]
    cfg = M.config()
    h = sum(M.request_cost_usd(t, HAIKU_OUT_PER_PAIR, cfg) for t in toks)
    g = sum(P.cost(t, P.OUT_TOKENS_PAIR, batch=True) for t in toks)
    return {"pairs": len(toks), "in_tokens": sum(toks), "haiku_usd": h * PAD, "gemini_usd": g * PAD}


def append_results(slug: str, raw: dict[str, str], base: dict[str, dict]) -> dict:
    """Same record format and verdict files as classify_pairs_batch."""
    import time
    from collections import Counter

    from backend.app.corpus.multi_domain_reason import _VERDICT_FILES, _append_verdict, materialize_verdicts
    stats = Counter()
    for k, text in raw.items():
        rec = {**base[k], "ts": time.time()}
        try:
            data = json.loads(text)
            rel = str(data.get("relationship", "")).lower()
            rel = rel if rel in _VERDICT_FILES else "none"
            _append_verdict(slug, {**rec, "relationship": rel, "explanation": str(data.get("explanation", ""))[:400]})
            stats[rel] += 1
        except (json.JSONDecodeError, AttributeError):
            _append_verdict(slug, {**rec, "relationship": "fail", "reason": "json_decode", "detail": text[:200]})
            stats["fail"] += 1
    return {"stats": dict(stats), "file_counts": materialize_verdicts(slug)}


PAIR_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["explanation", "relationship"],
               "properties": {"relationship": {"type": "string", "enum": ["contradicts", "supports", "none"]},
                              "explanation": {"type": "string"}}}


def failed_pairs(slug: str) -> list[dict]:
    """Bulk pairs whose request came back unreadable and that no later check answered, in pair-file form."""
    from backend.app.corpus.multi_domain_reason import _pair_key, _verdict_log_path
    p = _verdict_log_path(slug)
    last: dict[tuple, dict] = {}
    for line in p.read_text().splitlines() if p.exists() else []:
        r = json.loads(line) if line.strip() else {}
        if r.get("source") == "bulk_grow":
            k = _pair_key(r["from_claim_id"], r["to_claim_id"])
            if last.get(k, {"relationship": "fail"})["relationship"] == "fail":
                last[k] = r
    return [{"from": r["from_claim_id"], "to": r["to_claim_id"], "shared_terms": r.get("shared_terms"),
             **{f: r[f] for f in ("a_paper_id", "a_text", "b_paper_id", "b_text")}}
            for r in last.values() if r["relationship"] == "fail"]


def run_haiku(slug: str, prompts: dict[str, str], base: dict[str, dict], state: Path, schema: dict | None = None) -> dict:
    """Submit once, bill once (Anthropic ledger), append verdicts."""
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    st = json.loads(state.read_text()) if state.exists() else {}
    bc = A.AnthropicBatchClient(schema=schema) if schema else A.AnthropicBatchClient()
    if not st.get("batch_id"):
        st = {"batch_id": bc.submit(prompts, display_name=f"researchmap-bulk-pairs-{slug}"), "keys": sorted(prompts),
              "recorded": False}
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps(st))
    job = bc.poll(st["batch_id"])
    if not job.done:
        return {"slug": slug, "status": "batch running (re-run to collect)"}
    back = {A._custom_id(k): k for k in st["keys"]}
    res = bc.results_with_usage(job, key_of=lambda c: back.get(c, c))
    if not st["recorded"]:
        st["billed_usd"] = M.record_batch(res, stage=f"bulk_pairs_{slug}", model=A.cache_model_id())
        st["recorded"] = True
        state.write_text(json.dumps(st))
    out = append_results(slug, {k: v[0] for k, v in res.items()}, base)
    state.unlink()
    return {"slug": slug, "status": "collected", "billed_usd": st["billed_usd"], **out}


def run_gemini(slug: str, pairs: list[dict]) -> dict:
    """The library's existing batch disagreement check (its own state, ledger and gate)."""
    from backend.app.corpus.multi_domain_reason import classify_pairs_batch
    by_paper: dict[str, list] = {}
    for p in pairs:
        by_paper.setdefault(p["a_paper_id"], []).append(SimpleNamespace(id=p["from"], text=p["a_text"]))
        by_paper.setdefault(p["b_paper_id"], []).append(SimpleNamespace(id=p["to"], text=p["b_text"]))
    exts = [SimpleNamespace(paper_id=pid, claims=cs) for pid, cs in by_paper.items()]
    objs = [SimpleNamespace(from_claim_id=p["from"], to_claim_id=p["to"], similarity=None) for p in pairs]
    return classify_pairs_batch(slug, exts, objs)


def write_dryrun(rows: list[dict], path: Path) -> None:
    th = sum(r["haiku_usd"] for r in rows)
    tg = sum(r["gemini_usd"] for r in rows)
    L = ["# Bulk grow: paid disagreement check, free dry run", "",
         "Pairs found by bulk_grow's topic-blocked pairing, minus pairs already checked. Padded x1.5, ₹84/$. "
         "Haiku output: measured test-1 pair output x2; Gemini: pricing.OUT_TOKENS_PAIR (measured, thinking included).", "",
         "| library | pairs | input tokens | Haiku $ | Gemini $ |", "|:--|--:|--:|--:|--:|"]
    for r in rows:
        L.append(f"| {r['slug']} | {r['pairs']:,} | {r['in_tokens']:,} | {r['haiku_usd']:.2f} | {r['gemini_usd']:.2f} |")
    L.append(f"| **total** | {sum(r['pairs'] for r in rows):,} | {sum(r['in_tokens'] for r in rows):,} | "
             f"**{th:.2f} (₹{th * FX:,.0f})** | **{tg:.2f} (₹{tg * FX:,.0f})** |")
    path.write_text("\n".join(L) + "\n")


def main(argv: list[str] | None = None) -> int:
    from backend.app.grow.core import grow_slugs
    ap = argparse.ArgumentParser()
    ap.add_argument("--libraries", default="all")
    ap.add_argument("--provider", choices=("haiku", "gemini"))
    ap.add_argument("--cap", type=float, help="₹ cap for this stage")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--pay", action="store_true")
    ap.add_argument("--out", default=str(REPO / "docs" / "runs" / "bulk-pairs-dryrun.md"))
    a = ap.parse_args(argv)
    libs = list(grow_slugs()) if a.libraries == "all" else a.libraries.split(",")
    work = {s: todo(s, pending(s)) for s in libs}
    rows = [{"slug": s, **project(prompts_for(s, ps)[0])} for s, ps in work.items()]
    if a.dry_run:
        write_dryrun(rows, Path(a.out))
        print(f"dry run written: {a.out}")
        return 0
    if not (a.provider and a.cap is not None):
        raise SystemExit("--pay needs --provider and --cap")
    key = "haiku_usd" if a.provider == "haiku" else "gemini_usd"
    total = sum(r[key] for r in rows)
    if total * FX > a.cap:
        raise SystemExit(f"stage cap: projection ₹{total * FX:.2f} (padded) > ₹{a.cap:.2f}. Nothing submitted.")
    if a.provider == "haiku":
        from backend.app.extraction import anthropic_money as M
        M.guard(total, pay=True, cap_inr=a.cap)
    for s, ps in work.items():
        if not ps:
            continue
        if a.provider == "haiku":
            prompts, base = prompts_for(s, ps)
            r = run_haiku(s, prompts, base, REPO / "data" / "bulk" / "pairs" / f"{s}.json")
        else:
            r = run_gemini(s, ps)
        print(json.dumps({k: v for k, v in r.items() if k != "file_counts"}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
