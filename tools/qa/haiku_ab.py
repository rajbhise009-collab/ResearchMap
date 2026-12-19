"""Haiku 5.5 vs Gemini A/B quality test — harness for docs/haiku-ab-preregistration.md.

  .venv/bin/python tools/qa/haiku_ab.py                 # FREE dry run (count_tokens only)
  .venv/bin/python tools/qa/haiku_ab.py --pay           # paid: one Haiku batch, capped at ₹150
  .venv/bin/python tools/qa/haiku_ab.py --score         # re-score collected results (free)

Dry run: builds every request exactly as the paid run sends it (same prompt
text as the stored Gemini run, structured-output schema, effort low), counts
input tokens with the free endpoint, splits any request over 90K tokens,
projects cost (padded) and writes docs/runs/haiku-ab-dryrun.md plus
data/qa/haiku/ab_plan.json.

--pay: refused unless the padded projection fits the quality-test cap
(config/money.json anthropic.quality_test_cap_inr) and the Anthropic
account's remaining money. Submits ONE batch (state in
data/qa/haiku/ab_state.json; an existing batch is resumed, never paid twice),
waits, bills the Anthropic ledger once, stores raw answers
(data/qa/haiku/ab_results.jsonl) and scores them against the stored Gemini
outputs (docs/runs/haiku-ab-results.md). Errored requests are reported.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import anthropic_client as A  # noqa: E402
from backend.app.extraction import anthropic_money as M  # noqa: E402
from backend.app.extraction.spend_ledger import FX_USD_TO_INR  # noqa: E402

OUT = REPO / "data" / "qa" / "haiku"
PLAN = OUT / "ab_plan.json"
STATE = OUT / "ab_state.json"
RESULTS = OUT / "ab_results.jsonl"
STATE_B2 = OUT / "ab_state_B2.json"          # amendment 3: set-B re-run (attempt 2)
RESULTS_B2 = OUT / "ab_results_B2.jsonl"
DRYRUN_MD = REPO / "docs" / "runs" / "haiku-ab-dryrun.md"
RESULTS_MD = REPO / "docs" / "runs" / "haiku-ab-results.md"
GEMINI = "gemini:gemini-3.6-flash"
SLUG_C = "ego-depletion"
PAD = 1.5                  # global padding on the projection
THINK_MULT = 2.0           # output = stored answer size x2 (answer + up to as much thinking)
ANSWER_P95 = {"A": 6000, "B": 900, "C": 150}   # fallbacks if token_fit has no output sample


# ---------------------------------------------------------------- requests

def _schemas() -> dict:
    from backend.app.models import PaperExtraction
    from backend.app.studydesign import extract as SD
    sd = A.answer_schema(SD.FIELDS)
    pair = {"type": "object", "properties": {"relationship": {"type": "string", "enum": ["contradicts", "supports", "none"]},
                                             "explanation": {"type": "string"}},
            "required": ["explanation", "relationship"], "additionalProperties": False}
    return {"A": A.strict_schema(PaperExtraction), "B": sd, "C": pair}


def _ext_path(pid: str, src: str, h: str) -> Path:
    from backend.app.extraction.cache import ExtractionCache
    return ExtractionCache()._key_path(pid, GEMINI, src, h)


def set_a() -> list[dict]:
    from backend.app.corpus.run_batch_corpus import MANIFEST, V11, _make_renderer, _paper_for, _paper_from_record
    rend = {s: _make_renderer(s) for s in ("abstract", "fulltext")}
    out = []
    for rec in json.loads(MANIFEST.read_text())["records"]:
        src = rec["input_source"]
        if not _ext_path(rec["paper_id"], src, V11.hash).exists():
            continue
        p = _paper_for(rec, {rec["paper_id"]: _paper_from_record(rec)})
        if p is None:
            continue
        out.append({"set": "A", "key": f"A|{p.id}", "paper_id": p.id, "src": src, "paper": p,
                    "prompt": rend[src]._render(p), "renderer": rend[src],
                    "gemini_file": str(_ext_path(p.id, src, V11.hash).relative_to(REPO))})
    return out


def set_b() -> list[dict]:
    from backend.app.studydesign import extract as SD
    pre = json.loads((REPO / "data/domains/ego-depletion/prelabelled.json").read_text())["entries"]
    out = []
    for e in pre:
        f = REPO / "data/studydesign/ego-depletion" / f"{e['wid']}.json"
        if not f.exists():
            continue
        stored = json.loads(f.read_text())
        if stored.get("prompt_hash") != SD.PROMPT_HASH:
            continue
        text, src = SD._paper_text(e)
        if src != stored["input_source"]:
            continue
        out.append({"set": "B", "key": f"B|{e['wid']}", "paper_id": stored["paper_id"], "src": src, "text": text,
                    "prompt": SD.render(e.get("title") or "", text, src), "gemini_file": str(f.relative_to(REPO))})
    return out


def set_c() -> tuple[list[dict], list[dict]]:
    from backend.app.corpus.multi_domain import DOMAINS
    from backend.app.corpus.multi_domain_reason import PAIR_PROMPT_MULTI
    dom = next(d for d in DOMAINS.values() if d.slug == SLUG_C)
    audit = json.loads((REPO / f"data/domains/{SLUG_C}/reasoning/contradiction_audit.json").read_text())["verdicts"]
    rows = [json.loads(line) for line in (REPO / f"data/domains/{SLUG_C}/reasoning/verdicts.jsonl").read_text().splitlines()
            if line.strip()]
    out, unmatched = [], []
    for i, v in enumerate(audit):
        def has(r, start):
            return r["a_text"].startswith(start) or r["b_text"].startswith(start)
        m = [r for r in rows if {r["a_paper_id"], r["b_paper_id"]} == {v["a_paper_id"], v["b_paper_id"]}
             and has(r, v["a_text_starts"]) and has(r, v["b_text_starts"])]
        if len(m) > 1:   # amendment 1, item 3: the audit covers flagged pairs; take the flagged row
            flagged = [r for r in m if r["relationship"] == "contradicts"]
            m = flagged if len(flagged) == 1 else m
        if len(m) != 1:
            unmatched.append({"i": i, "verdict": v["verdict"], "a": v["a_paper_id"], "b": v["b_paper_id"], "matches": len(m)})
            continue
        r = m[0]
        out.append({"set": "C", "key": f"C|{i}", "audit": v["verdict"], "gemini": r["relationship"],
                    "prompt": PAIR_PROMPT_MULTI.format(domain_name=dom.name, a_paper_id=r["a_paper_id"], a_text=r["a_text"],
                                                       b_paper_id=r["b_paper_id"], b_text=r["b_text"])})
    return out, unmatched


def _count(client, prompt: str, schema: dict) -> int:
    for attempt in range(8):
        try:
            return client.messages.count_tokens(**A.count_params(prompt, schema)).input_tokens
        except Exception as e:  # rate limit beyond SDK retries
            if "rate" not in str(e).lower() or attempt == 7:
                raise
            time.sleep(15)
    raise RuntimeError("unreachable")


def build_plan() -> dict:
    client = A.make_sdk_client(max_retries=10)
    schemas = _schemas()
    a, b = set_a(), set_b()
    c, unmatched = set_c()
    reqs = []
    # overhead of the extraction prompt with no paper text (for chunk sizing)
    for it in a:
        n = _count(client, it["prompt"], schemas["A"])
        if n <= A.CHUNK_LIMIT_TOKENS:
            reqs.append({**_slim(it), "tokens": n, "chunk": None})
            continue
        p = it["paper"]
        full = p.fulltext or ""
        blank = p.model_copy(update={"fulltext": "x"})
        overhead = _count(client, it["renderer"]._render(blank), schemas["A"])
        k = A.chunks_needed(n, n - overhead)
        while True:
            parts = A.chunk_text(full, k)
            prompts = [it["renderer"]._render(p.model_copy(update={"fulltext": t})) for t in parts]
            counts = [_count(client, q, schemas["A"]) for q in prompts]
            if max(counts) <= A.CHUNK_LIMIT_TOKENS:
                break
            k += 1
        for j, (q, t) in enumerate(zip(prompts, counts)):
            reqs.append({**_slim(it), "key": f"{it['key']}#{j}", "tokens": t, "chunk": [j, k], "prompt": q})
    for it in b:
        reqs.append({**_slim(it), "tokens": _count(client, it["prompt"], schemas["B"]), "chunk": None})
    for it in c:
        reqs.append({**_slim(it), "tokens": _count(client, it["prompt"], schemas["C"]), "chunk": None})
    return {"reqs": reqs, "unmatched_c": unmatched, "n": {"A": len(a), "B": len(b), "C": len(c)}}


def _slim(it: dict) -> dict:
    return {k: v for k, v in it.items() if k not in ("paper", "renderer")}


def project(plan: dict) -> dict:
    fit = OUT / "token_fit_summary.json"
    ans = dict(ANSWER_P95)
    if fit.exists():
        s = json.loads(fit.read_text())
        ans["A"] = s.get("stored_output_tokens_extraction", {}).get("p95", ans["A"])
        ans["B"] = s.get("stored_output_tokens_studydesign", {}).get("p95", ans["B"])
    cfg = M.config()
    tot_in = tot_out = usd = 0.0
    by_set = {}
    for r in plan["reqs"]:
        out_t = ans[r["set"]] * THINK_MULT
        c = M.request_cost_usd(r["tokens"], int(out_t), cfg)
        tot_in += r["tokens"]
        tot_out += out_t
        usd += c
        s = by_set.setdefault(r["set"], {"requests": 0, "input_tokens": 0, "output_tokens_est": 0, "usd": 0.0})
        s["requests"] += 1
        s["input_tokens"] += r["tokens"]
        s["output_tokens_est"] += int(out_t)
        s["usd"] += c
    worst = sum(M.request_cost_usd(r["tokens"], A.MAX_TOKENS, cfg) for r in plan["reqs"])
    return {"requests": len(plan["reqs"]), "input_tokens": int(tot_in), "output_tokens_est": int(tot_out),
            "usd": usd, "usd_padded": usd * PAD, "usd_worst_case": worst,
            "inr_worst_case": worst * FX_USD_TO_INR, "inr_padded": usd * PAD * FX_USD_TO_INR,
            "cap_inr": cfg["quality_test_cap_inr"], "max_request_tokens": max(r["tokens"] for r in plan["reqs"]),
            "over_100k": sum(r["tokens"] > A.PRICE_TIER_BOUNDARY for r in plan["reqs"]),
            "answer_tokens_assumed": ans, "by_set": by_set, "remaining_usd": M.remaining_usd(cfg)}


def write_dryrun(plan: dict, proj: dict) -> None:
    fits = proj["inr_padded"] <= proj["cap_inr"]
    chunked = sorted({r["paper_id"] for r in plan["reqs"] if r.get("chunk")})
    lines = [
        "# Haiku A/B — free dry run", "",
        f"Generated {time.strftime('%Y-%m-%d %H:%M %Z')} by `tools/qa/haiku_ab.py` (count_tokens only; no generation, no spend).",
        "Pre-registration: `docs/haiku-ab-preregistration.md`.", "",
        "| set | papers/pairs | requests | input tokens | output tokens (est.) | USD (unpadded) |",
        "|:--|--:|--:|--:|--:|--:|"]
    for s in ("A", "B", "C"):
        b = proj["by_set"].get(s, {})
        lines.append(f"| {s} | {plan['n'][s]} | {b.get('requests', 0)} | {b.get('input_tokens', 0):,} | "
                     f"{b.get('output_tokens_est', 0):,} | ${b.get('usd', 0):.4f} |")
    lines += ["",
              f"- Largest request: **{proj['max_request_tokens']:,} input tokens**; requests over 100K: **{proj['over_100k']}** "
              f"(every request is held under {A.CHUNK_LIMIT_TOKENS:,}).",
              f"- Papers split into chunks: {len(chunked)} {('(' + ', '.join(chunked) + ')') if chunked else ''}",
              f"- Output assumption: stored-answer p95 per set ({proj['answer_tokens_assumed']}) x{THINK_MULT:g} for thinking; "
              f"Haiku batch prices ${M.config()['batch_prices_usd_per_mtok']}.",
              f"- **Projected: ${proj['usd']:.4f} → padded x{PAD:g} ${proj['usd_padded']:.4f} = ₹{proj['inr_padded']:.2f}** "
              f"against the ₹{proj['cap_inr']} cap: **{'fits' if fits else 'DOES NOT FIT'}**. "
              f"Anthropic account remaining (ledger): ${proj['remaining_usd']:.2f}.",
              f"- **Hard ceiling** (every request uses all {A.MAX_TOKENS:,} max_tokens, thinking included; none over 100K): "
              f"${proj['usd_worst_case']:.4f} = ₹{proj['inr_worst_case']:.2f}. The guard checks the larger of this and the "
              "padded projection against the cap, so the cap holds however much Haiku thinks.",
              f"- Set C: {plan['n']['C']} of 23 audited pairs matched uniquely; unmatched (excluded): "
              f"{json.dumps(plan['unmatched_c'])}.",
              "- Set D (follow-up precision): not measurable — the 40 gold labels were never saved (see pre-registration).",
              "", "No sample shrink needed." if fits else
              "Does not fit: shrink set A (drop the largest full-text papers first) until the padded projection fits; re-run the dry run."]
    DRYRUN_MD.parent.mkdir(parents=True, exist_ok=True)
    DRYRUN_MD.write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------- paid run

def pay(plan: dict, proj: dict) -> None:
    facts = M.guard(max(proj["usd_padded"], proj["usd_worst_case"]), pay=True, cap_inr=float(M.config()["quality_test_cap_inr"]))
    print(f"money rule passed: {facts}", flush=True)
    schemas = _schemas()
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    batch = A.AnthropicBatchClient()
    if not st.get("batch_id"):
        reqs = [{"custom_id": A._custom_id(r["key"]), "params": A.request_params(r["prompt"], schemas[r["set"]])}
                for r in plan["reqs"]]
        b = batch._client().messages.batches.create(requests=reqs)
        st = {"batch_id": b.id, "submitted_at": time.time(), "n": len(reqs), "ledger_recorded": False,
              "projected_inr_padded": proj["inr_padded"], "keys": {A._custom_id(r["key"]): r["key"] for r in plan["reqs"]}}
        STATE.write_text(json.dumps(st, indent=1))
        print(f"submitted batch {b.id} ({len(reqs)} requests)", flush=True)
    job = batch.wait(st["batch_id"], poll_interval_s=60)
    if not job.done:
        raise SystemExit(f"batch {st['batch_id']} not finished; re-run the same command to collect it (nothing is paid twice)")
    res = batch.results_with_usage(job, key_of=lambda c: st["keys"].get(c, c))
    if not st.get("ledger_recorded"):
        usd = M.record_batch(res, stage="haiku_ab", model=A.cache_model_id())
        st["ledger_recorded"], st["billed_usd"] = True, usd
        STATE.write_text(json.dumps(st, indent=1))
        print(f"billed to Anthropic ledger: ${usd:.4f} (₹{usd * FX_USD_TO_INR:.2f})", flush=True)
    with RESULTS.open("w") as fh:
        for k in sorted(res):
            fh.write(json.dumps({"key": k, "text": res[k][0], "usage": res[k][1]}) + "\n")
    missing = sorted(set(st["keys"].values()) - set(res))
    print(f"results {len(res)}/{st['n']}; errored/expired {len(missing)}", flush=True)


def preflight_b2(sdk, schema: dict) -> None:
    """Compile the set-B format against the real API (amendment 3); record its
    tiny cost in the ledger at standard rates; stop before any batch if refused."""
    pf = A.preflight_formats(sdk, {"B_flat": schema})
    billed = {f"preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}
    if billed:
        M.record_batch(billed, stage="haiku_ab_preflight", model=A.cache_model_id(), price_mult=2.0)
    refused = {k: e for k, (e, _u) in pf.items() if e}
    if refused:
        raise SystemExit(f"format pre-flight REFUSED, nothing submitted: {refused}")
    print("format pre-flight: accepted by the API", flush=True)


def pay_b2(plan: dict) -> None:
    """Amendment 3: re-run ONLY set B, same prompts (from the paid plan), with the
    flat answer format. Order: money guard -> format pre-flight (aborts on any
    refusal) -> one batch (resumed, never paid twice) -> ledger once -> results."""
    from backend.app.studydesign import extract as SD
    reqs = [r for r in plan["reqs"] if r["set"] == "B"]
    schema = A.flat_answer_schema(SD.FIELDS)
    cfg = M.config()
    ans = json.loads((OUT / "token_fit_summary.json").read_text()).get("stored_output_tokens_studydesign", {}).get(
        "p95", ANSWER_P95["B"]) if (OUT / "token_fit_summary.json").exists() else ANSWER_P95["B"]
    proj = sum(M.request_cost_usd(r["tokens"], int(ans * THINK_MULT), cfg) for r in reqs) * PAD
    worst = sum(M.request_cost_usd(r["tokens"], A.MAX_TOKENS, cfg) for r in reqs) + 0.001   # + pre-flight
    facts = M.guard(max(proj, worst), pay=True, cap_inr=float(cfg["quality_test_cap_inr"]) - M.spent_usd() * FX_USD_TO_INR)
    print(f"money rule passed (cap = quality-test cap minus spend so far): {facts}", flush=True)
    st = json.loads(STATE_B2.read_text()) if STATE_B2.exists() else {}
    batch = A.AnthropicBatchClient()
    if not st.get("batch_id"):
        preflight_b2(batch._client(), schema)
        b = batch._client().messages.batches.create(requests=[
            {"custom_id": A._custom_id(r["key"]), "params": A.request_params(r["prompt"], schema)} for r in reqs])
        st = {"batch_id": b.id, "submitted_at": time.time(), "n": len(reqs), "ledger_recorded": False,
              "attempt": 2, "format": "flat (amendment 3)", "keys": {A._custom_id(r["key"]): r["key"] for r in reqs}}
        STATE_B2.write_text(json.dumps(st, indent=1))
        print(f"submitted set-B batch {b.id} ({len(reqs)} requests)", flush=True)
    job = batch.wait(st["batch_id"], poll_interval_s=60)
    if not job.done:
        raise SystemExit(f"batch {st['batch_id']} not finished; re-run the same command to collect it (nothing is paid twice)")
    res = batch.results_with_usage(job, key_of=lambda c: st["keys"].get(c, c))
    if not st.get("ledger_recorded"):
        usd = M.record_batch(res, stage="haiku_ab_b2", model=A.cache_model_id())
        st["ledger_recorded"], st["billed_usd"] = True, usd
        STATE_B2.write_text(json.dumps(st, indent=1))
        print(f"billed to Anthropic ledger: ${usd:.4f} (₹{usd * FX_USD_TO_INR:.2f})", flush=True)
    with RESULTS_B2.open("w") as fh:
        for k in sorted(res):
            fh.write(json.dumps({"key": k, "text": res[k][0], "usage": res[k][1]}) + "\n")
    print(f"set-B results {len(res)}/{st['n']}; errored/expired {st['n'] - len(res)}. No verdict.", flush=True)


def load_raw(results: Path = None, results_b2: Path = None) -> dict[str, str]:
    """Raw answers by key: the first attempt, with set-B answers taken from the
    amendment-3 re-run (list fields unflattened by its fixed rule)."""
    results = results or RESULTS
    results_b2 = results_b2 or RESULTS_B2
    raw = {}
    for f, b2 in ((results, False), (results_b2, True)):
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            if line.strip():
                d = json.loads(line)
                raw[d["key"]] = A.unflatten_answer(d["text"]) if b2 else d["text"]
    return raw


# ---------------------------------------------------------------- scoring

_TOK = re.compile(r"[a-z0-9]+")


def _toks(s: str) -> set:
    return set(_TOK.findall((s or "").lower()))


def _jac(a: str, b: str) -> float:
    x, y = _toks(a), _toks(b)
    return len(x & y) / len(x | y) if x | y else 1.0


def _match(xs: list[str], ys: list[str], thr: float = 0.5) -> list[tuple[int, int]]:
    pairs = sorted(((_jac(x, y), i, j) for i, x in enumerate(xs) for j, y in enumerate(ys)), reverse=True)
    ui, uj, out = set(), set(), []
    for s, i, j in pairs:
        if s < thr:
            break
        if i in ui or j in uj:
            continue
        ui.add(i)
        uj.add(j)
        out.append((i, j))
    return out


def _item_text(field: str, it: dict) -> str:
    return f"{it.get('name', '')} {it.get('description', '')}" if field == "methodologies" else it.get("text", "")


def _invented_numbers(ext: dict, source: str, year) -> tuple[int, int]:
    src = set(re.findall(r"\d+(?:\.\d+)?", source))
    n = bad = 0
    for c in ext.get("claims") or []:
        nums = [x for x in re.findall(r"\d+(?:\.\d+)?", c.get("text", "")) if x != str(year)]
        if not nums:
            continue
        n += 1
        bad += any(x not in src for x in nums)
    return bad, n


def score(plan: dict) -> dict:
    from backend.app.extraction.parse import enforce_compound_splitting
    from backend.app.models import PaperExtraction
    from backend.app.relationships.contradiction import parse_verdict
    from backend.app.studydesign import extract as SD
    raw = load_raw()
    reqs = plan["reqs"]
    out: dict = {}

    # ---- A: extraction
    by_paper: dict[str, list] = {}
    for r in reqs:
        if r["set"] == "A":
            by_paper.setdefault(r["paper_id"], []).append(r)
    valid = 0
    agree, type_agree, inv_h, inv_g = [], [], [0, 0], [0, 0]
    for pid, rs in by_paper.items():
        parts = []
        for r in sorted(rs, key=lambda r: (r.get("chunk") or [0])[0]):
            t = raw.get(r["key"])
            try:
                d = json.loads(t) if t else None
            except json.JSONDecodeError:
                d = None
            if not isinstance(d, dict) or d.get("paper_id") != pid:
                parts = None
                break
            parts.append(d)
        if not parts:
            continue
        merged = A.merge_extractions(parts) if len(parts) > 1 else parts[0]
        merged["extractor"], merged["extracted_at"] = A.cache_model_id(), "2026-12-19T00:00:00+00:00"
        try:
            h = enforce_compound_splitting(PaperExtraction.model_validate(merged)).model_dump(mode="json")
        except Exception:
            continue
        valid += 1
        g = json.loads((REPO / rs[0]["gemini_file"]).read_text())
        g = g.get("extraction", g)
        for f in ("claims", "limitations", "future_work", "methodologies"):
            xs = [_item_text(f, i) for i in h.get(f) or []]
            ys = [_item_text(f, i) for i in g.get(f) or []]
            m = _match(xs, ys)
            agree.append(1.0 if not xs and not ys else 2 * len(m) / (len(xs) + len(ys)))
            if f == "claims":
                type_agree += [h["claims"][i]["type"] == g["claims"][j]["type"] for i, j in m]
        prompt = "\n".join(r["prompt"] for r in rs)       # all chunks' text
        year = re.search(r"\b(19|20)\d\d\b", prompt)
        b1, n1 = _invented_numbers(h, prompt, year.group(0) if year else "")
        b2, n2 = _invented_numbers(g, prompt, year.group(0) if year else "")
        inv_h[0] += b1
        inv_h[1] += n1
        inv_g[0] += b2
        inv_g[1] += n2
    nA = len(by_paper)
    out["A"] = {"papers": nA, "valid_haiku": valid, "valid_rate_haiku": valid / nA if nA else None, "valid_rate_gemini": 1.0,
                "field_agreement": sum(agree) / len(agree) if agree else None,
                "claim_type_agreement": sum(type_agree) / len(type_agree) if type_agree else None,
                "invented_number_rate_haiku": inv_h[0] / inv_h[1] if inv_h[1] else 0.0,
                "invented_number_rate_gemini": inv_g[0] / inv_g[1] if inv_g[1] else 0.0,
                "claims_with_numbers": {"haiku": inv_h[1], "gemini": inv_g[1]}}

    # ---- B: study design
    reported = {"h": [0, 0], "g": [0, 0]}     # [quote found, attempted]
    rejected = {"h": [0, 0], "g": [0, 0]}     # [rejected, attempted]
    nr = {"h": [0, 0], "g": [0, 0]}           # [nr not contradicted, nr total]
    status_agree, value_agree, validB, nB = [], [], 0, 0
    quote_note = "the quoted sentence was not found in the paper text"
    for r in (r for r in reqs if r["set"] == "B"):
        nB += 1
        t = raw.get(r["key"])
        try:
            hs = SD.validate(t or "", paper_id=r["paper_id"], text=r["text"], source=r["src"], model=A.cache_model_id())
        except Exception:
            continue
        validB += 1
        gs = json.loads((REPO / r["gemini_file"]).read_text())["fields"]
        hf = {k: v.model_dump() for k, v in hs.fields.items()}
        for f in SD.FIELDS:
            h, g = hf.get(f, {}), gs.get(f, {})
            for who, x in (("h", h), ("g", g)):
                attempted = x.get("status") == "reported" or bool(x.get("note"))
                if attempted:
                    rejected[who][1] += 1
                    rejected[who][0] += bool(x.get("note"))
                if x.get("status") == "reported" or x.get("note") == quote_note:
                    reported[who][1] += 1
                    reported[who][0] += x.get("status") == "reported"
            for who, x, other in (("h", h, g), ("g", g, h)):
                if x.get("status") != "reported" and not x.get("note"):
                    nr[who][1] += 1
                    nr[who][0] += other.get("status") != "reported"
            status_agree.append(h.get("status") == g.get("status"))
            if h.get("status") == g.get("status") == "reported":
                hv, gv = str(h.get("value")), str(g.get("value"))
                value_agree.append(hv.lower() == gv.lower() if f in ("design", "result_direction", "sample_size")
                                   else _jac(hv, gv) >= 0.5)
    rate = lambda p: p[0] / p[1] if p[1] else None  # noqa: E731
    out["B"] = {"papers": nB, "valid_rate_haiku": validB / nB if nB else None, "valid_rate_gemini": 1.0,
                "faithfulness_haiku": rate(reported["h"]), "faithfulness_gemini": rate(reported["g"]),
                "invented_value_rate_haiku": rate(rejected["h"]), "invented_value_rate_gemini": rate(rejected["g"]),
                "not_reported_accuracy_haiku": rate(nr["h"]), "not_reported_accuracy_gemini": rate(nr["g"]),
                "status_agreement": sum(status_agree) / len(status_agree) if status_agree else None,
                "value_agreement_when_both_report": sum(value_agree) / len(value_agree) if value_agree else None}

    # ---- C: audited disagreements
    tally = {"h": {"genuine": [0, 0], "artifact": [0, 0], "duplicate": [0, 0]},
             "g": {"genuine": [0, 0], "artifact": [0, 0], "duplicate": [0, 0]}}
    validC = nC = 0
    for r in (r for r in reqs if r["set"] == "C"):
        nC += 1
        v = parse_verdict(raw.get(r["key"]) or "")
        if v is None:
            continue
        validC += 1
        for who, rel in (("h", v.relationship), ("g", r["gemini"])):
            ok = (rel == "contradicts") if r["audit"] in ("genuine", "duplicate") else (rel != "contradicts")
            tally[who][r["audit"]][1] += 1
            tally[who][r["audit"]][0] += ok

    def bal(t):
        g, a = rate(t["genuine"]), rate(t["artifact"])
        return (g + a) / 2 if g is not None and a is not None else None
    out["C"] = {"pairs": nC, "valid_rate_haiku": validC / nC if nC else None, "valid_rate_gemini": 1.0,
                "haiku": {k: v for k, v in tally["h"].items()}, "gemini": {k: v for k, v in tally["g"].items()},
                "balanced_accuracy_haiku": bal(tally["h"]), "balanced_accuracy_gemini": bal(tally["g"])}

    # ---- pass bar (pre-registered)
    def worse_by(h, g):
        return None if h is None or g is None else round((g - h) * 100, 1)
    checks = {
        "A valid-output (≤5 pts worse)": worse_by(out["A"]["valid_rate_haiku"], 1.0),
        "B valid-output (≤5 pts worse)": worse_by(out["B"]["valid_rate_haiku"], 1.0),
        "C valid-output (≤5 pts worse)": worse_by(out["C"]["valid_rate_haiku"], 1.0),
        "B not-reported accuracy (≤5 pts worse)": worse_by(out["B"]["not_reported_accuracy_haiku"], out["B"]["not_reported_accuracy_gemini"]),
        "C audited balanced accuracy (≤5 pts worse; original rule)": worse_by(out["C"]["balanced_accuracy_haiku"], out["C"]["balanced_accuracy_gemini"]),
        "B faithfulness (no worse)": worse_by(out["B"]["faithfulness_haiku"], out["B"]["faithfulness_gemini"]),
        "A invented numbers (no worse)": worse_by(out["A"]["invented_number_rate_gemini"], out["A"]["invented_number_rate_haiku"]),
        "B invented values (no worse)": worse_by(out["B"]["invented_value_rate_gemini"], out["B"]["invented_value_rate_haiku"]),
    }
    verdict = {}
    for k, d in checks.items():
        lim = 0.0 if "no worse" in k else 5.0
        verdict[k] = {"points_worse": d, "pass": (d is not None and d <= lim)}
    out["pass_bar"] = verdict
    out["passed"] = all(v["pass"] for v in verdict.values())
    return out


def write_results(res: dict) -> None:
    L = ["# Haiku A/B — results", "", "Scored by `tools/qa/haiku_ab.py` against `docs/haiku-ab-preregistration.md`.", "",
         "| check | points worse than Gemini | pass |", "|:--|--:|:--|"]
    for k, v in res["pass_bar"].items():
        L.append(f"| {k} | {v['points_worse']} | {'yes' if v['pass'] else 'NO'} |")
    L += ["", "**No verdict.** These are the original pre-registered metrics, reported only; amendment 1 "
          "(2026-12-20) sets the verdict rule (items 2, 3, 6) and no verdict is given before the owner's blind ratings.", "", "```json", json.dumps({k: res[k] for k in ('A', 'B', 'C')}, indent=1), "```",
          "", "Limits: some audits were done by AI (set C; follow-up labels); Gemini outputs are a reference, not truth; small n."]
    RESULTS_MD.write_text("\n".join(L) + "\n")
    (OUT / "ab_scores.json").write_text(json.dumps(res, indent=1) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pay", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--preflight-b", action="store_true", help="amendment 3: with --pay, compile the set-B format only")
    ap.add_argument("--rerun-b", action="store_true", help="amendment 3: with --pay, re-run set B only (flat format)")
    ap.add_argument("--dry-run", action="store_true", help="the default: free, count_tokens only")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.score:
        res = score(json.loads(PLAN.read_text()))
        write_results(res)
        print(json.dumps(res["pass_bar"], indent=1))
        return 0
    if a.preflight_b:
        if not a.pay:
            raise SystemExit("--preflight-b bills a few hundred tokens (~$0.0003): add --pay")
        from backend.app.studydesign import extract as SD
        M.guard(0.001, pay=True, cap_inr=float(M.config()["quality_test_cap_inr"]) - M.spent_usd() * FX_USD_TO_INR)
        preflight_b2(A.make_sdk_client(), A.flat_answer_schema(SD.FIELDS))
        return 0
    if a.rerun_b:
        if not a.pay:
            raise SystemExit("--rerun-b spends money: add --pay")
        pay_b2(json.loads(PLAN.read_text()))
        return 0
    if a.pay and a.dry_run:
        raise SystemExit("--pay and --dry-run together: pick one")
    if a.pay and PLAN.exists() and STATE.exists():
        plan = json.loads(PLAN.read_text())     # resume: the exact plan that was paid for
    else:
        plan = build_plan()
        PLAN.write_text(json.dumps(plan, indent=1) + "\n")
    proj = project(plan)
    write_dryrun(plan, proj)
    print(json.dumps({k: proj[k] for k in ("requests", "input_tokens", "max_request_tokens", "over_100k",
                                            "usd_padded", "inr_padded", "cap_inr")}, indent=1), flush=True)
    if not a.pay:
        print(f"dry run only (free). Wrote {DRYRUN_MD.relative_to(REPO)}", flush=True)
        return 0
    pay(plan, proj)
    try:
        res = score(plan)
        write_results(res)
    except Exception as e:  # raw answers are saved; scoring re-runs free with --score
        print(f"scoring failed ({type(e).__name__}); raw results are saved in {RESULTS.relative_to(REPO)}", flush=True)
    print("Results collected. NO VERDICT: amendment 1 (2026-12-20) decides the verdict only after the "
          "owner's blind ratings; the amended checks are scored next, free.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
