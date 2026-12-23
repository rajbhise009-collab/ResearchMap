"""Test 3 (docs/test3-preregistration.md): Haiku 5.5 at medium effort, then (only if Haiku fails) Gemini 3.6 Flash
with thinking minimal, each vs Gemini 3.6 Flash with default thinking, all on hardened prompt v2, on a held-out sample.

  .venv/bin/python tools/qa/test3.py           # free: sample, plan, projection; nothing is sent
  .venv/bin/python tools/qa/test3.py --pay     # the dispatch: caps, Haiku format pre-flight, batches, wait, ledgers,
                                               # score, 5,000-paper costs, winner -> docs/runs/test3-verdict.md
Re-running --pay resumes from data/qa/test3/state.json and never pays twice.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import anthropic_client as A  # noqa: E402
from backend.app.extraction import anthropic_money as M  # noqa: E402
from backend.app.studydesign import hardened as H  # noqa: E402


def _mod(name: str, file: str):
    s = importlib.util.spec_from_file_location(name, (Path(__file__).parent / file).resolve())
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


T2 = _mod("haiku_ab_test2", "haiku_ab_test2.py")
S1 = T2.S1

OUT = REPO / "data" / "qa" / "test3"
STATE = OUT / "state.json"
PLAN = OUT / "plan.json"                 # gitignored: holds paper text
SCORES = OUT / "scores.json"
SAMPLE = OUT / "sample.json"             # committed: the pre-registered 55 papers
VERDICT_MD = REPO / "docs" / "runs" / "test3-verdict.md"
SEED = 20261221
LIBS = ("diet-and-mortality", "ml-fairness", "nudge-effectiveness", "social-media-teen-mental-health", "ego-depletion")
N_PAPERS, N_FULLTEXT = 55, 8             # owner decision 2026-12-20 (Gemini cap); 8 keeps the baseline under ₹150
GEMINI = "gemini-3.6-flash"
FX, PAD = M.FX_USD_TO_INR, 1.5
CAP_TOTAL, CAP_GEMINI = 200.0, 150.0
MAX_OUT = 16000                          # per-request output ceiling on every arm (Haiku MAX_TOKENS is 16000)
ARMS = {"haiku_medium": {"provider": "anthropic", "effort": "medium", "sets": "ABC", "stage": 1},
        "baseline": {"provider": "gemini", "thinking": None, "sets": "BC", "stage": 1},
        "gemini_minimal": {"provider": "gemini", "thinking": "minimal", "sets": "ABC", "stage": 2}}
CANDIDATES = ("haiku_medium", "gemini_minimal")      # cheapest first
# Gemini default thinking, billed output incl. thoughts (ledger means, gemini-3.6-flash): extraction 2,170-3,580
# (grow batches ~3,200), study design 3,040-3,690, pair verdicts 370-400 (test 2: 513). Haiku: test 2 (low effort)
# measured A 1,914 / B 643 / C 102 per request; medium effort is allowed 2x that.
OUT_ALLOW = {("anthropic", "A"): 3800, ("anthropic", "B"): 1300, ("anthropic", "C"): 200,
             ("gemini", "A"): 3300, ("gemini", "Afulltext"): 3600, ("gemini", "B"): 3700, ("gemini", "C"): 520}
MINIMAL_OUT_FACTOR = 0.6                 # thinking minimal: unmeasured; visible output alone is ~50-65% of default
# 5,000-paper projection basis (data/qa/haiku/cost_5000.json): 4,411 new papers, 30.7% with full text; baseline
# extraction output 3,268 tokens/paper (production ledger). Contested variant: full text only for the 10.1% of
# current papers cited by a disagreement (contradictions.json, 5 growable libraries, 2026-12-20).
NEW_PAPERS, FT_SHARE, FT_SHARE_CONTESTED, BASE_OUT_A = 4411, 0.307, 0.101, 3268


# ------------------------------------------------------------------ sample (free, deterministic)

def used_in_tests_1_2(plan1: dict) -> set[str]:
    ids = {r["paper_id"].split(":")[-1] for r in plan1["reqs"] if r.get("paper_id")}
    for r in plan1["reqs"]:
        if r["set"] == "C":
            ids |= set(re.findall(r"\bW\d{4,}\b", r["prompt"]))
    return ids


def stored_extraction(wid: str, src: str | None) -> tuple[dict, dict]:
    from backend.app.provenance.ledger import _extraction
    return _extraction(REPO / "data" / "cache" / "extractions", wid, src)


def pick_sample(plan1: dict, library=None, stored=None, source_of=None) -> list[dict]:
    """N_PAPERS from the 5 growable libraries, none used in tests 1-2, each with paper text and a stored production
    extraction by gemini-3.6-flash (default thinking) on the same input; N_FULLTEXT full text, the rest
    abstract-only, taken round-robin across libraries. Seeded."""
    if library is None:
        from backend.app.grow import core
        library = core._library
    stored = stored or stored_extraction
    if source_of is None:
        from backend.app.grow.core import _prompt_for
        source_of = lambda e: _prompt_for(e)[1]  # noqa: E731  the input the candidates will actually read
    used = used_in_tests_1_2(plan1)
    rng = random.Random(SEED)
    pools = {}
    for slug in LIBS:
        _pre, entries, _ = library(slug)
        ok = []
        for e in entries:
            if e["wid"] in used or e.get("label") in ("off_domain", "excluded"):
                continue
            src_flag = "fulltext" if e.get("input_source") == "fulltext" else "abstract"
            info, ext = stored(e["wid"], e.get("input_source"))
            if not ext or info.get("src") != src_flag or info.get("model") != GEMINI or not e.get("abstract"):
                continue
            src = source_of(e)
            if src != src_flag:                                     # baseline and candidates must read the same input
                continue
            ok.append({**e, "_src": src, "_slug": slug, "_info": info})
        ok.sort(key=lambda e: e["wid"])
        rng.shuffle(ok)
        pools[slug] = ok
    chosen: list[dict] = []
    for src, want in (("fulltext", N_FULLTEXT), ("abstract", N_PAPERS)):   # round-robin over libraries
        queues = [[e for e in pools[s] if e["_src"] == src] for s in LIBS]
        while len(chosen) < want and any(queues):
            for q in queues:
                if q and len(chosen) < want:
                    chosen.append(q.pop(0))
    return chosen


def build_plan(plan1: dict, sample: list[dict] | None = None) -> dict:
    """Set A: production extraction prompt (Haiku: chunked under 90K, as bulk grow sends it); set AG: the same
    prompt whole, one request per paper (Gemini); set B: hardened prompt v2; set C: the 23 audited pairs."""
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    from backend.app.extraction.rate_limiter import estimate_tokens
    from backend.app.grow.core import _prompt_for
    grow = _mod("bulk_grow", "../grow/bulk_grow.py")
    reqs = []
    for e in sample if sample is not None else pick_sample(plan1):
        pid, info = f"openalex:{e['wid']}", e["_info"]
        gfile = f"data/cache/extractions/openalex_{e['wid']}/{info['prov']}_{info['model']}__{info['src']}__{info['hash']}.json"
        prompt, src, _ = _prompt_for(e)
        base = {"paper_id": pid, "src": src, "library": e["_slug"], "gemini_file": gfile}
        for r in grow.requests_for({"entry": e, "prompt": prompt, "src": src}, "haiku"):
            reqs.append({**base, "set": "A", "key": f"A|{r['key']}", "prompt": r["prompt"], "tokens": r["tokens"],
                         "chunk": r["chunk"]})
        reqs.append({**base, "set": "AG", "key": f"A|{pid}", "prompt": prompt, "tokens": estimate_tokens(prompt), "chunk": None})
        paper = _paper_from_entry(e)
        text = paper.fulltext if src == "fulltext" and paper.fulltext else (paper.abstract or "")
        q = H.render(paper.title, text, src)
        reqs.append({**base, "set": "B", "key": f"B|{pid}|{H.PROMPT_HASH}", "text": text, "prompt": q,
                     "tokens": estimate_tokens(q)})
    for r in plan1["reqs"]:
        if r["set"] == "C":
            reqs.append({"set": "C", "key": r["key"], "audit": r["audit"], "prompt": r["prompt"],
                         "tokens": estimate_tokens(r["prompt"])})
    return {"reqs": reqs, "prompt_version": H.PROMPT_VERSION, "prompt_hash": H.PROMPT_HASH, "seed": SEED}


def sample_record(plan: dict) -> list[dict]:
    """The pre-registered sample: one row per paper (set B), in plan order."""
    return [{"paper_id": r["paper_id"], "library": r["library"], "src": r["src"], "gemini_file": r["gemini_file"]}
            for r in plan["reqs"] if r["set"] == "B"]


def check_sample(plan: dict, committed: list[dict]) -> None:
    if sample_record(plan) != committed:
        raise SystemExit("REFUSED: the plan's sample differs from the committed data/qa/test3/sample.json; "
                         "nothing submitted")


def arm_reqs(plan: dict, arm: str) -> list[dict]:
    spec = ARMS[arm]
    want = set(spec["sets"])
    if spec["provider"] == "gemini" and "A" in want:
        want = (want - {"A"}) | {"AG"}
    return [r for r in plan["reqs"] if r["set"] in want]


def project(plan: dict) -> dict:
    """Padded cost per arm, in USD."""
    from backend.app.extraction import pricing as P
    cfg = M.config()
    out = {}
    for arm, spec in ARMS.items():
        usd = 0.0
        for r in arm_reqs(plan, arm):
            if spec["provider"] == "anthropic":
                usd += M.request_cost_usd(r["tokens"], OUT_ALLOW[("anthropic", r["set"])], cfg)
            else:
                k = "A" if r["set"] == "AG" else r["set"]
                k = "Afulltext" if k == "A" and r["src"] == "fulltext" else k
                o = OUT_ALLOW[("gemini", k)] * (MINIMAL_OUT_FACTOR if spec.get("thinking") == "minimal" else 1)
                usd += P.cost(r["tokens"], int(o), batch=True)
        out[arm] = usd * PAD
    return out


# ------------------------------------------------------------------ money

def cap_refusal(st: dict, arms: list[str], proj_usd: dict, cap_total: float, cap_gemini: float, gemini_left_inr: float) -> str | None:
    """Why these arms may not be submitted (None = allowed). Padded projections; spend so far counts."""
    new = sum(proj_usd[a] for a in arms) * FX
    new_g = sum(proj_usd[a] for a in arms if ARMS[a]["provider"] == "gemini") * FX
    if st.get("spent_inr", 0.0) + new > cap_total + 1e-9:
        return f"test cap: ₹{st.get('spent_inr', 0.0):.2f} spent + ₹{new:.2f} projected > ₹{cap_total:.0f}"
    if st.get("gemini_spent_inr", 0.0) + new_g > cap_gemini + 1e-9:
        return f"Gemini share: ₹{st.get('gemini_spent_inr', 0.0):.2f} spent + ₹{new_g:.2f} projected > ₹{cap_gemini:.0f}"
    if new_g > gemini_left_inr + 1e-9:
        return f"Gemini balance: ₹{new_g:.2f} projected > ₹{gemini_left_inr:.2f} left on the ledger"
    return None


def gemini_left_inr() -> float:
    from backend.app.extraction.spend_ledger import SpendLedger
    return float(SpendLedger.load().snapshot()["remaining_inr"])


# ------------------------------------------------------------------ scoring (pure)

def view(plan: dict, arm: str) -> dict:
    """The plan as the test-2 scorer reads it, with this arm's extraction requests as set A."""
    ext = "A" if ARMS[arm]["provider"] == "anthropic" else "AG"
    return {"reqs": [{**r, "set": "A"} for r in plan["reqs"] if r["set"] == ext]
            + [r for r in plan["reqs"] if r["set"] in ("B", "C")]}


