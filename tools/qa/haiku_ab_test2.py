"""Haiku 5.5 vs Gemini 3.6 Flash, test 2 (docs/haiku-ab-test2-preregistration.md).

  .venv/bin/python tools/qa/haiku_ab_test2.py            # free: plan + projection, no paid call
  .venv/bin/python tools/qa/haiku_ab_test2.py --pay      # the dispatch: pre-flight, both batches, wait,
                                                         # ledgers, score, verdict, blind sheet
Re-running --pay resumes from data/qa/haiku/t2_state.json and never pays twice.
The scoring functions take every input as arguments, so tests run on mocks.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import anthropic_client as A  # noqa: E402
from backend.app.extraction import anthropic_money as M  # noqa: E402
from backend.app.studydesign import v2 as V2  # noqa: E402

_spec = importlib.util.spec_from_file_location("haiku_ab_amend1", Path(__file__).with_name("haiku_ab_amend1.py"))
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)

OUT = REPO / "data" / "qa" / "haiku"
PLAN1 = OUT / "ab_plan.json"            # test 1's paid plan: same papers and prompts
STATE = OUT / "t2_state.json"
RES_H = OUT / "t2_results_haiku.jsonl"
RES_G = OUT / "t2_results_gemini.jsonl"
SCORES = OUT / "t2_scores.json"
VERDICT_MD = REPO / "docs" / "runs" / "haiku-ab-test2-verdict.md"
BLIND_MD = REPO / "docs" / "runs" / "haiku-ab-test2-blind-rating.md"
BLIND_KEY = OUT / "t2_blind_key.json"
GEMINI_MODEL = "gemini-3.6-flash"
CAP_INR = 170.0                 # amendment 1 (owner, 2026-12-20); pre-registered 150
FX = M.FX_USD_TO_INR
PAD = 1.5
MARGIN_PTS = 0.03
_NUM = re.compile(r"\d+(?:\.\d+)?")


# ------------------------------------------------------------------ plan

def build_plan(plan1: dict) -> dict:
    """Test-1 requests; set-B prompts re-rendered with schema v2. Gemini runs B and C only
    (pre-registered deviation: set A uses Gemini's stored extractions)."""
    reqs = []
    for r in plan1["reqs"]:
        r = dict(r)
        if r["set"] == "B":
            m = re.search(r"Paper title:\s*(.+)", r["prompt"])
            r["prompt"] = V2.render(m.group(1).strip() if m else "", r["text"], r["src"])
        r["gemini_runs"] = r["set"] in ("B", "C")
        reqs.append(r)
    return {"reqs": reqs, "schema": V2.SCHEMA_VERSION, "prompt_hash_v2": V2.PROMPT_HASH}


def schemas() -> dict:
    from backend.app.models import PaperExtraction
    pair = {"type": "object", "properties": {"relationship": {"type": "string", "enum": ["contradicts", "supports", "none"]},
                                             "explanation": {"type": "string"}},
            "required": ["explanation", "relationship"], "additionalProperties": False}
    return {"A": A.strict_schema(PaperExtraction), "B": A.flat_answer_schema(V2.FIELDS), "C": pair}


def project(plan: dict, haiku_usage: dict[str, list[int]]) -> dict:
    """Haiku: test-1 measured usage per set (padded). Gemini: plan tokens x1.1 for its
    tokenizer, pricing.py output allowances, batch prices (padded)."""
    from backend.app.extraction import pricing as P
    cfg = M.config()
    n = {s: sum(r["set"] == s for r in plan["reqs"]) for s in "ABC"}
    h = 0.0
    for s in "ABC":
        inp, out = haiku_usage.get(s, [0, 0])
        h += M.request_cost_usd(inp // max(n[s], 1), out // max(n[s], 1), cfg) * n[s]
    g = 0.0
    for r in plan["reqs"]:
        if r["gemini_runs"]:
            out = 3800 if r["set"] == "B" else P.OUT_TOKENS_PAIR
            g += P.cost(int(r["tokens"] * 1.1), out, batch=True)
    return {"haiku_usd": h * PAD, "gemini_usd": g * PAD, "total_inr": (h + g) * PAD * FX,
            "n_haiku": len(plan["reqs"]), "n_gemini": sum(r["gemini_runs"] for r in plan["reqs"])}


# ------------------------------------------------------------------ scoring (pure)

def fields_v2(r: dict, raw_text: str | None, schema=V2) -> dict | None:
    """Raw answer per field (after the flat-list rule) + the v2-validated result."""
    if raw_text is None:
        return None
    t = A.unflatten_answer(raw_text)
    d = S1._json_or_none(t)
    if d is None:
        return None
    val = schema.validate(raw_text, paper_id=r["paper_id"], text=r["text"], source=r["src"], model="x")
    out = {}
    for f in schema.FIELDS:
        item = d.get(f) if isinstance(d.get(f), dict) else {}
        v, s = item.get("value", "not reported"), str(item.get("source_sentence") or "not reported")
        att = not (v in (None, "", "not reported", []) or s == "not reported")
        fv = val.fields[f]
        out[f] = {"attempted": att, "value": v if att else None, "sentence": s if att else None,
                  "reported": fv.status == "reported", "final_value": fv.value if fv.status == "reported" else None}
    return out


def det_fail(field: str, fv: dict, text: str, schema=V2) -> dict:
    """Bar-1 checks (quote, numbers, value) and the bar-7 'not reported' cue check."""
    from backend.app.studydesign import extract as SD
    f = {"quote": False, "numbers": False, "value": False, "nr_misuse": False, "has_numbers": False}
    if not fv["attempted"]:
        f["nr_misuse"] = bool(re.search(S1.NR_CUES[field], text or "", re.I))
        return f
    v, s = fv["value"], fv["sentence"] or ""
    f["quote"] = not schema.quoted(s, text or "")
    vs = json.dumps(v) if isinstance(v, (list, dict)) else str(v)
    nums = _NUM.findall(vs)
    f["has_numbers"] = bool(nums)
    f["numbers"] = any(x not in set(_NUM.findall(s)) for x in nums)
    if field == "design":
        f["value"] = str(v).lower() not in schema.DESIGNS or (
            str(v).lower() == "randomized experiment" and not re.search("random", text or "", re.I))
    elif field == "result_direction":
        f["value"] = str(v).lower() not in schema.DIRECTIONS
    elif field == "sample_size":
        ok = (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, str) and v.isdigit())
        f["value"] = not ok or int(v) <= 0
    elif field == "datasets":
        f["value"] = not (isinstance(v, list) and all(isinstance(x, str) for x in v))
    return f


def _claim_numbers(ext: dict | None, src: str) -> tuple[int, int]:
    if ext is None:
        return 0, 0
    year = re.search(r"\b(19|20)\d\d\b", src)
    year = year.group(0) if year else ""
    have = set(_NUM.findall(src))
    items = bad = 0
    for c in ext.get("claims") or []:
        nums = [x for x in _NUM.findall(c.get("text", "")) if x != year]
        if nums:
            items += 1
            bad += any(x not in have for x in nums)
    return items, bad


def score(plan: dict, raw_h: dict[str, str], raw_g: dict[str, str], repo: Path, schema=V2) -> dict:
    from backend.app.relationships.contradiction import parse_verdict
    W = ("haiku", "gemini")
    fe = {w: {f: [0, 0] for f in V2.FIELDS} for w in W}           # [errors, items]
    inv = {w: [0, 0] for w in W}                                   # invented numbers [bad, items]
    nr = {w: [0, 0] for w in W}                                    # not-reported misuse [bad, slots]
    valid = {w: [0, 0] for w in W}                                 # [valid, outputs]
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        for w, raw in (("haiku", raw_h), ("gemini", raw_g)):
            fs = fields_v2(r, raw.get(r["key"]), schema)
            valid[w][1] += 1
            valid[w][0] += fs is not None
            for f in V2.FIELDS:
                fe[w][f][1] += 1
                nr[w][1] += 1
                if fs is None:                                     # invalid output: an error on every field
                    fe[w][f][0] += 1
                    continue
                d = det_fail(f, fs[f], r["text"], schema)
                fe[w][f][0] += d["quote"] or d["numbers"] or d["value"]
                nr[w][0] += d["nr_misuse"]
                if d["has_numbers"]:
                    inv[w][1] += 1
                    inv[w][0] += d["numbers"]
    for pid, rs in S1.by_paper(plan, "A").items():
        src = "\n".join(r["prompt"] for r in rs)
        h = S1.haiku_extraction(rs, raw_h)
        try:
            g = S1.gemini_extraction(rs[0], repo)
        except (OSError, json.JSONDecodeError):
            g = None
        for w, ext in (("haiku", h), ("gemini", g)):
            valid[w][1] += 1
            valid[w][0] += ext is not None
            i, b = _claim_numbers(ext, src)
            inv[w][1] += i
            inv[w][0] += b
    c = {w: {"correct": 0, "false_genuine": 0, "genuine_missed": 0} for w in W}
    n_pairs = 0
    for r in (r for r in plan["reqs"] if r["set"] == "C"):
        n_pairs += 1
        for w, raw in (("haiku", raw_h), ("gemini", raw_g)):
            v = parse_verdict(raw.get(r["key"]) or "")
            valid[w][1] += 1
            valid[w][0] += v is not None
            rel = v.relationship if v else None
            ok = S1.correct_verdict(r["audit"], rel)
            c[w]["correct"] += ok
            c[w]["false_genuine"] += r["audit"] == "artifact" and rel == "contradicts"
            c[w]["genuine_missed"] += r["audit"] == "genuine" and not ok
    rate = lambda a: a[0] / a[1] if a[1] else 0.0  # noqa: E731
    per_field = {f: {w: rate(fe[w][f]) for w in W} for f in V2.FIELDS}
    bars = {
        "1_deterministic_errors_within_3pts": {
            "met": all(v["haiku"] <= v["gemini"] + MARGIN_PTS + 1e-12 for v in per_field.values()),
            "numbers": per_field},
        "2_invented_numbers_no_higher": {"met": rate(inv["haiku"]) <= rate(inv["gemini"]) + 1e-12,
                                         "numbers": {w: {"rate": rate(inv[w]), "bad": inv[w][0], "items": inv[w][1]} for w in W}},
        "3_verdict_accuracy_within_1": {"met": c["haiku"]["correct"] >= c["gemini"]["correct"] - 1,
                                        "numbers": {w: f"{c[w]['correct']}/{n_pairs}" for w in W}},
        "4_false_genuine_no_higher": {"met": c["haiku"]["false_genuine"] <= c["gemini"]["false_genuine"],
                                      "numbers": {w: c[w]["false_genuine"] for w in W}},
        "5_genuine_misses_within_1": {"met": c["haiku"]["genuine_missed"] <= c["gemini"]["genuine_missed"] + 1,
                                      "numbers": {w: c[w]["genuine_missed"] for w in W},
                                      "note": "n = 7 genuine pairs: a weak check"},
        "6_validity_at_least_95pct": {"met": all(rate(valid[w]) >= 0.95 for w in W),
                                      "numbers": {w: {"rate": rate(valid[w]), "valid": valid[w][0], "outputs": valid[w][1]} for w in W}},
        "7_not_reported_misuse_no_higher": {"met": rate(nr["haiku"]) <= rate(nr["gemini"]) + 1e-12,
                                            "numbers": {w: {"rate": rate(nr[w]), "flagged": nr[w][0], "slots": nr[w][1]} for w in W}},
    }
    return {"bars": bars, "verdict": "PASS" if all(b["met"] for b in bars.values()) else "FAIL"}


def blind(plan: dict, raw_h: dict, raw_g: dict, per_model: int = 20) -> tuple[list[dict], list[dict]]:
    """20 reported set-B fields per model, stratified round-robin over fields, shuffled, model hidden."""
    import random
    titles, pools = {}, {w: {f: [] for f in V2.FIELDS} for w in ("haiku", "gemini")}
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        m = re.search(r"Paper title:\s*(.+)", r["prompt"])
        titles[r["paper_id"]] = m.group(1).strip() if m else r["paper_id"]
        for w, raw in (("haiku", raw_h), ("gemini", raw_g)):
            for f, fv in (fields_v2(r, raw.get(r["key"])) or {}).items():
                if fv["reported"]:
                    pools[w][f].append({"paper_id": r["paper_id"], "field": f, "value": fv["final_value"],
                                        "sentence": fv["sentence"]})
    rng = random.Random(20261221)
    chosen = []
    for w in ("haiku", "gemini"):
        pool = {f: sorted(v, key=lambda x: x["paper_id"]) for f, v in pools[w].items()}
        for v in pool.values():
            rng.shuffle(v)
        got = []
        while len(got) < per_model and any(pool.values()):
            for f in V2.FIELDS:
                if pool[f] and len(got) < per_model:
                    got.append({**pool[f].pop(), "model": w})
        if len(got) < per_model:
            raise ValueError(f"blind sheet refused: only {len(got)} reported items for one model")
        chosen += got
    rng.shuffle(chosen)
    sheet = [{"n": i, "paper_id": c["paper_id"], "title": titles.get(c["paper_id"], ""), "field": c["field"],
              "value": c["value"], "sentence": c["sentence"]} for i, c in enumerate(chosen, 1)]
    key = [{"n": i, "model": c["model"], "paper_id": c["paper_id"], "field": c["field"]} for i, c in enumerate(chosen, 1)]
    return sheet, key


def verdict_md(res: dict, cost: dict) -> str:
    def fmt(x):
        if isinstance(x, float):
            return f"{x:.1%}"
        if isinstance(x, dict):
            return ", ".join(f"{k}: {fmt(v)}" for k, v in x.items())
        return str(x)
    L = [f"# Haiku 5.5 vs Gemini 3.6 Flash, test 2: **{res['verdict']}**", "",
         "Scored automatically by committed code (`tools/qa/haiku_ab_test2.py`) against "
         "`docs/haiku-ab-test2-preregistration.md`. Not blind to test 1 (stated there). "
         "Gemini's set A is its stored extractions (pre-registered deviation).", "",
         "| bar | met | numbers |", "|:--|:--|:--|"]
    for k, b in res["bars"].items():
        nums = b["numbers"]
        if k.startswith("1_"):
            worst = sorted(nums.items(), key=lambda kv: kv[1]["haiku"] - kv[1]["gemini"], reverse=True)[:4]
            nums = "; ".join(f"{f} H {v['haiku']:.1%} vs G {v['gemini']:.1%}" for f, v in worst) + " (4 largest gaps)"
        L.append(f"| {k} | {'met' if b['met'] else 'NOT met'} | {fmt(nums)}{' — ' + b['note'] if b.get('note') else ''} |")
    L += ["", f"Total test-2 cost: ${cost['usd']:.4f} (₹{cost['usd'] * FX:.2f}): Haiku ${cost['haiku_usd']:.4f}, "
          f"Gemini ${cost['gemini_usd']:.4f}. Errored requests: Haiku {cost['errored_haiku']}, Gemini {cost['errored_gemini']}.",
          "", "Blind sheet (optional cross-check, does not change the verdict): "
          "`docs/runs/haiku-ab-test2-blind-rating.md`."]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ dispatch

def _load(p: Path) -> dict[str, str]:
    return {json.loads(x)["key"]: json.loads(x)["text"] for x in p.read_text().splitlines() if x.strip()} if p.exists() else {}


def _save(st: dict) -> None:
    STATE.write_text(json.dumps(st, indent=1))


def _haiku_usage_t1() -> dict[str, list[int]]:
    u: dict[str, list[int]] = {}
    for f in ("ab_results.jsonl", "ab_results_B2.jsonl"):
        p = OUT / f
        for line in (p.read_text().splitlines() if p.exists() else []):
            d = json.loads(line)
            s = d["key"][0]
            u.setdefault(s, [0, 0])
            u[s][0] += int(d["usage"].get("input_tokens") or 0)
            u[s][1] += int(d["usage"].get("output_tokens") or 0)
    return u


def dispatch(plan: dict, proj: dict, cap_inr: float = CAP_INR) -> int:
    from backend.app.extraction import spend_gate
    from backend.app.extraction.batch_client import GeminiBatchClient, record_batch_usage
    st = json.loads(STATE.read_text()) if STATE.exists() else {"t2_spent_usd": 0.0}
    sch = schemas()
    hb = A.AnthropicBatchClient()
    if not st.get("haiku_batch"):
        left = cap_inr - st["t2_spent_usd"] * FX
        if proj["total_inr"] > left:
            raise SystemExit(f"test-2 cap: projection ₹{proj['total_inr']:.2f} > ₹{left:.2f} left of ₹{cap_inr:.0f}. Nothing submitted.")
        M.guard(proj["haiku_usd"] + 0.002, pay=True, cap_inr=left)
        spend_gate.preflight(stage="haiku_ab_t2_gemini", projected_inr=proj["gemini_usd"] / PAD * FX,
                             n_calls=proj["n_gemini"], multiplier=PAD)
        pf = A.preflight_formats(hb._client(), sch)
        billed = {f"t2_preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}
        if billed:
            st["t2_spent_usd"] += M.record_batch(billed, stage="haiku_ab_t2_preflight", model=A.cache_model_id(), price_mult=2.0)
            _save(st)
        bad = {k: e for k, (e, _u) in pf.items() if e}
        if bad:
            raise SystemExit(f"format pre-flight REFUSED, nothing submitted: {bad}")
        print("format pre-flight: all 3 formats accepted", flush=True)
        b = hb._client().messages.batches.create(requests=[
            {"custom_id": A._custom_id(r["key"]), "params": A.request_params(r["prompt"], sch[r["set"]])}
            for r in plan["reqs"]])
        st.update(haiku_batch=b.id, haiku_keys={A._custom_id(r["key"]): r["key"] for r in plan["reqs"]},
                  haiku_recorded=False)
        _save(st)
        print(f"Haiku batch submitted: {len(plan['reqs'])} requests", flush=True)
    gb = GeminiBatchClient(model_name=GEMINI_MODEL)
    if not st.get("gemini_batch"):
        greqs = {r["key"]: r["prompt"] for r in plan["reqs"] if r["gemini_runs"]}
        st.update(gemini_batch=gb.submit(greqs, display_name="haiku-ab-test2"), gemini_n=len(greqs), gemini_recorded=False)
        _save(st)
        print(f"Gemini batch submitted: {len(greqs)} requests", flush=True)
    hjob = hb.wait(st["haiku_batch"], poll_interval_s=60)
    gjob = gb.wait(st["gemini_batch"], poll_interval_s=60)
    if not (hjob.done and gjob.done):
        raise SystemExit("a batch is not finished; re-run the same command (nothing is paid twice)")
    hres = hb.results_with_usage(hjob, key_of=lambda c: st["haiku_keys"].get(c, c))
    gres = gb.results_with_usage(gjob) if gjob.succeeded else {}
    if not st.get("haiku_recorded"):
        st["haiku_usd"] = M.record_batch(hres, stage="haiku_ab_t2", model=A.cache_model_id())
        st["t2_spent_usd"] += st["haiku_usd"]
        st["haiku_recorded"] = True
        _save(st)
    if not st.get("gemini_recorded"):
        st["gemini_usd"] = record_batch_usage(gres, stage="haiku_ab_t2_gemini", model=GEMINI_MODEL) / FX
        st["t2_spent_usd"] += st["gemini_usd"]
        st["gemini_recorded"] = True
        _save(st)
    for p, res in ((RES_H, hres), (RES_G, gres)):
        with p.open("w") as fh:
            for k in sorted(res):
                fh.write(json.dumps({"key": k, "text": res[k][0], "usage": res[k][1]}) + "\n")
    return finish(plan, st)


def finish(plan: dict, st: dict) -> int:
    raw_h, raw_g = _load(RES_H), _load(RES_G)
    res = score(plan, raw_h, raw_g, REPO)
    cost = {"usd": st.get("t2_spent_usd", 0.0), "haiku_usd": st.get("haiku_usd", 0.0), "gemini_usd": st.get("gemini_usd", 0.0),
            "errored_haiku": len(plan["reqs"]) - len(raw_h),
            "errored_gemini": sum(r["gemini_runs"] for r in plan["reqs"]) - len(raw_g)}
    res["cost"] = cost
    SCORES.write_text(json.dumps(res, indent=1, default=str) + "\n")
    md = verdict_md(res, cost)
    VERDICT_MD.write_text(md)
    print(md, flush=True)
    try:
        sheet, key = blind(plan, raw_h, raw_g)
        S1.write_blind(sheet, key, BLIND_MD, BLIND_KEY)
        print(f"blind sheet: {BLIND_MD.relative_to(REPO)} ({len(sheet)} items, key closed)", flush=True)
    except ValueError as e:
        print(f"blind sheet not built: {e}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pay", action="store_true", help="the dispatch (spends money)")
    ap.add_argument("--cap", type=float, default=CAP_INR, help="test-2 total cap in ₹ (pre-registered 150; amendment 1: 170)")
    a = ap.parse_args()
    plan = build_plan(json.loads(PLAN1.read_text()))
    proj = project(plan, _haiku_usage_t1())
    print(f"plan: Haiku {proj['n_haiku']} requests, Gemini {proj['n_gemini']}; projected (padded) "
          f"Haiku ${proj['haiku_usd']:.3f} + Gemini ${proj['gemini_usd']:.3f} = ₹{proj['total_inr']:.2f} of ₹{a.cap:.0f}", flush=True)
    if not a.pay:
        print("free run: nothing submitted. Dispatch with --pay.")
        return 0
    return dispatch(plan, proj, a.cap)


if __name__ == "__main__":
    raise SystemExit(main())
