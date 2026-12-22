"""Bulk grow: add many papers to libraries in one checkpointed, resumable run.

  python tools/grow/bulk_grow.py --libraries all --target 5000 --provider gemini --cap 3000 --dry-run
  python tools/grow/bulk_grow.py --libraries all --target 5000 --provider haiku  --cap 3000 --pay

--target is the total paper count to reach across all libraries (frozen ones count but never grow).
Stages per library, each checkpointed in data/bulk/<run>/<slug>.json (re-running resumes; nothing is
paid twice; OpenAlex responses are cached on disk, so a run stopped by the daily credit limit resumes
for free the next day):

  retrieve (OpenAlex, cached) -> dedupe -> domain gate -> full text      [grow.core.prepare: the weekly rules]
  -> token count -> chunk under 90K -> money rule (run cap + provider ledger rule)
  -> Batch API in batches within limits -> poll -> collect (ledger once per batch) -> validate
  -> add to library (Machine-generated; the weekly add rules) -> incremental pairing (new vs existing
  claims only, blocked by shared outcome/topic terms). Free and deterministic; it stops there.
The paid disagreement check is its own stage with its own dry run and cap (tools/grow/bulk_pairs.py);
extraction never triggers it. Publishing is one combined, gated PR (tools/grow/bulk_publish.py).

Both providers use the test-2 fixes (fixed extraction schema; study-design schema v2 for later stages).
--dry-run is free: no OpenAlex retrieval, no LLM call; it plans, projects and writes the dry-run report.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

FX = 84.0
PAD = 1.5
CHUNK_LIMIT = 88_000                    # estimated tokens; keeps every Haiku request under the 90K line
HAIKU_OUT_PER_REQ = 1971                # measured: test-3 Haiku MEDIUM effort, extraction output per abstract paper
CFG = json.loads((REPO / "config" / "bulk_grow.json").read_text())
# measured, test 3 (docs/runs/test3-verdict.md): Haiku medium extraction per paper, batch prices, unpadded
HAIKU_MEDIUM_PER_PAPER = {"abstract": {"in": 3971, "out": 1971, "usd": 0.00069},
                          "fulltext": {"in": 45964, "out": 3986, "usd": 0.00329}}
WITHHELD_CLAIM_RATE = 1 / 377           # gate on test-3 Haiku medium outputs: 1 of 377 claims (54 papers)
HAIKU_MAX_PER_BATCH = 5000
PRIORITY = ("diet-and-mortality", "ego-depletion", "social-media-teen-mental-health", "nudge-effectiveness")
PRIORITY_WEIGHT = 1.5                   # owner: deepen these four first
STOP = {"the", "and", "with", "that", "this", "from", "were", "was", "for", "are", "not", "than", "into", "between",
        "among", "after", "their", "which", "these", "those", "have", "has", "had", "more", "less", "higher",
        "lower", "associated", "association", "effect", "effects", "study", "results", "found", "showed"}


def run_dir(run: str) -> Path:
    return REPO / "data" / "bulk" / run


def _read(p: Path, default):
    return json.loads(p.read_text()) if p.exists() else default


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str))
    tmp.replace(p)


# ------------------------------------------------------------------ planning (pure)

def current_sizes() -> dict[str, int]:
    facts = json.loads((REPO / "frontend" / "public" / "data" / "site-facts.json").read_text())
    return {l["slug"]: int(l["papers"]) for l in facts["libraries"]}


def allocate(growable: list[str], sizes: dict[str, int], target_total: int) -> dict[str, int]:
    """New papers per library so the total reaches target_total. Priority libraries get
    PRIORITY_WEIGHT x the share of the others. Deterministic; rounding goes to the first ones."""
    new_total = max(0, target_total - sum(sizes.values()))
    w = {s: (PRIORITY_WEIGHT if s in PRIORITY else 1.0) for s in growable}
    tot = sum(w.values()) or 1.0
    out = {s: int(new_total * w[s] / tot) for s in growable}
    for s in sorted(growable, key=lambda s: (s not in PRIORITY, growable.index(s)))[: new_total - sum(out.values())]:
        out[s] += 1
    return out


def est_tokens(text: str) -> int:
    from backend.app.extraction.rate_limiter import estimate_tokens
    return estimate_tokens(text)


def requests_for(item: dict, provider: str) -> list[dict]:
    """One request per paper; a paper whose prompt is over CHUNK_LIMIT is split on paragraph
    boundaries into as many chunks as needed (same rule for both providers)."""
    from backend.app.extraction import anthropic_client as A
    pid = f"openalex:{item['entry']['wid']}"
    n = est_tokens(item["prompt"])
    if n <= CHUNK_LIMIT:
        return [{"key": pid, "paper_id": pid, "prompt": item["prompt"], "tokens": n, "src": item["src"], "chunk": None}]
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    from backend.app.corpus.run_batch_corpus import _make_renderer
    paper = _paper_from_entry(item["entry"])
    full = paper.fulltext or ""
    render = _make_renderer(item["src"])._render
    k = A.chunks_needed(n, est_tokens(full), limit=CHUNK_LIMIT)
    for _ in range(200):                                           # add chunks until every request fits
        qs = [render(paper.model_copy(update={"fulltext": part})) for part in A.chunk_text(full, k)]
        if all(est_tokens(q) <= CHUNK_LIMIT for q in qs):
            return [{"key": f"{pid}#{j}", "paper_id": pid, "prompt": q, "tokens": est_tokens(q), "src": item["src"],
                     "chunk": [j, len(qs)]} for j, q in enumerate(qs)]
        k += 1
    raise ValueError(f"{pid}: cannot chunk under {CHUNK_LIMIT} tokens")


def cost_usd(req: dict, provider: str) -> float:
    if provider == "haiku":
        from backend.app.extraction import anthropic_money as M
        return M.request_cost_usd(req["tokens"], HAIKU_OUT_PER_REQ, M.config())
    from backend.app.extraction import pricing as P
    return P.cost(req["tokens"], P.OUT_TOKENS_FULLTEXT if req["src"] == "fulltext" else P.OUT_TOKENS_ABSTRACT, batch=True)


def batches(reqs: list[dict], provider: str) -> list[list[dict]]:
    """Split within the provider's batch limits (Haiku: count; Gemini: 18 MB inline payload)."""
    if provider == "haiku":
        return [reqs[i:i + HAIKU_MAX_PER_BATCH] for i in range(0, len(reqs), HAIKU_MAX_PER_BATCH)]
    from backend.app.extraction.batch_client import chunk_requests
    by_key = {r["key"]: r for r in reqs}
    return [[by_key[k] for k in grp] for grp in chunk_requests({r["key"]: r["prompt"] for r in reqs})]


