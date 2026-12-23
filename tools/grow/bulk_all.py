"""One resumable command that takes the collection to config/bulk_grow.json target_total. Run it, and re-run until it
says DONE:

  .venv/bin/python tools/grow/bulk_all.py --pay          # everything; waits for its own batches
  .venv/bin/python tools/grow/bulk_all.py --retrieve     # free: only the OpenAlex retrieval of the first pass
  .venv/bin/python tools/grow/bulk_all.py --dry-run      # free: where it stands and what is left to pay

Order: retry the unreadable pair checks -> new-library gate (blind self-audit >= 80%, else skipped and a reserve takes
its place) -> passes of retrieval + Haiku extraction (validation gate on) until the target or every search is dry ->
pair checks for the new libraries only, within the money left -> artifact pre-sort -> audit queue
(data/review/bulk_audit_queue.json) -> new libraries marked built.

Money: one cap (bulk_all.cap_inr) over everything this command pays, read from the Anthropic ledger since its first
start; it stops before a submission that would not fit. State: data/bulk/all/ (every submit is checkpointed; a batch is
submitted and billed once). Nothing is published here; new disagreements stay Pending review.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "tools" / "grow")]

import bulk_grow as B  # noqa: E402
import bulk_pairs as P  # noqa: E402

CFG = B.CFG
ALL = CFG["bulk_all"]
STATE_DIR = REPO / "data" / "bulk" / "all"
QUEUE = REPO / "data" / "review" / "bulk_audit_queue.json"
REPORT = REPO / "docs" / "runs" / "bulk-all.md"
FROZEN_PAPERS = 113                    # llm-calibration (frozen; its corpus is not in data/domains)
PAIR_OUT_TOKENS = 170                  # highest per-library mean measured on 2026-12-21 (121 to 170)
PAIR_PAD = 1.15
POLL_S = 60
TOP_UP_EXTRA = 25                      # later passes ask for a few more than the gap: some papers sit in two libraries


class Stop(SystemExit):
    """A gate or the cap: the run ends here, resumable."""


def say(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M}] {msg}", flush=True)


# ------------------------------------------------------------------ state, money, counts

def load_state() -> dict:
    return B._read(STATE_DIR / "state.json", {"done": {}, "passes": {}, "exhausted": []})


def save(st: dict) -> None:
    B._write(STATE_DIR / "state.json", st)


def spent_inr(st: dict) -> float:
    from backend.app.extraction import anthropic_money as M
    if not st.get("started_ts"):
        return 0.0
    return sum(float(e["cost_usd"]) for e in M._entries() if float(e["ts"]) >= st["started_ts"]) * B.FX


def left_inr(st: dict) -> float:
    from backend.app.extraction import anthropic_money as M
    return min(ALL["cap_inr"] - spent_inr(st), M.remaining_usd() * B.FX)


def read_wids(slug: str) -> set[str]:
    """Papers of a library that have been read (an extraction exists). Pilot papers not extracted yet do not count."""
    p = REPO / "data" / "domains" / slug / "prelabelled.json"
    if not p.exists():
        return set()
    cache = REPO / "data" / "cache" / "extractions"
    return {e["wid"] for e in json.loads(p.read_text())["entries"]
            if any((cache / f"openalex_{e['wid']}").glob("*.json"))}


def audit_ok(slug: str) -> bool | None:
    p = REPO / "data" / "domains" / slug / "audit_result.json"
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    return bool(r["passes"]) and r["in_out_agreement"] >= r["required"] >= 0.8


def gate_new() -> tuple[list[str], dict[str, str]]:
    """(new libraries to build, {skipped: why}). Each failure is replaced by the next reserve that passes."""
    keep, skipped = [], {}
    for s in CFG["new_libraries"]:
        ok = audit_ok(s)
        if ok:
            keep.append(s)
        else:
            skipped[s] = "failed its blind self-audit" if ok is False else "no blind self-audit on file"
    for s in list(ALL["reserves"])[:]:
        if len(keep) >= len(CFG["new_libraries"]):
            break
        ok = audit_ok(s)
        if ok:
            keep.append(s)
        else:
            skipped[s] = "reserve: " + ("failed its blind self-audit" if ok is False else "no blind self-audit on file")
    return keep, skipped


def totals(libs: list[str]) -> tuple[dict[str, int], int]:
    """({library: papers read}, papers counted once across libraries, the frozen library included)."""
    w = {s: read_wids(s) for s in libs}
    return {s: len(x) for s, x in w.items()}, len(set().union(*w.values())) + FROZEN_PAPERS


# ------------------------------------------------------------------ 1. unreadable pair checks

def retry_pairs(st: dict) -> None:
    if st["done"].get("retries"):
        return
    n = 0
    for slug in CFG["deepen"]:
        f = STATE_DIR / f"retry-{slug}.json"
        if not f.exists():
            B._write(f, P.failed_pairs(slug))
        pairs = json.loads(f.read_text())
        if pairs and not st["done"].get(f"retry-{slug}"):
            n += len(pairs)
            check_pairs(st, f"retry-{slug}", slug, pairs)
    st["done"]["retries"] = True
    save(st)
    say(f"pair retries done ({n})")


def pair_cost_inr(prompts: dict[str, str]) -> float:
    from backend.app.extraction import anthropic_money as M
    cfg = M.config()
    return sum(M.request_cost_usd(B.est_tokens(t), PAIR_OUT_TOKENS, cfg) for t in prompts.values()) * B.FX * PAIR_PAD


def preflight_format(st: dict, name: str, schema: dict) -> None:
    """Compile an output format once before the first paid batch that uses it (about ₹0.03)."""
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    if st["done"].get(f"format-{name}"):
        return
    err, usage = A.preflight_formats(A.AnthropicBatchClient()._client(), {name: schema})[name]
    if usage:
        M.record_batch({f"bulk_all_preflight|{name}": ("", usage)}, stage="bulk_all_preflight", model=A.cache_model_id(),
                       price_mult=2.0)
    if err:
        raise Stop(f"STOPPED: output format {name} refused, nothing submitted: {err}")
    st["done"][f"format-{name}"] = True
    save(st)


def check_pairs(st: dict, key: str, slug: str, pairs: list[dict]) -> dict:
    """Submit (once), wait, bill (once), append verdicts."""
    from backend.app.extraction import anthropic_money as M
    sp = STATE_DIR / f"{key}.batch.json"
    if key.startswith("pairs-") and not sp.exists():               # not submitted yet: only unpaid pairs that fit
        sel = json.loads((STATE_DIR / "pairs.json").read_text())
        fit, room = [], left_inr(st)
        for p in P.todo(slug, pairs):
            room -= pair_cost_inr(P.prompts_for(slug, [p])[0])
            if room < 0:
                break
            fit.append(p)
        sel[slug]["pairs"] = pairs = fit
        B._write(STATE_DIR / "pairs.json", sel)
        if not pairs:
            st["done"][key] = {"pairs": 0}
            save(st)
            say(f"{key}: nothing left to check (already paid, or no money left)")
            return {}
    prompts, base = P.prompts_for(slug, pairs)
    if not sp.exists():
        cost = pair_cost_inr(prompts)
        if cost > left_inr(st):
            raise Stop(f"STOPPED at the cap: {key} needs ₹{cost:.2f}, ₹{left_inr(st):.2f} left")
        preflight_format(st, "pair", P.PAIR_SCHEMA)
        M.guard(cost / B.FX, pay=True, cap_inr=left_inr(st))
    while True:
        r = P.run_haiku(slug, prompts, base, sp, schema=P.PAIR_SCHEMA)
        if r["status"] == "collected":
            break
        time.sleep(POLL_S)
    st["done"][key] = {"pairs": len(pairs), **r["stats"]}
    save(st)
    say(f"{key}: {len(pairs)} pairs checked, {r['stats']}")
    return r


# ------------------------------------------------------------------ 2-4. retrieval and extraction passes

def one_pass(st: dict, n: int, new: list[str], *, cl, retrieve_only: bool = False) -> None:
    run = f"all-p{n}"
    libs = [s for s in CFG["deepen"] + new if s not in st["exhausted"]]
    ps = st["passes"].setdefault(str(n), {})
    if "alloc" not in ps:
        sizes, total = totals(CFG["deepen"] + new)
        supply = {s: v or 0 for s, v in supply_for(libs).items()}
        if not any(supply.values()):
            raise Stop("STOPPED: OpenAlex gave no supply counts (credit limit or network); re-run later")
        ps["alloc"] = B.allocate_by_supply(
            libs, {**{s: sizes[s] for s in libs}, "_rest": total - sum(sizes[s] for s in libs)}, supply,
            CFG["target_total"] + (TOP_UP_EXTRA if n > 1 else 0), new=set(new) if n == 1 else set(), new_min=CFG["new_min_papers"],
            contested=set(CFG["contested"]), weight=CFG["contested_weight"])
        save(st)
    alloc = {s: k for s, k in ps["alloc"].items() if k > 0}
    rp = B.run_dir(run) / "report.json"
    report = B._read(rp, {"run": run, "provider": CFG["provider"], "libraries": {}, "spent_usd": 0.0})
    report["preflight_ok"] = report.get("preflight_ok") or bool(st["done"].get("format-extraction"))
    while True:
        waiting = []
        for s in alloc:
            before = report["libraries"].get(s, {}).get("status")
            # submitted, not billed yet: read from the checkpoints, so a kill right after a submit cannot lose it
            report["committed_usd"] = {x: c.get("projected_usd", 0) * B.PAD for x in alloc
                                       if (c := B._read(B.run_dir(run) / f"{x}.json", {})).get("stage") == "submitted"}
            # this pass's cap = what is left overall + what this pass already billed (run_library subtracts that)
            cap = left_inr(st) + report["spent_usd"] * B.FX
            B.run_library(s, alloc[s], provider=CFG["provider"], cap_inr=cap, run=run, cl=cl, ref=dt.date.today(),
                          report=report, deep=True, pilot=n == 1 and s in new, retrieve_only=retrieve_only, pairing=False,
                          cache_dir=B.run_dir("all-p1") / "openalex_cache")
            lib = report["libraries"][s]
            report["spent_usd"] = sum(x.get("billed_usd", 0) for x in report["libraries"].values())
            B._write(rp, report)
            if report.get("preflight_ok") and not st["done"].get("format-extraction"):
                st["done"]["format-extraction"] = True
                save(st)
            if lib["status"] != before:
                say(f"pass {n} {s}: {lib['status']} (asked {alloc[s]}, found {lib.get('found', 0)}, "
                    f"added {lib.get('added', 0)}, not readable {len(lib.get('failed', []))})")
            if lib["status"].startswith("money rule"):
                raise Stop(f"STOPPED at the cap: {s}: {lib['status']}")
            if "paused" in lib["status"] or "blocked" in lib["status"]:
                raise Stop(f"STOPPED: {s}: {lib['status']}")
            if "kept 'planned'" in lib["status"]:
                raise Stop(f"STOPPED: {s}: OpenAlex errors ({lib['status']}); re-run")
            if lib["status"].startswith("batches running"):
                waiting.append(s)
        if retrieve_only or not waiting:
            break
        time.sleep(POLL_S)
    if retrieve_only:
        return
    for s in alloc:
        f = B._read(B.run_dir(run) / f"{s}.json", {}).get("funnel") or {}
        if f.get("exhausted") and s not in st["exhausted"] and report["libraries"][s].get("added", 0) < 5:
            st["exhausted"].append(s)
    ps["added"] = sum(l.get("added", 0) for l in report["libraries"].values())
    ps["done"] = True
    save(st)


def supply_for(libs: list[str]) -> dict[str, int | None]:
    """OpenAlex works matching each library's own seed filter (1 credit each)."""
    from backend.app.corpus.multi_domain_reason import DOMAINS
    return {p["slug"]: p["count"] for p in
            B.openalex_counts([{"slug": s, "query": s, "filter": DOMAINS[s].seed_filter} for s in libs])}