def score_candidate(plan: dict, arm: str, raw_c: dict, raw_base: dict, repo: Path) -> dict:
    """The 7 test-2 bars, candidate in the test-2 'haiku' slot, baseline in the 'gemini' slot (baseline set A is
    its stored production extraction)."""
    return T2.score(view(plan, arm), raw_c, raw_base, repo, schema=H)


def _usage_tokens(u: dict) -> tuple[int, int]:
    if "input_tokens" in u or "output_tokens" in u:
        return int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
    return (int(u.get("promptTokenCount") or 0),
            int(u.get("candidatesTokenCount") or 0) + int(u.get("thoughtsTokenCount") or 0))


def per_paper(plan: dict, arm: str, usage: dict[str, dict]) -> dict:
    """Measured extraction (set A) and study-design (set B) tokens per paper, by input source."""
    from backend.app.extraction import pricing as P
    cfg = M.config()
    out: dict = {}
    ext = "A" if ARMS[arm]["provider"] == "anthropic" else "AG"
    for sname, s in (("extraction", ext), ("studydesign", "B")):
        agg: dict[str, dict[str, list]] = {}
        for r in plan["reqs"]:
            if r["set"] != s or r["key"] not in usage:
                continue
            i, o = _usage_tokens(usage[r["key"]])
            p = agg.setdefault(r["src"], {}).setdefault(r["paper_id"], [0, 0])
            p[0] += i
            p[1] += o
        out[sname] = {}
        for src, papers in agg.items():
            n = len(papers)
            i = sum(v[0] for v in papers.values()) / n
            o = sum(v[1] for v in papers.values()) / n
            usd = M.request_cost_usd(i, o, cfg) if ARMS[arm]["provider"] == "anthropic" else P.cost(i, o, batch=True)
            out[sname][src] = {"papers": n, "in": round(i), "out": round(o), "usd": usd}
    return out