# ------------------------------------------------------------------ incremental pairing (pure)

def topic_terms(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z\-]{4,}", (text or "").lower()) if w not in STOP}


def pair_candidates(new: list[dict], existing: list[dict], *, min_shared: int = 2, cap_per_claim: int = 25) -> list[dict]:
    """Claim pairs for the disagreement check: new vs existing and new vs new only (existing pairs were
    already considered), blocked by shared outcome/topic terms (>= min_shared), across different papers,
    at most cap_per_claim per new claim (most shared terms first). Deterministic."""
    index: dict[str, set[int]] = {}
    pool = existing + new
    terms = [topic_terms(c["text"]) for c in pool]
    for i, ts in enumerate(terms):
        for t in ts:
            index.setdefault(t, set()).add(i)
    out, seen = [], set()
    for i in range(len(existing), len(pool)):
        shared: dict[int, int] = {}
        for t in terms[i]:
            for j in index.get(t, ()):
                if j != i and pool[j]["paper_id"] != pool[i]["paper_id"]:
                    shared[j] = shared.get(j, 0) + 1
        ranked = sorted((j for j, s in shared.items() if s >= min_shared), key=lambda j: (-shared[j], pool[j]["id"]))
        for j in ranked[:cap_per_claim]:
            a, b = sorted((pool[i]["id"], pool[j]["id"]))
            if (a, b) not in seen:
                seen.add((a, b))
                by = {pool[i]["id"]: pool[i], pool[j]["id"]: pool[j]}
                out.append({"from": a, "to": b, "a_paper_id": by[a]["paper_id"], "a_text": by[a]["text"],
                            "b_paper_id": by[b]["paper_id"], "b_text": by[b]["text"],
                            "shared_terms": shared[j], "status": "awaiting paid check"})
    return out


# ------------------------------------------------------------------ clients and caching

class CachingOA:
    """Disk cache in front of an OpenAlex client: a cached call costs no credit, so a run stopped by
    the daily credit limit resumes for free."""

    def __init__(self, oa, cache_dir: Path):
        self.oa, self.dir = oa, cache_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.hits = self.calls = 0
        self.credit_stopped = False

    def get(self, path: str, params: dict) -> dict:
        safe = {k: v for k, v in params.items() if k not in ("api_key", "mailto")}
        h = hashlib.sha256(json.dumps([path, safe], sort_keys=True).encode()).hexdigest()[:24]
        p = self.dir / f"{h}.json"
        if p.exists():
            self.hits += 1
            return json.loads(p.read_text())
        self.calls += 1
        try:
            out = self.oa.get(path, params)
        except Exception as e:  # noqa: BLE001
            code = getattr(getattr(e, "response", None), "status_code", None)
            if code in (402, 429) or "429" in str(e) or "credit" in str(e).lower():
                from backend.app.grow.core import CallBudget
                self.credit_stopped = True               # core stops the search on Spent; we keep the stage
                raise CallBudget.Spent(f"OpenAlex credit limit: {type(e).__name__}") from None
            raise
        p.write_text(json.dumps(out))
        return out


def contested_wids(slug: str) -> set[str]:
    """Papers in a disagreement (the contested subset): the only ones read from full text in this mode."""
    import re as _re
    p = REPO / "data" / "domains" / slug / "reasoning" / "contradictions.json"
    return set(_re.findall(r"W\d{4,}", p.read_text())) if p.exists() else set()


def fulltext_hook(retrieve, contested: set[str], mode: str):
    """abstract_except_contested: full text only for contested papers; every other paper stays abstract-only."""
    if mode != "abstract_except_contested":
        return retrieve
    return lambda e, r: retrieve(e, r) if e.get("wid") in contested else None


def openalex_key() -> str:
    """OPENALEX_API_KEY from the environment, else from settings (.env). Empty when neither has it."""
    import os
    from backend.app.config import get_settings
    k = os.environ.get("OPENALEX_API_KEY")
    if k:
        return k
    s = get_settings().openalex_api_key
    return s.get_secret_value() if s else ""


def require_openalex_key() -> None:
    if not openalex_key():
        raise SystemExit("OPENALEX_API_KEY is missing (environment and .env): bulk grow cannot retrieve or count "
                         "papers. Export it and re-run. Nothing was done.")


def make_clients(provider: str, contested: set[str] | None = None):
    """OpenAlex + full text as in weekly grow; the batch client per provider (Haiku: Batch API with
    the fixed extraction schema)."""
    import os

    import httpx

    from backend.app.config import get_settings
    from backend.app.corpus.multi_domain import retrieve_fulltext_one
    from backend.app.grow.core import Clients
    from backend.app.refresh.weekly_candidates import LiveOpenAlexClient
    key = os.environ.get("OPENALEX_API_KEY") or (get_settings().openalex_api_key.get_secret_value()
                                                 if get_settings().openalex_api_key else "")
    if not key:
        raise SystemExit("OPENALEX_API_KEY is required")
    if provider == "haiku":
        from backend.app.extraction import anthropic_client as A
        from backend.app.models import PaperExtraction
        batch = A.AnthropicBatchClient(schema=A.strict_schema(PaperExtraction), effort=CFG["effort"])
    else:
        from backend.app.extraction.batch_client import GeminiBatchClient
        batch = GeminiBatchClient(model_name="gemini-3.6-flash")
    http = httpx.Client(timeout=25.0, follow_redirects=True, headers={"User-Agent": "ResearchMap/0.3 bulk-grow"})
    return Clients(openalex=LiveOpenAlexClient(key), batch=batch, embed=None, llm=None,
                   fulltext=fulltext_hook(lambda e, r: retrieve_fulltext_one(e, r, client=http), contested or set(),
                                          CFG["mode"]))


def model_id(provider: str) -> str:
    if provider == "haiku":
        from backend.app.extraction import anthropic_client as A
        return A.cache_model_id()
    from backend.app.corpus.multi_domain_extract import MODEL_ID
    return MODEL_ID