# ------------------------------------------------------------------ 5. pair checks, new libraries only

def ranked_pairs(slug: str) -> list[dict]:
    """Every topic-blocked claim pair, best word overlap (Jaccard) first. On the 65,217 pairs paid for on 2026-12-21 the
    top 30% by this order held 52% of the contradictions. Deterministic."""
    pairs = P.todo(slug, B.incremental_pairs(slug, [f"openalex:{w}" for w in read_wids(slug)]))
    terms: dict[str, set[str]] = {}
    for p in pairs:
        for cid, text in ((p["from"], p["a_text"]), (p["to"], p["b_text"])):
            terms.setdefault(cid, B.topic_terms(text))

    def overlap(p):
        a, b = terms[p["from"]], terms[p["to"]]
        return len(a & b) / len(a | b)
    return sorted(pairs, key=lambda p: (-overlap(p), p["from"], p["to"]))


def select_pairs(st: dict, new: list[str]) -> dict[str, dict]:
    """Choose once and store: each library's share of the money left follows its number of candidate pairs."""
    f = STATE_DIR / "pairs.json"
    if f.exists():
        return json.loads(f.read_text())
    cand = {s: ranked_pairs(s) for s in new if s in CFG["contested"] or s in ALL["reserves"]}
    n_all = sum(map(len, cand.values())) or 1
    budget = max(0.0, left_inr(st) - 5)                             # ₹5 kept back for rounding
    out = {}
    for s, pairs in cand.items():
        top = pairs[:int(len(pairs) * ALL["pair_max_share"])]
        cost = {k: pair_cost_inr({k: t}) for k, t in P.prompts_for(s, top)[0].items()} if top else {}
        room, take = budget * len(pairs) / n_all, []
        for p in top:
            room -= cost[f"{p['from']}||{p['to']}"]
            if room < 0:
                break
            take.append(p)
        out[s] = {"candidates": len(pairs), "pairs": take}
    B._write(f, out)
    return out