def baseline_extraction_per_paper(plan: dict) -> dict:
    """Baseline extraction is not re-run (its stored production run is the comparison): input from the plan's
    whole-paper prompts, output 3,268 tokens/paper from the production ledger."""
    from backend.app.extraction import pricing as P
    out = {}
    for src in ("abstract", "fulltext"):
        t = [r["tokens"] for r in plan["reqs"] if r["set"] == "AG" and r["src"] == src]
        if t:
            i = sum(t) / len(t)
            out[src] = {"papers": len(t), "in": round(i), "out": BASE_OUT_A, "usd": P.cost(i, BASE_OUT_A, batch=True)}
    return out


def cost_5000(ext: dict) -> dict:
    """Padded 4,411-new-paper extraction cost: the standard full-text share and the contested-only variant."""
    if "abstract" not in ext:
        return {}
    ft = ext.get("fulltext", ext["abstract"])
    f = lambda share: NEW_PAPERS * ((1 - share) * ext["abstract"]["usd"] + share * ft["usd"]) * PAD  # noqa: E731
    return {"standard_usd": f(FT_SHARE), "contested_only_usd": f(FT_SHARE_CONTESTED)}


def winner(results: dict) -> tuple[str, str]:
    """Pre-registered rule: the cheapest candidate that passes all 7 bars; if none passes, the baseline."""
    for c in CANDIDATES:
        r = results.get(c)
        if r and r.get("verdict") == "PASS":
            return c, f"{c} passes all 7 bars and is the cheapest candidate that does"
    if "gemini_minimal" not in results and results.get("haiku_medium", {}).get("verdict") == "FAIL":
        return "baseline", "no candidate has passed: Haiku failed and the cost-saver has not run (see below)"
    return "baseline", "no candidate passes all 7 bars"