# ------------------------------------------------------------------ the paid pipeline (one library)

def pilot_items(slug: str, ref: dt.date) -> list[dict]:
    """A new library's audited pilot papers, as extraction items (abstract only). Papers outside the core scope move
    to scope_excluded; papers without an abstract are listed under pilot_unread and leave the library (nothing to
    read). Nothing is extracted here."""
    from backend.app.corpus import records
    from backend.app.corpus.multi_domain import DOMAINS
    from backend.app.grow import core
    from backend.app.grow.queued import apply_core_scope
    apply_core_scope({"domain_key": next(k for k, c in DOMAINS.items() if c.slug == slug)})
    p = core.domains_dir() / slug / "prelabelled.json"
    pre = json.loads(p.read_text())
    recs = {r.get("id", "").rsplit("/", 1)[-1]: r for r in records.load(slug)["records"]}
    keep = [e for e in pre["entries"] if e.get("abstract") and e["wid"] in recs]
    pre.setdefault("pilot_unread", []).extend({"wid": e["wid"], "title": e.get("title"), "reason": "no abstract"}
                                              for e in pre["entries"] if e not in keep)
    out = []
    for e in keep:
        e.update(input_source="abstract_only", fulltext_source=None, abstract_only=True)
        e.setdefault("added_on", ref.isoformat())
        prompt, src, _inr = core._prompt_for(e)
        out.append({"entry": e, "record": recs[e["wid"]], "prompt": prompt, "src": src, "pilot": True})
    pre["entries"], pre["n_kept"] = keep, len(keep)
    p.write_text(json.dumps(pre))
    return out


def already_read(pid: str) -> bool:
    """This paper's abstract was already extracted (another library, or an earlier run): never paid again."""
    from backend.app.corpus.run_batch_corpus import V11
    from backend.app.extraction.cache import ExtractionCache
    c = ExtractionCache()
    return any(c.get(pid, model_id(p), src, V11.hash) is not None
               for p in ("haiku", "gemini") for src in ("abstract", "fulltext"))