# ------------------------------------------------------------------ 6. artifact pre-sort and the audit queue

def write_queue(slugs: list[str]) -> dict[str, dict[str, int]]:
    """Every unaudited flag of these libraries: unfiltered first, then likely artifacts with their reasons."""
    from backend.app.api.contradiction_audit import attach_verdicts
    from backend.app.quality.artifact_filter import annotate
    out, counts = [], {}
    for s in slugs:
        p = REPO / "data" / "domains" / s / "reasoning" / "contradictions.json"
        items = json.loads(p.read_text())["items"] if p.exists() else []
        todo = [i for i in attach_verdicts(s, items) if i["audit"]["verdict"] == "unaudited"]

        def overlap(i):
            a, b = B.topic_terms(i["a_text"]), B.topic_terms(i["b_text"])
            return len(a & b) / (len(a | b) or 1)
        rows = annotate(sorted(todo, key=lambda i: (-overlap(i), i["from_claim_id"], i["to_claim_id"])))
        rows.sort(key=lambda r: bool(r["filter"]))
        counts[s] = {"flags": len(rows), "likely_artifact": sum(bool(r["filter"]) for r in rows)}
        out += [{"library": s, "status": "Pending review", **{k: r.get(k) for k in (
            "from_claim_id", "to_claim_id", "a_paper_id", "a_text", "b_paper_id", "b_text", "explanation", "filter")}}
            for r in rows]
    B._write(QUEUE, {"note": "Disagreements flagged by the machine and not yet audited by a person. 'filter' lists "
                             "deterministic hints (backend/app/quality/artifact_filter.py), never a verdict.",
                     "counts": counts, "items": out})
    return counts