def verdict_md(results: dict, cost: dict, c5000: dict, note: str | None) -> str:
    w, why = winner(results)
    L = ["# Test 3: cheapest setup that matches Gemini (default thinking)", "",
         f"Scored automatically by committed code (`tools/qa/test3.py`) against `docs/test3-preregistration.md`. "
         f"Prompt `{H.PROMPT_VERSION}` ({H.PROMPT_HASH}) for every arm.", "",
         f"## WINNER: **{w}** ({why})", ""]
    for c in CANDIDATES:
        r = results.get(c)
        if not r:
            L += [f"## {c}: not run", "", note or "not needed: a cheaper candidate passed", ""]
            continue
        L += [f"## {c} vs baseline: **{r['verdict']}**", "", "| bar | met | numbers (candidate vs baseline) |", "|:--|:--|:--|"]
        for name, b in r["bars"].items():
            nums = json.dumps(b["numbers"], default=str).replace('"haiku"', '"candidate"').replace('"gemini"', '"baseline"')
            L.append(f"| {name} | {'met' if b['met'] else 'NOT met'} | {nums}{' (' + b['note'] + ')' if b.get('note') else ''} |")
        L.append("")
    L += ["## Test cost", "", f"Total ₹{cost['spent_inr']:.2f} (Gemini ₹{cost['gemini_spent_inr']:.2f}, Anthropic "
          f"₹{cost['spent_inr'] - cost['gemini_spent_inr']:.2f}). Errored requests: "
          + (", ".join(f"{a} {n}" for a, n in cost.get("errored", {}).items()) or "none"), "",
          "## 5,000-paper extraction cost (4,411 new papers, padded x1.5)", "",
          "| setup | abstract paper (tokens) | full-text paper (tokens) | standard (30.7% full text) | abstract-only except contested (10.1%) |",
          "|:--|--:|--:|--:|--:|"]
    for a in ("haiku_medium", "gemini_minimal", "baseline"):
        x = c5000.get(a)
        if not x or not x.get("cost"):
            L.append(f"| {a} | not measured | | | |")
            continue
        e, c = x["per_paper"], x["cost"]
        cell = lambda s: f"{e[s]['in']:,} in / {e[s]['out']:,} out" if s in e else "-"  # noqa: E731
        L.append(f"| {a}{' (output from production ledger)' if a == 'baseline' else ''} | {cell('abstract')} | "
                 f"{cell('fulltext')} | ₹{c['standard_usd'] * FX:,.0f} | ₹{c['contested_only_usd'] * FX:,.0f} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ dispatch

def _save(st: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))