def run_library(slug: str, need: int, *, provider: str, cap_inr: float, run: str, cl, ref: dt.date,
                report: dict, deep: bool = False, pilot: bool = False, retrieve_only: bool = False,
                pairing: bool = True, cache_dir: Path | None = None) -> None:
    """deep: wider vocabulary search, abstract required. pilot: also extract the library's audited pilot papers.
    retrieve_only: stop after the free retrieval. pairing=False: no pair file (bulk_all pairs new libraries itself)."""
    from backend.app.grow import core
    rd = run_dir(run)
    sp = rd / f"{slug}.json"
    st = _read(sp, {"slug": slug, "need": need, "stage": "planned", "batches": [], "errors": []})
    lib = report["libraries"].setdefault(slug, {"need": need})
    lib.pop("status", None)                                        # recomputed on every pass
    if st["stage"] == "scored" and not st.get("found") and not st.get("batches"):
        st["stage"] = "planned"                                    # an empty pass is retried, never kept as done
        st["errors"].append("retry: earlier pass found 0 papers")

    if st["stage"] == "planned":                                   # retrieve -> dedupe -> gate -> full text
        if core.pending_path(slug).exists():                       # a weekly-grow batch is still out: never touch it
            sub = _read(core.pending_path(slug), {}).get("submitted_on", "?")
            lib["status"] = (f"blocked: weekly-grow batch submitted {sub} is not collected yet; it is collected by the "
                             "weekly grow (Monday 10:53 IST). Re-run after that; this library is retried.")
            _write(sp, st)
            return
        oa = CachingOA(cl.openalex, cache_dir or rd / "openalex_cache")
        try:
            pilots = pilot_items(slug, ref) if pilot else []
            prep = core.prepare(slug, cl, ref=ref, errors=st["errors"], need=max(0, need - len(pilots)), oa=oa,
                                **({"deep": True} if deep else {}))
            prep["items"] = pilots + prep["items"]
        except Exception as e:  # noqa: BLE001  (credit limit, network): checkpoint and resume later
            st["errors"].append(f"retrieve paused: {type(e).__name__}: {str(e)[:160]}")
            _write(sp, st)
            lib["status"] = "retrieval paused (re-run to resume from the cache)"
            return
        if oa.credit_stopped:                                      # under-filled: resume tomorrow from the cache
            st["errors"].append("retrieve paused: OpenAlex credit limit")
            _write(sp, st)
            lib["status"] = "retrieval paused: OpenAlex credit limit (re-run tomorrow; cached calls are free)"
            return
        if not prep["items"] and not (prep.get("funnel") or {}).get("exhausted"):
            st["errors"].append(f"retrieve found 0: {(prep.get('funnel') or {}).get('stopped') or 'no candidates'}")
            _write(sp, st)
            lib["status"] = "retrieval found 0 papers (kept 'planned'; re-run retries)"
            return
        reqs = [r for it in prep["items"] if not (deep and already_read(f"openalex:{it['entry']['wid']}"))
                for r in requests_for(it, provider)]
        _write(rd / f"{slug}.items.json", {"items": prep["items"], "requests": reqs})
        st.update(stage="retrieved", found=len(prep["items"]), funnel=prep.get("funnel"),
                  openalex_calls=oa.calls, openalex_cached=oa.hits)
        _write(sp, st)
    data = _read(rd / f"{slug}.items.json", {"items": [], "requests": []})
    reqs = data["requests"]
    lib.update(found=st.get("found", 0), requests=len(reqs))
    if retrieve_only:
        lib.update(status=st["stage"], projected_usd=sum(cost_usd(r, provider) for r in reqs))
        return

    if st["stage"] == "retrieved":                                 # money rule, then submit in batches
        proj_usd = sum(cost_usd(r, provider) for r in reqs)
        committed = sum(report.setdefault("committed_usd", {}).values())    # submitted, not yet billed
        spent = report["spent_usd"] + committed
        if (spent + proj_usd * PAD) * FX > cap_inr:
            lib["status"] = f"money rule: projection ₹{proj_usd * PAD * FX:.2f} over the run cap (₹{cap_inr - spent * FX:.2f} left)"
            return
        if provider == "haiku":
            from backend.app.extraction import anthropic_money as M
            M.guard(proj_usd * PAD, pay=True, cap_inr=cap_inr - spent * FX)
            if not report.get("preflight_ok"):                     # amendment 3: compile the format first
                from backend.app.extraction import anthropic_client as A
                pf = A.preflight_formats(cl.batch._client(), {"extraction": cl.batch._schema})
                billed = {f"bulk_preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}
                if billed:
                    M.record_batch(billed, stage="bulk_preflight", model=A.cache_model_id(), price_mult=2.0)
                bad = {k: e for k, (e, _u) in pf.items() if e}
                if bad:
                    raise SystemExit(f"format pre-flight REFUSED, nothing submitted: {bad}")
                report["preflight_ok"] = True
        else:
            from backend.app.extraction.spend_gate import preflight
            preflight(stage=f"bulk_extract_{slug}", projected_inr=proj_usd * FX, n_calls=len(reqs), multiplier=PAD)
        done = {k for b in st["batches"] for k in b["keys"]}
        for grp in batches([r for r in reqs if r["key"] not in done], provider):
            bid = cl.batch.submit({r["key"]: r["prompt"] for r in grp}, display_name=f"researchmap-bulk-{slug}")
            st["batches"].append({"id": bid, "keys": [r["key"] for r in grp], "recorded": False, "collected": False})
            _write(sp, st)                                         # checkpoint after every submit
        st["stage"] = "submitted"
        st["projected_usd"] = proj_usd
        report["committed_usd"][slug] = proj_usd * PAD
        _write(sp, st)

    if st["stage"] == "submitted":                                 # poll -> collect -> ledger once per batch
        for b in st["batches"]:
            if b["collected"]:
                continue
            job = cl.batch.poll(b["id"])
            if not job.done:
                lib["status"] = "batches running (re-run to collect)"
                return
            res = results_of(cl.batch, job, b["keys"], provider)
            if not b["recorded"]:
                b["billed_usd"] = record(res, slug, provider)
                b["recorded"] = True
                _write(sp, st)
            _write(rd / f"{slug}.results.{b['id'].rsplit('/', 1)[-1]}.json", {k: v[0] for k, v in res.items()})
            b["collected"] = True
            b["returned"] = len(res)
            _write(sp, st)
        st["stage"] = "collected"
        report.setdefault("committed_usd", {}).pop(slug, None)     # now billed: counted in spent
        _write(sp, st)
    lib["billed_usd"] = sum(b.get("billed_usd", 0.0) for b in st["batches"])

    if st["stage"] == "collected":                                 # validate -> add (Machine-generated)
        raw = {}
        for b in st["batches"]:
            raw.update(_read(rd / f"{slug}.results.{b['id'].rsplit('/', 1)[-1]}.json", {}))
        added, fails = validate_and_add(slug, data, raw, provider, ref)
        st.update(stage="added", added=added, failed=fails)
        _write(sp, st)

    if st["stage"] == "added":                                     # incremental pairing (deterministic)
        pairs = incremental_pairs(slug, st.get("added", [])) if pairing else []
        if pairing:
            _write(core.grow_dir(slug) / "bulk_pairs_pending.json", {"run": run, "pairs": pairs})
        st.update(stage="scored", pairs=len(pairs))
        _write(sp, st)
    lib.update(added=len(st.get("added", [])), failed=st.get("failed", []), pairs_awaiting_check=st.get("pairs", 0),
               status=lib.get("status") or st["stage"])


def results_of(batch, job, keys: list[str], provider: str) -> dict[str, tuple[str, dict]]:
    if provider == "haiku":
        from backend.app.extraction import anthropic_client as A
        back = {A._custom_id(k): k for k in keys}
        return batch.results_with_usage(job, key_of=lambda c: back.get(c, c))
    return batch.results_with_usage(job) if job.succeeded else {}


def record(res: dict, slug: str, provider: str) -> float:
    """Bill once to the provider's ledger (never by hand). Returns USD."""
    if provider == "haiku":
        from backend.app.extraction import anthropic_client as A
        from backend.app.extraction import anthropic_money as M
        return M.record_batch(res, stage=f"bulk_extract_{slug}", model=A.cache_model_id())
    from backend.app.extraction.batch_client import record_batch_usage
    return record_batch_usage(res, stage=f"bulk_extract_{slug}_batch", model="gemini-3.6-flash") / FX


def gate_text(slug: str, pid: str, text: str, paper, src: str, provider: str) -> str | None:
    """Withhold claims whose numbers are not in the paper text; log them; return the gated extraction JSON."""
    from backend.app.quality import gate as G
    try:
        ext = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(ext, dict):
        return None
    body = " ".join(x for x in (paper.title, paper.abstract, paper.fulltext if src == "fulltext" else "") if x)
    ext, withheld = G.gate_claims(ext, body)
    G.log_withheld(REPO / "data" / "domains" / slug / "withheld.jsonl", withheld,
                   run=dt.date.today().isoformat(), provider=provider)
    return json.dumps(ext)


def allocate_by_supply(libs: list[str], sizes: dict[str, int], supply: dict[str, int], target_total: int,
                       *, new: set[str], new_min: int, contested: set[str], weight: float) -> dict[str, int]:
    """New papers per library so the whole collection (frozen libraries included) reaches target_total. Each new
    library first gets new_min (capped by its supply); the rest is shared by sqrt(OpenAlex supply) x weight for
    contested libraries, never more than a library's remaining supply. Deterministic."""
    room = {s: max(0, supply.get(s, 0) - sizes.get(s, 0)) for s in libs}
    total_new = max(0, target_total - sum(sizes.values()))
    out = {s: min(new_min, room[s]) if s in new else 0 for s in libs}
    left = total_new - sum(out.values())
    w = {s: (supply.get(s, 0) ** 0.5) * (weight if s in contested else 1.0) for s in libs}
    while left > 0:
        open_ = [s for s in libs if out[s] < room[s] and w[s] > 0]
        if not open_:
            break
        tw = sum(w[s] for s in open_)
        give = {s: min(room[s] - out[s], int(left * w[s] / tw)) for s in open_}
        if not any(give.values()):                                 # rounding: one each, heaviest first
            for s in sorted(open_, key=lambda s: (-w[s], s))[:left]:
                give[s] = 1
        for s, g in give.items():
            out[s] += g
        left = total_new - sum(out.values())
    return out


def supply_counts(libs: list[str]) -> dict[str, int | None]:
    """OpenAlex supply per library: its seed filter (built libraries) or its supply filter (new ones); one filter
    call each (1 credit), through openalex_counts."""
    from backend.app.api import registry
    from backend.app.corpus.multi_domain import DOMAINS
    keys = {l["slug"]: l.get("domain_key") for l in registry.load()}
    props = []
    for s in libs:
        f = (CFG["new_libraries"].get(s) or {}).get("supply_filter")
        if not f and keys.get(s) in DOMAINS:
            f = DOMAINS[keys[s]].seed_filter
        props.append({"slug": s, "query": s, "filter": f})
    return {p["slug"]: p["count"] for p in openalex_counts(props)}


def validate_and_add(slug: str, data: dict, raw: dict[str, str], provider: str, ref: dt.date):
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    from backend.app.corpus.run_batch_corpus import _validate_and_cache
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction.cache import ExtractionCache
    from backend.app.grow import core
    cache = ExtractionCache()
    by_pid: dict[str, list[dict]] = {}
    for r in data["requests"]:
        by_pid.setdefault(r["paper_id"], []).append(r)
    items = {f"openalex:{it['entry']['wid']}": it for it in data["items"]}
    ok, fails = [], []
    for pid, rs in sorted(by_pid.items()):
        rs = sorted(rs, key=lambda r: (r["chunk"] or [0])[0])
        if any(r["key"] not in raw for r in rs):
            fails.append([pid, "no-result-returned"])
            continue
        if len(rs) > 1:
            try:
                parts = [json.loads(raw[r["key"]]) for r in rs]
            except json.JSONDecodeError:
                fails.append([pid, "parse-fail"])
                continue
            text = json.dumps(A.merge_extractions(parts))
        else:
            text = raw[rs[0]["key"]]
        it = items[pid]
        if CFG["gate"]:                                            # validation gate: before anything is stored
            text = gate_text(slug, pid, text, _paper_from_entry(it["entry"]), rs[0]["src"], provider)
            if text is None:
                fails.append([pid, "parse-fail"])
                continue
        out = _validate_and_cache(_paper_from_entry(it["entry"]), text, src=rs[0]["src"], model=model_id(provider),
                                  cache=cache)
        (ok.append(pid) if out == "ok" else fails.append([pid, out]))
    ok += sorted(pid for pid in items if pid not in by_pid)         # read earlier: nothing was requested
    added = []
    pilots = {it["entry"]["wid"] for it in data["items"] if it.get("pilot")}
    if pilots:                                                     # pilot papers re-enter only if they were read
        p = core.domains_dir() / slug / "prelabelled.json"
        pre = json.loads(p.read_text())
        pre["entries"] = [e for e in pre["entries"] if e["wid"] not in pilots]
        _write(p, pre)
    if ok:
        pairs = [(items[p]["entry"], items[p]["record"]) for p in ok]
        added = [f"openalex:{w}" for w in core.add_to_library(slug, pairs, ref=ref, excluded=[])]
    return added, fails


def incremental_pairs(slug: str, added: list[str]) -> list[dict]:
    from backend.app.grow import core
    from backend.app.provenance.ledger import _extraction
    cache = REPO / "data" / "cache" / "extractions"
    _info, entries, _ = core._library(slug)
    new_ids = set(added)
    new, old = [], []
    for e in entries:
        pid = f"openalex:{e['wid']}"
        _fi, ext = _extraction(cache, e["wid"], e.get("input_source"))
        ext = ext.get("extraction", ext)
        for c in ext.get("claims") or []:
            (new if pid in new_ids else old).append({"id": c["id"], "paper_id": pid, "text": c.get("text", "")})
    return pair_candidates(new, old)



# ------------------------------------------------------------------ dry run (free)

def dry_run(libs: list[str], alloc: dict[str, int], sizes: dict[str, int]) -> dict:
    """Free projection for both providers from measured per-paper numbers (no API call)."""
    c5 = json.loads((REPO / "data" / "qa" / "haiku" / "cost_5000.json").read_text())
    ft = c5["fulltext_share"]
    per = {"haiku": c5["table"]["haiku_batch"]["per_paper_usd"]["extraction"],
           "gemini": c5["table"]["gemini_batch"]["per_paper_usd"]["extraction"]}
    tok = c5["table"]["haiku_batch"]["tokens_per_paper"]["extraction"]
    facts = json.loads((REPO / "frontend" / "public" / "data" / "site-facts.json").read_text())
    dis = {l["slug"]: l for l in facts["libraries"]}
    rows = []
    for s in libs:
        n = alloc[s]
        d = dis.get(s, {})
        res = d.get("results_total") if isinstance(d.get("results_total"), (int, float)) else 0
        res_per_paper = res / max(sizes.get(s, 1), 1)
        rows.append({"slug": s, "now": sizes.get(s, 0), "new": n, "after": sizes.get(s, 0) + n,
                     "requests": round(n * (1 + ft * (c5["fulltext_requests_per_paper_after_chunking"] - 1))),
                     "haiku_usd": n * per["haiku"] * PAD, "gemini_usd": n * per["gemini"] * PAD,
                     "audit_items": round(n * res_per_paper)})
    cpp = sum(l.get("claims_read", 0) for l in facts["libraries"]) / max(sum(l["papers"] for l in facts["libraries"]), 1)
    return {"rows": rows, "tokens_per_paper": tok, "fulltext_share": ft, "claims_per_paper": cpp}


def scale_check(total_after: int, sizes: dict[str, int]) -> dict:
    """Linear extrapolation from the current build (pages, output size, search index)."""
    out = REPO / "frontend" / "out"
    pages = sum(1 for _ in out.rglob("*.html")) if out.exists() else 0
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) if out.exists() else 0
    idx = max((p.stat().st_size for p in out.rglob("search-index.json")), default=0) if out.exists() else 0
    now = sum(sizes.values())
    k = total_after / max(now, 1)
    return {"papers_now": now, "papers_after": total_after, "factor": round(k, 2), "pages_now": pages,
            "pages_after": round(pages * k), "out_mb_now": round(size / 1e6), "out_mb_after": round(size * k / 1e6),
            "largest_index_kb_now": round(idx / 1e3), "largest_index_kb_after": round(idx * k / 1e3)}