# ------------------------------------------------------------------ main

def write_report(st: dict, new: list[str], skipped: dict[str, str], queue: dict | None) -> None:
    sizes, total = totals(CFG["deepen"] + new)
    sel = B._read(STATE_DIR / "pairs.json", {})
    L = ["# Bulk run to 5,000 (tools/grow/bulk_all.py)", "",
         f"Papers read, counted once across libraries: **{total:,}** of {CFG['target_total']:,}. "
         f"Anthropic spend: ₹{spent_inr(st):.2f} of ₹{ALL['cap_inr']}.", "",
         "| library | papers read | candidate pairs | pairs checked | flags to audit | of which likely artifact |",
         "|:--|--:|--:|--:|--:|--:|"]
    for s, n in sizes.items():
        q = (queue or {}).get(s, {})
        x = sel.get(s)
        L.append(f"| {s} | {n} | {x['candidates'] if x else ''} | {len(x['pairs']) if x else ''} | {q.get('flags', '')} | "
                 f"{q.get('likely_artifact', '')} |")
    L += ["", "Skipped: " + ("; ".join(f"{s} ({w})" for s, w in skipped.items()) or "none") + ".",
          "Search ran dry in: " + (", ".join(st["exhausted"]) or "none") + ".",
          "Pairs not checked stay unchecked and are never counted. ML fairness and the other existing libraries: no "
          "pair check for the papers added in this run. New papers are read from their abstracts by Claude Haiku 5.5 "
          "(medium effort) with the validation gate; study design is a separate stage."]
    REPORT.write_text("\n".join(L) + "\n")