def _res_path(arm: str) -> Path:
    return OUT / f"results_{arm}.jsonl"


def _load(arm: str) -> tuple[dict, dict]:
    raw, use = {}, {}
    p = _res_path(arm)
    if p.exists():
        for line in p.read_text().splitlines():
            d = json.loads(line)
            raw[d["key"]], use[d["key"]] = d["text"], d.get("usage") or {}
    return raw, use


def submit(plan: dict, st: dict, arm: str) -> None:
    from backend.app.extraction import batch_client
    if st.get(f"{arm}_batch"):
        return
    reqs = arm_reqs(plan, arm)
    spec = ARMS[arm]
    if spec["provider"] == "anthropic":
        sch = T2.schemas()
        hb = A.AnthropicBatchClient()
        b = hb._client().messages.batches.create(requests=[
            {"custom_id": A._custom_id(r["key"]), "params": A.request_params(r["prompt"], sch[r["set"]], effort=spec["effort"])}
            for r in reqs])
        st.update({f"{arm}_batch": b.id, f"{arm}_keys": {A._custom_id(r["key"]): r["key"] for r in reqs}})
    else:
        gb = batch_client.GeminiBatchClient(model_name=GEMINI)
        st[f"{arm}_batch"] = gb.submit({r["key"]: r["prompt"] for r in reqs}, display_name=f"test3-{arm}",
                                       thinking_level=spec.get("thinking"), max_output_tokens=MAX_OUT)
    st[f"{arm}_n"] = len(reqs)
    _save(st)
    print(f"{arm}: batch submitted, {len(reqs)} requests", flush=True)