def write_dryrun(path: Path, target: int, libs, alloc, sizes, dr, sc, build_s: float | None, proposals: list[dict]) -> None:
    h = sum(r["haiku_usd"] for r in dr["rows"])
    g = sum(r["gemini_usd"] for r in dr["rows"])
    n_new = sum(r["new"] for r in dr["rows"])
    L = [f"# Bulk grow to {target:,} papers: free dry run ({dt.date.today().isoformat()})", "",
         "No API call, no OpenAlex retrieval. Per-paper cost and tokens are measured values from "
         "`data/qa/haiku/cost_5000.json` (941-paper token fit); padded x1.5; ₹84/$. Availability per library is "
         "checked only at retrieval: a library whose search tiers run dry reports `exhausted`.", "",
         "| library | now | new | after | requests | Haiku $ (padded) | Gemini $ (padded) | audit items |",
         "|:--|--:|--:|--:|--:|--:|--:|--:|"]
    for r in dr["rows"]:
        L.append(f"| {r['slug']} | {r['now']} | {r['new']} | {r['after']} | {r['requests']} | {r['haiku_usd']:.2f} | "
                 f"{r['gemini_usd']:.2f} | {r['audit_items']} |")
    L += [f"| **total** | {sum(sizes.values())} | {n_new} | {sum(sizes.values()) + n_new} | "
          f"{sum(r['requests'] for r in dr['rows'])} | **{h:.2f} (₹{h * FX:,.0f})** | **{g:.2f} (₹{g * FX:,.0f})** | "
          f"{sum(r['audit_items'] for r in dr['rows'])} |", "",
          f"Tokens per new paper (extraction, measured): {dr['tokens_per_paper'][0]:,} in / {dr['tokens_per_paper'][1]:,} "
          f"out; full-text share {dr['fulltext_share']:.0%}.", "",
          "**What this leaves out.** Extraction only. With study design and effect sizes added, the earlier "
          "full-pipeline projection to 5,000 was Haiku $26.92 and Gemini $429.92 padded (`docs/runs/haiku-cost-5000.md`). "
          f"New claim pairs for the paid disagreement check are not costed: at about {dr['claims_per_paper']:.0f} claims per "
          f"paper and up to 25 topic-blocked pairs per new claim, that is up to ~{n_new * dr['claims_per_paper'] * 25:,.0f} "
          "pairs (an upper bound; they wait as 'awaiting paid check' and are not featured). Availability per library is "
          "unknown until retrieval: the weekly rubric and core scope may not find this many on-scope papers in every "
          "library (smaller fields such as ego depletion are the most doubtful); such a library ends `exhausted`.",
          "", "## Money rules today", "",
          "- Haiku: `config/money.json` anthropic account total is $5.00 (buffer $0.50). The Haiku projection is "
          f"${h:.2f}, so the money rule refuses until the owner raises that total.",
          f"- Gemini: the lifetime ledger ceiling applies (`spend_gate`): {_gemini_headroom()}. The Gemini projection is "
          f"₹{g * FX:,.0f}, so it is refused unless the owner raises the ceiling.",
          "", "## Build impact (scale check, linear from the current build)", "",
          f"- Papers {sc['papers_now']} → {sc['papers_after']} (x{sc['factor']}); pages {sc['pages_now']:,} → "
          f"~{sc['pages_after']:,}; build output {sc['out_mb_now']} MB → ~{sc['out_mb_after']:,} MB; largest search "
          f"index {sc['largest_index_kb_now']} KB → ~{sc['largest_index_kb_after']:,} KB.",
          f"- Build time now: {build_s:.0f} s (warm cache, local); linear ~{build_s * sc['factor'] / 60:.1f} min. "
          "Vercel Hobby allows 45 min per build: no pre-rendering limit is needed on time." if build_s else "- Build time: not measured.",
          "- Watch: the per-library search index would pass ~2 MB, which every visitor downloads; shard it if it does. "
          "Output size and file count against Vercel's deployment limits are unverified; check the first PR's preview "
          "build before merging the rest. No pre-rendering limit applied now.",
          "", "## Run time (estimate)", "",
          f"- Retrieval + full text: ~{n_new * 2.5 / 3600:.1f} h (about 2.5 s per kept paper, cached on resume).",
          "- Batches: Anthropic usually under 1 h, Gemini a few hours; both up to 24 h.",
          "- Collect, validate, regenerate, gates: under 1 h per library.",
          "", "## Audit workload", "",
          "New results arrive Machine-generated; new disagreements are Pending review and not featured until "
          "audited. 'audit items' scales each library's current results per paper.", "",
          "## Proposed new contested-field libraries (owner approves; not built)", "",
          "| proposal | OpenAlex works (exact phrase in title/abstract) | why contested |", "|:--|--:|:--|"]
    for p in proposals:
        L.append(f"| {p['name']} | {p['count'] if p['count'] is not None else 'not checked'} | {p['why']} |")
    path.write_text("\n".join(L) + "\n")