def run(mode: str) -> int:
    from backend.app.api import registry
    st = load_state()
    new, skipped = gate_new()
    for s, w in skipped.items():
        say(f"skipped {s}: {w}")
    if not new:
        raise Stop("STOPPED: no new library passed its self-audit")
    libs = CFG["deepen"] + new
    if mode == "dry-run":
        sizes, total = totals(libs)
        proj = {s: l.get("projected_usd", 0) * B.FX * B.PAD for s, l in
                B._read(B.run_dir("all-p1") / "report.json", {"libraries": {}})["libraries"].items()}
        found = {s: B._read(B.run_dir("all-p1") / f"{s}.json", {}).get("found", 0) for s in libs}
        added = {s: len(B._read(B.run_dir("all-p1") / f"{s}.json", {}).get("added", [])) for s in libs}
        print(json.dumps({"papers_read": total, "sizes": sizes, "pass1_found": found, "pass1_added": added,
                          "after_pass1_at_most": total + sum(found.values()) - sum(added.values()),
                          "pass1_padded_inr": round(sum(proj.values()), 2), "spent_inr": round(spent_inr(st), 2),
                          "left_inr": round(left_inr(st), 2)}, indent=1))
        return 0
    B.require_openalex_key()
    cl = B.make_clients(CFG["provider"], set())
    if mode == "retrieve":
        one_pass(st, 1, new, cl=cl, retrieve_only=True)
        say("retrieval of pass 1 is on disk")
        return 0
    from backend.app.extraction import anthropic_client as A
    try:
        A.get_key()
    except A.AnthropicKeyMissing:
        raise Stop(f"STOPPED: {A.KEY_ENV} is not set in this terminal. Nothing was submitted.") from None
    if not st.get("started_ts"):
        st["started_ts"] = time.time()
        save(st)
    retry_pairs(st)
    for n in range(1, ALL["max_passes"] + 1):
        if st["passes"].get(str(n), {}).get("done"):
            continue
        if str(n) not in st["passes"] and (totals(libs)[1] >= CFG["target_total"] or
                                           set(st["exhausted"]) >= set(libs)):
            break
        one_pass(st, n, new, cl=cl)
        say(f"pass {n} done: {totals(libs)[1]:,} papers read, ₹{spent_inr(st):.2f} spent")
    for s, x in select_pairs(st, new).items():
        if x["pairs"] and not st["done"].get(f"pairs-{s}"):
            check_pairs(st, f"pairs-{s}", s, x["pairs"])
    queue = write_queue([s for s in libs if s != "ml-fairness"])
    for s in new:
        registry.set_status(s, "built")
    write_report(st, new, skipped, queue)
    total = totals(libs)[1]
    short = "" if total >= CFG["target_total"] else f" (short of {CFG['target_total']:,}: every search ran dry or max_passes reached)"
    say(f"DONE: {total:,} papers{short}, ₹{spent_inr(st):.2f} spent, "
        f"{sum(q['flags'] for q in queue.values())} flags to audit. Report: {REPORT.relative_to(REPO)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--pay", action="store_true")
    m.add_argument("--retrieve", action="store_true")
    m.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(STATE_DIR / "lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("bulk_all is already running") from None
        return run("pay" if a.pay else "retrieve" if a.retrieve else "dry-run")


if __name__ == "__main__":
    raise SystemExit(main())