def collect(st: dict, arm: str) -> None:
    """Wait for the arm's batch, bill its ledger once, write its results."""
    from backend.app.extraction import batch_client
    if st.get(f"{arm}_recorded"):
        return
    if ARMS[arm]["provider"] == "anthropic":
        hb = A.AnthropicBatchClient()
        job = hb.wait(st[f"{arm}_batch"], poll_interval_s=60)
        if not job.done:
            raise SystemExit(f"{arm} batch not finished; re-run the same command (nothing is paid twice)")
        res = hb.results_with_usage(job, key_of=lambda c: st[f"{arm}_keys"].get(c, c))
        inr = M.record_batch(res, stage=f"test3_{arm}", model=A.cache_model_id()) * FX
    else:
        gb = batch_client.GeminiBatchClient(model_name=GEMINI)
        job = gb.wait(st[f"{arm}_batch"], poll_interval_s=60)
        if not job.done:
            raise SystemExit(f"{arm} batch not finished; re-run the same command (nothing is paid twice)")
        res = gb.results_with_usage(job) if job.succeeded else {}
        inr = batch_client.record_batch_usage(res, stage=f"test3_{arm}", model=GEMINI)
        st["gemini_spent_inr"] = st.get("gemini_spent_inr", 0.0) + inr
    with _res_path(arm).open("w") as fh:
        for k in sorted(res):
            fh.write(json.dumps({"key": k, "text": res[k][0], "usage": res[k][1]}) + "\n")
    st["spent_inr"] = st.get("spent_inr", 0.0) + inr
    st[f"{arm}_inr"] = inr
    st[f"{arm}_recorded"] = True
    _save(st)