def _gemini_headroom() -> str:
    try:
        from backend.app.extraction.spend_ledger import SpendLedger
        sn = SpendLedger.load().snapshot()
        return f"₹{sn['remaining_inr']:,.0f} left of ₹{sn['cap_inr']:,.0f}"
    except Exception:  # noqa: BLE001
        return "headroom unknown"


PROPOSALS = [
    {"name": "Stereotype threat", "query": "stereotype threat", "why": "large early effects; replications and meta-analyses disagree"},
    {"name": "Growth mindset interventions", "query": "growth mindset", "why": "national trials vs meta-analyses showing tiny effects"},
    {"name": "Moderate alcohol and health", "query": "moderate drinking", "why": "J-curve vs Mendelian randomization"},
    {"name": "Minimum wage and employment", "query": "minimum wage", "why": "decades of opposing estimates"},
]


def openalex_counts(props: list[dict]) -> list[dict]:
    """Works whose title or abstract contains the exact phrase (one filter call, 1 credit each; no LLM)."""
    import os

    import httpx
    from backend.app.config import get_settings
    key = os.environ.get("OPENALEX_API_KEY") or (get_settings().openalex_api_key.get_secret_value()
                                                 if get_settings().openalex_api_key else "")
    out = []
    for p in props:
        c = None
        if key:
            try:
                f = p.get("filter") or f'title_and_abstract.search:"{p["query"]}"'
                r = httpx.get("https://api.openalex.org/works", params={"filter": f, "per-page": 1, "api_key": key},
                              timeout=20)
                c = r.json()["meta"]["count"] if r.status_code == 200 else None
            except Exception:  # noqa: BLE001
                c = None
        out.append({**p, "count": c})
    return out


# ------------------------------------------------------------------ dry run v2 (config/bulk_grow.json; free)

def plan_5000(target: int) -> dict:
    """Libraries, supply, allocation and padded Haiku-medium cost, from the config and measured per-paper numbers."""
    from backend.app.grow.core import grow_slugs
    sizes = current_sizes()
    built = set(grow_slugs())
    deepen = [s for s in CFG["deepen"] if s in built]
    new = [s for s in CFG["new_libraries"] if s not in built]
    libs = deepen + new
    supply = supply_counts(libs)
    alloc = allocate_by_supply(libs, sizes, {s: (v if v is not None else 0) for s, v in supply.items()}, target,
                               new=set(new), new_min=CFG["new_min_papers"], contested=set(CFG["contested"]),
                               weight=CFG["contested_weight"])
    ab, ft = HAIKU_MEDIUM_PER_PAPER["abstract"], HAIKU_MEDIUM_PER_PAPER["fulltext"]
    from backend.app.extraction import pricing as P
    g_ab = P.cost(ab["in"], P.OUT_TOKENS_ABSTRACT, batch=True)
    rows = []
    for s in libs:
        n = alloc[s]
        rows.append({"slug": s, "now": sizes.get(s, 0), "new": n, "after": sizes.get(s, 0) + n, "supply": supply.get(s),
                     "runs_now": s in deepen, "haiku_usd": n * ab["usd"] * PAD, "gemini_usd": n * g_ab * PAD,
                     "tokens_in": n * ab["in"], "tokens_out": n * ab["out"],
                     "withheld_claims": n * 7 * WITHHELD_CLAIM_RATE})
    return {"sizes": sizes, "rows": rows, "deepen": deepen, "new": new, "ft_usd": ft["usd"]}


def write_dryrun_v2(path: Path, target: int, pl: dict, build_s: float | None) -> None:
    now_rows = [r for r in pl["rows"] if r["runs_now"]]
    h_now = sum(r["haiku_usd"] for r in now_rows)
    h_all = sum(r["haiku_usd"] for r in pl["rows"])
    n_now, n_all = sum(r["new"] for r in now_rows), sum(r["new"] for r in pl["rows"])
    frozen = sum(v for k, v in pl["sizes"].items() if k in CFG["frozen"])
    L = [f"# Bulk grow to {target:,} papers: free dry run ({dt.date.today().isoformat()})", "",
         f"Config `config/bulk_grow.json`: **{CFG['model']}, {CFG['effort']} effort** (owner override on cost grounds; "
         "test 3 FAILED, `docs/runs/test3-verdict.md`), the validation gate on, mode **abstract-only except papers in "
         "disagreements**. Gemini 3.6 Flash is the fallback. Per-paper tokens and cost are test 3's measured Haiku-medium "
         "values; padded x1.5; ₹84/$. Supply = OpenAlex works matching each library's seed or supply filter (before the "
         "library's on-scope rubric, so an upper bound).", "",
         "| library | now | new | after | OpenAlex supply | runs now | tokens in / out | Haiku $ (padded) | Gemini $ (padded) | est. withheld claims |",
         "|:--|--:|--:|--:|--:|:--|--:|--:|--:|--:|"]
    for r in pl["rows"]:
        L.append(f"| {r['slug']} | {r['now']} | {r['new']} | {r['after']} | {r['supply'] if r['supply'] is not None else 'not checked'} | "
                 f"{'yes' if r['runs_now'] else 'no: build + blind self-audit first'} | {r['tokens_in']:,} / {r['tokens_out']:,} | "
                 f"{r['haiku_usd']:.2f} | {r['gemini_usd']:.2f} | {r['withheld_claims']:.0f} |")
    L += [f"| **total** | {sum(pl['sizes'].values()) - frozen} (+{frozen} frozen) | {n_all} | {sum(pl['sizes'].values()) + n_all} | | | | "
          f"**{h_all:.2f} (₹{h_all * FX:,.0f})** | {sum(r['gemini_usd'] for r in pl['rows']):.2f} | "
          f"{sum(r['withheld_claims'] for r in pl['rows']):.0f} |", "",
          f"**This run (the 5 built libraries): {n_now:,} new papers, ₹{h_now * FX:,.0f} padded of the ₹{CFG['extraction_cap_inr']} "
          f"extraction cap.** The 5 new libraries' {n_all - n_now:,} papers (at least {CFG['new_min_papers']} each) are reserved: "
          "a new library takes papers only after it is built and passes the blind self-audit (80% agreement, "
          "`docs/findings/domain-selection-2026-10-09.md`). Their extraction then costs about "
          f"₹{(h_all - h_now) * FX:,.0f} more (padded).", "",
          "## What the numbers assume", "",
          f"- Every new paper is read from its abstract: new papers are in no disagreement yet. A full-text paper costs "
          f"${pl['ft_usd']:.5f} vs ${HAIKU_MEDIUM_PER_PAPER['abstract']['usd']:.5f} (unpadded); papers that enter a "
          "disagreement are re-read from full text in a later stage.",
          f"- Withheld values: the gate withheld {WITHHELD_CLAIM_RATE:.1%} of claims on test 3's Haiku-medium outputs "
          "(1 of 377, 54 papers); estimate at ~7 claims per paper. Every withheld value is logged in "
          "`data/domains/<slug>/withheld.jsonl` and shown as \"not verified\".",
          "- Extraction only. Study design (prompt v3, `studydesign-v3`) is a separate later stage with its own dry run "
          "and cap (`tools/grow/bulk_studydesign.py`); until then new papers' study-design fields show \"not yet extracted\". "
          "The paid disagreement check is also separate (`tools/grow/bulk_pairs.py --dry-run`).",
          "- Availability: a library whose search tiers run dry ends `exhausted` and the shortfall is reported.", "",
          "## Money rules today", "",
          f"- Haiku: Anthropic remaining per the money rule ${_anthropic_left():.2f}; this run's padded projection "
          f"${h_now:.2f}. The run refuses anything over the ₹{CFG['extraction_cap_inr']} cap.", "",
          "## Run time (estimate)", "",
          f"- Retrieval (abstract-only, no full-text fetch): ~{n_now * 1.2 / 3600:.1f} h at about 1.2 s per kept paper; "
          "cached and resumable.",
          "- Batches: Anthropic usually under 1 h each (up to 24 h).",
          "- Collect, gate, validate: minutes per library. Publishing and the grow e2e are a later session.",
          ("- Build time now: " + f"{build_s:.0f} s; measured 6,000-paper synthetic build 98 s.") if build_s else
          "- Build: a measured 6,000-paper synthetic build took 98 s (`docs/runs/bulk-6000-dryrun.md`).", "",
          "## Labels", "",
          "New items are Machine-generated / Pending review; new disagreements are not featured until audited."]
    path.write_text("\n".join(L) + "\n")