def dispatch(plan: dict, proj: dict, cap_total: float = CAP_TOTAL, cap_gemini: float = CAP_GEMINI) -> int:
    from backend.app.extraction import spend_gate
    st = json.loads(STATE.read_text()) if STATE.exists() else {"spent_inr": 0.0, "gemini_spent_inr": 0.0}
    stage1 = ["haiku_medium", "baseline"]
    if not st.get("haiku_medium_batch"):
        why = cap_refusal(st, stage1, proj, cap_total, cap_gemini, gemini_left_inr())
        if why:
            raise SystemExit(f"REFUSED, nothing submitted: {why}")
        M.guard(proj["haiku_medium"] + 0.002, pay=True, cap_inr=cap_total - st["spent_inr"])
        spend_gate.preflight(stage="test3_baseline", projected_inr=proj["baseline"] / PAD * FX,
                             n_calls=len(arm_reqs(plan, "baseline")), multiplier=PAD)
        pf = A.preflight_formats(A.AnthropicBatchClient()._client(), T2.schemas())
        billed = {f"test3_preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}
        if billed:
            st["spent_inr"] += M.record_batch(billed, stage="test3_preflight", model=A.cache_model_id(), price_mult=2.0) * FX
            _save(st)
        bad = {k: e for k, (e, _u) in pf.items() if e}
        if bad:
            raise SystemExit(f"format pre-flight REFUSED, nothing submitted: {bad}")
        print("format pre-flight: all 3 formats accepted", flush=True)
    for arm in stage1:
        submit(plan, st, arm)
    for arm in stage1:
        collect(st, arm)
    raw_b, _ = _load("baseline")
    results, note = {}, None
    raw_h, _ = _load("haiku_medium")
    results["haiku_medium"] = score_candidate(plan, "haiku_medium", raw_h, raw_b, REPO)
    print(f"haiku_medium: {results['haiku_medium']['verdict']}", flush=True)
    if results["haiku_medium"]["verdict"] == "FAIL":
        if not st.get("gemini_minimal_batch"):
            why = cap_refusal(st, ["gemini_minimal"], proj, cap_total, cap_gemini, gemini_left_inr())
            if why:
                note = (f"Haiku failed, so the cost-saver is next, but it was REFUSED and nothing was submitted for it: "
                        f"{why}. Pre-registered: to run it, raise the Gemini budget and re-run with --cap/--cap-gemini.")
            else:
                spend_gate.preflight(stage="test3_gemini_minimal", projected_inr=proj["gemini_minimal"] / PAD * FX,
                                     n_calls=len(arm_reqs(plan, "gemini_minimal")), multiplier=PAD)
                submit(plan, st, "gemini_minimal")
        if st.get("gemini_minimal_batch"):
            collect(st, "gemini_minimal")
            raw_m, _ = _load("gemini_minimal")
            results["gemini_minimal"] = score_candidate(plan, "gemini_minimal", raw_m, raw_b, REPO)
    return finish(plan, st, results, note)


def finish(plan: dict, st: dict, results: dict, note: str | None) -> int:
    c5000 = {}
    for arm in ("haiku_medium", "gemini_minimal"):
        if arm in results:
            pp = per_paper(plan, arm, _load(arm)[1])
            c5000[arm] = {"per_paper": pp["extraction"], "studydesign": pp["studydesign"], "cost": cost_5000(pp["extraction"])}
    be = baseline_extraction_per_paper(plan)
    c5000["baseline"] = {"per_paper": be, "studydesign": per_paper(plan, "baseline", _load("baseline")[1])["studydesign"],
                         "cost": cost_5000(be)}
    errored = {a: st[f"{a}_n"] - len(_load(a)[0]) for a in ARMS if st.get(f"{a}_recorded")}
    cost = {"spent_inr": st.get("spent_inr", 0.0), "gemini_spent_inr": st.get("gemini_spent_inr", 0.0), "errored": errored}
    w, why = winner(results)
    SCORES.write_text(json.dumps({"results": results, "cost": cost, "cost_5000": c5000, "winner": w, "why": why,
                                  "note": note}, indent=1, default=str) + "\n")
    md = verdict_md(results, cost, c5000, note)
    VERDICT_MD.write_text(md)
    print(md, flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pay", action="store_true", help="the dispatch (spends money)")
    ap.add_argument("--cap", type=float, default=CAP_TOTAL, help="test-3 total cap in ₹ (pre-registered 200)")
    ap.add_argument("--cap-gemini", type=float, default=CAP_GEMINI, help="Gemini share in ₹ (pre-registered 150)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if PLAN.exists():
        plan = json.loads(PLAN.read_text())
    else:
        plan = build_plan(json.loads(T2.PLAN1.read_text()))
        PLAN.write_text(json.dumps(plan))
    proj = project(plan)
    papers = [r for r in plan["reqs"] if r["set"] == "B"]
    ft = sum(r["src"] == "fulltext" for r in papers)
    print(f"sample: {len(papers)} held-out papers ({ft} full text) + {sum(r['set'] == 'C' for r in plan['reqs'])} audited pairs; "
          f"prompt {H.PROMPT_VERSION} {H.PROMPT_HASH}", flush=True)
    print("projected, padded x1.5: " + ", ".join(f"{k} ₹{v * FX:.2f} ({len(arm_reqs(plan, k))} requests)" for k, v in proj.items())
          + f"; stage 1 (Haiku + baseline) ₹{(proj['haiku_medium'] + proj['baseline']) * FX:.2f} of ₹{a.cap:.0f}; "
          f"Gemini left on ledger ₹{gemini_left_inr():.2f}", flush=True)
    if not a.pay:
        if not SAMPLE.exists():
            SAMPLE.write_text(json.dumps(sample_record(plan), indent=1) + "\n")
            print(f"sample written to {SAMPLE.relative_to(REPO)} (commit it)")
        print("free run: nothing submitted. Dispatch with --pay.")
        return 0
    check_sample(plan, json.loads(SAMPLE.read_text()))
    return dispatch(plan, proj, a.cap, a.cap_gemini)


if __name__ == "__main__":
    raise SystemExit(main())