def _anthropic_left() -> float:
    try:
        from backend.app.extraction import anthropic_money as M
        return M.remaining_usd()
    except Exception:  # noqa: BLE001
        return float("nan")


# ------------------------------------------------------------------ main

def write_report(run: str, report: dict, provider: str) -> Path:
    p = REPO / "docs" / "runs" / f"bulk-grow-{run}.md"
    L = [f"# Bulk grow run {run} ({provider})", "", "| library | need | found | added | failed | pairs awaiting check | billed $ | status |",
         "|:--|--:|--:|--:|--:|--:|--:|:--|"]
    for s, l in report["libraries"].items():
        L.append(f"| {s} | {l.get('need', 0)} | {l.get('found', 0)} | {l.get('added', 0)} | {len(l.get('failed', []))} | "
                 f"{l.get('pairs_awaiting_check', 0)} | {l.get('billed_usd', 0):.4f} | {l.get('status', '')} {l.get('publish', '')} |")
    tot = sum(l.get("billed_usd", 0) for l in report["libraries"].values())
    L += ["", f"Cost this run: ${tot:.4f} (₹{tot * FX:.2f}).", "", "## Failures and why", ""]
    for s, l in report["libraries"].items():
        reasons: dict[str, int] = {}
        for _pid, why in l.get("failed", []):
            reasons[why] = reasons.get(why, 0) + 1
        if reasons:
            L.append(f"- {s}: " + ", ".join(f"{k} {v}" for k, v in sorted(reasons.items())))
    p.write_text("\n".join(L) + "\n")
    return p


def main(argv: list[str] | None = None) -> int:
    from backend.app.grow.core import grow_slugs
    ap = argparse.ArgumentParser()
    ap.add_argument("--libraries", default="all")
    ap.add_argument("--target", type=int, default=CFG["target_total"], help="total papers across all libraries")
    ap.add_argument("--provider", choices=("haiku", "gemini"), default=CFG["provider"])
    ap.add_argument("--cap", type=float, default=CFG["extraction_cap_inr"], help="₹ cap for this run")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--pay", action="store_true")
    ap.add_argument("--run", default=dt.date.today().isoformat())
    ap.add_argument("--no-publish", action="store_true", help="required: publishing is the separate tools/grow/bulk_publish.py")
    ap.add_argument("--build-seconds", type=float, default=None, help="measured local build time (dry run)")
    a = ap.parse_args(argv)
    if a.pay and not a.no_publish:                                 # refuse before anything is spent
        raise SystemExit("add --no-publish: publishing is one combined, gated PR via tools/grow/bulk_publish.py")
    if a.pay or (a.dry_run and a.provider == CFG["provider"] and a.libraries == "all"):
        require_openalex_key()                                     # fail loudly before planning or spending
    growable = list(grow_slugs())
    libs = growable if a.libraries == "all" else [s for s in a.libraries.split(",") if s in growable]
    sizes = current_sizes()
    alloc = allocate(libs, sizes, a.target)
    if a.dry_run and a.provider == CFG["provider"] and a.libraries == "all":
        pl = plan_5000(a.target)
        out = REPO / "docs" / "runs" / ("bulk-5000-dryrun.md" if a.target == 5000 else f"bulk-{a.target}-dryrun.md")
        write_dryrun_v2(out, a.target, pl, a.build_seconds)
        print(f"dry run written: {out.relative_to(REPO)}")
        return 0
    if a.dry_run:
        dr = dry_run(libs, alloc, sizes)
        sc = scale_check(sum(sizes.values()) + sum(alloc.values()), sizes)
        out = REPO / "docs" / "runs" / "bulk-5000-dryrun.md" if a.target == 5000 else REPO / "docs" / "runs" / f"bulk-{a.target}-dryrun.md"
        write_dryrun(out, a.target, libs, alloc, sizes, dr, sc, a.build_seconds, openalex_counts(PROPOSALS))
        print(f"dry run written: {out.relative_to(REPO)}")
        return 0
    if not a.no_publish:                                           # refuse before anything is spent
        raise SystemExit("add --no-publish: publishing is one combined, gated PR via tools/grow/bulk_publish.py")
    if a.libraries == "all" and a.provider == CFG["provider"]:     # the configured run: deepen the built libraries
        pl = plan_5000(a.target)
        libs, alloc = pl["deepen"], {r["slug"]: r["new"] for r in pl["rows"]}
    cl = make_clients(a.provider, set().union(*(contested_wids(s) for s in libs)) if libs else set())
    rp = run_dir(a.run) / "report.json"
    report = _read(rp, {"run": a.run, "provider": a.provider, "libraries": {}, "spent_usd": 0.0})
    if report["provider"] != a.provider:
        raise SystemExit(f"run {a.run} was started with provider {report['provider']}; use a new --run")
    for s in sorted(libs, key=lambda s: (s not in PRIORITY, s)):
        run_library(s, alloc[s], provider=a.provider, cap_inr=a.cap, run=a.run, cl=cl, ref=dt.date.today(), report=report)
        report["spent_usd"] = sum(l.get("billed_usd", 0) for l in report["libraries"].values())
        _write(rp, report)
    pending = [s for s in libs if report["libraries"][s].get("status") != "scored"]
    print(f"report: {write_report(a.run, report, a.provider).relative_to(REPO)}"
          + (f"; waiting on {pending} (re-run the same command to resume)" if pending else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
