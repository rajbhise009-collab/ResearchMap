"""Test 4 (docs/test4-preregistration.md): the Token Pass models against our extractors, by Test 3's method and bars.

  .venv/bin/python tools/qa/test4.py          # free: sample, plan, share of the allowance; nothing is sent
  .venv/bin/python tools/qa/test4.py --go     # the real run. Refused unless config/tokenpass.json holds the owner's go
  .venv/bin/python tools/qa/test4.py --score  # free: score what has been answered so far

--go resumes: an answered request is never sent again. It stops cleanly at the 5-hour limit, on HTTP 402, 403 or 429, and if
any provider but token-pass answers. Answers live in data/qa/test4/ only: no library, cache or published file is touched.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import importlib.util
import json
import random
import re
import string
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import tokenpass_client as TP  # noqa: E402
from backend.app.studydesign import extract as SD  # noqa: E402
from backend.app.studydesign import hardened as H  # noqa: E402

_s = importlib.util.spec_from_file_location("test3_for_test4", Path(__file__).with_name("test3.py"))
T3 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T3)
T2, S1 = T3.T2, T3.S1

OUT = REPO / "data" / "qa" / "test4"
PLAN = OUT / "plan.json"                       # gitignored: holds paper text
SAMPLE = OUT / "sample.json"                   # committed: the 55 new papers and a hash of every prompt
SCORES = OUT / "scores.json"
VERDICT_MD = REPO / "docs" / "runs" / "test4-verdict.md"
SEED = 20261226
N_PAPERS, N_FULLTEXT = 55, 16                  # Test 3: 55 and 8
MARGIN = T2.MARGIN_PTS                         # Test 3's 3 points
CANDIDATES = ("deepseek/deepseek-v4.1-flash", "zai/glm-5.3", "zai/glm-5.4")    # smallest share of the allowance per paper first
PAIR_PROMPT = Path(__file__).with_name("pair_passages_v1.md").read_text()
PAIR_HASH = hashlib.sha256(PAIR_PROMPT.encode()).hexdigest()[:12]
NOT_SHOWN = "not in the text shown"
# output tokens per request, thinking included: Test 3's baseline means (B 3,409 and 6,060; C 596) and production extraction
OUT_TOKENS = {("A", "abstract"): 3300, ("A", "fulltext"): 4000, ("B", "abstract"): 3400, ("B", "fulltext"): 6100,
              ("C", None): 600, ("D", None): 1200}
PAD = 1.5
WORKERS = 4
MAX_FAILED = 3                                 # requests failing in a row before the run stops: something is wrong with all of them
SITTINGS, APART_S = 3, 3600                    # no answer in 3 sittings, each an hour or more after the last: an invalid answer


# ------------------------------------------------------------------ sample and plan (free, deterministic)

def used_before(plan1: dict, sample3: list[dict]) -> set[str]:
    """Every paper of tests 1 to 3, their pairs, and the papers named in the error notes the prompts were written from."""
    ids = T3.used_in_tests_1_2(plan1) | {r["paper_id"].split(":")[-1] for r in sample3}
    for f in ("docs/runs/test2-haiku-errors.md", "docs/runs/haiku-ab-test2-blind-rating.md"):
        p = REPO / f
        if p.exists():
            ids |= set(re.findall(r"\bW\d{4,}\b", p.read_text()))
    return ids


def pick_sample(used: set[str], library=None, stored=None, source_of=None, slugs=None) -> list[dict]:
    """Test 3's rule on papers never used before, with twice the full-text papers: same input for both sides, a stored
    production extraction by Gemini 3.6 Flash, seeded, round-robin over the libraries."""
    from backend.app.grow import core
    library = library or core._library
    stored = stored or T3.stored_extraction
    source_of = source_of or (lambda e: core._prompt_for(e)[1])
    slugs = slugs or core.grow_slugs()
    rng, queues, seen = random.Random(SEED), {}, set()
    for slug in slugs:
        ok = []
        for e in library(slug)[1]:
            flag = "fulltext" if e.get("input_source") == "fulltext" else "abstract"
            if e["wid"] in used or e["wid"] in seen or e.get("label") in ("off_domain", "excluded") or not e.get("abstract"):
                continue
            info, ext = stored(e["wid"], e.get("input_source"))
            if not ext or info.get("src") != flag or info.get("model") != T3.GEMINI or source_of(e) != flag:
                continue
            seen.add(e["wid"])
            ok.append({**e, "_src": flag, "_slug": slug, "_info": info})
        ok.sort(key=lambda e: e["wid"])
        rng.shuffle(ok)
        queues[slug] = ok
    chosen: list[dict] = []
    for src, want in (("fulltext", N_FULLTEXT), ("abstract", N_PAPERS)):
        qs = [[e for e in queues[s] if e["_src"] == src] for s in slugs]
        while len(chosen) < want and any(qs):
            for q in qs:
                if q and len(chosen) < want:
                    chosen.append(q.pop(0))
    return chosen


def committed_sample(papers: list[dict], library=None, stored=None) -> list[dict]:
    """The same 55 papers, looked up again. The libraries grow every week, so picking afresh later could pick others."""
    from backend.app.grow import core
    library, stored = library or core._library, stored or T3.stored_extraction
    entries = {(s, e["wid"]): e for s in {p["library"] for p in papers} for e in library(s)[1]}
    out = []
    for p in papers:
        e = entries.get((p["library"], p["paper_id"].split(":")[-1]))
        if e is None:
            raise SystemExit(f"REFUSED: {p['paper_id']} of the committed sample is no longer in {p['library']}")
        out.append({**e, "_src": p["src"], "_slug": p["library"], "_info": stored(e["wid"], e.get("input_source"))[0]})
    return out


def pair_prompt(sides: list[dict]) -> str:
    v = {}
    for s, x in zip("ab", sides):
        v |= {f"title_{s}": x.get("title") or "", f"year_{s}": x.get("year") or "year not known", f"claim_{s}": x["claim"],
              f"text_{s}": x["shown"], f"kind_{s}": x["kind"]}
    return string.Template(PAIR_PROMPT).safe_substitute(v)


def shown(claim: str, other: str, abstract: str, full: str | None) -> tuple[str, str]:
    """What the model may read of one paper: its abstract, and when its full text is here the three passages code picks
    (tools/launch/passages.py: the windows sharing the most rare words with the two findings)."""
    from tools.launch import disagreement_papers as D
    from tools.launch import passages as P
    parts = [abstract.strip()] if abstract and abstract.strip() else []
    ps = P.best(D.trim_references(full), claim, other) if full and len(full) >= D.MIN_CHARS else []
    return "\n\n".join(parts + [p["text"] for p in ps]), "abstract and passages from the full text" if ps else "abstract"


def audited_pairs(plan3: dict) -> list[dict]:
    """Set D: the 23 audited pairs again, this time with the papers' own text."""
    from backend.app.grow import core
    from backend.app.ingestion.fulltext import load_cached_fulltext
    entries = {e["wid"]: e for slug in core.grow_slugs() for e in core._library(slug)[1]}
    out = []
    for r in (r for r in plan3["reqs"] if r["set"] == "C"):
        found = re.findall(r"^Claim [AB] \(from paper openalex:(W\d+)\): (.*)$", r["prompt"], re.M)
        sides = []
        for (wid, claim), (_, other) in zip(found, found[::-1]):
            e = entries[wid]
            text, kind = shown(claim, other, e.get("abstract") or "", load_cached_fulltext(f"openalex:{wid}"))
            sides.append({"wid": wid, "title": e.get("title"), "year": e.get("year"), "claim": claim, "shown": text, "kind": kind})
        out.append(pair_request(f"D|{r['key'].split('|')[1]}|{PAIR_HASH}", sides, audit=r["audit"]))
    return out


def pair_request(key: str, sides: list[dict], **more) -> dict:
    from backend.app.extraction.rate_limiter import estimate_tokens
    q = pair_prompt(sides)
    return {"set": "D", "key": key, "prompt": q, "tokens": estimate_tokens(q), "shown": [s["shown"] for s in sides],
            "wids": [s["wid"] for s in sides], **more}


def build_plan() -> dict:
    """reqs3: Test 3's own requests (chunked extraction, study design, pairs). new: the same two stages on the 55 new papers.
    pairs: set D. Nothing about Test 3's requests changes: its stored answers are what the candidates are compared with."""
    if not T3.PLAN.exists() or not T2.PLAN1.exists():
        raise SystemExit("Test 3's plan is not in this checkout (gitignored: it holds paper text). Run this where data/qa/test3/plan.json is")
    plan3 = json.loads(T3.PLAN.read_text())
    sample3 = json.loads(T3.SAMPLE.read_text())
    T3.check_sample(plan3, sample3)
    plan1 = json.loads(T2.PLAN1.read_text())
    chosen = committed_sample(json.loads(SAMPLE.read_text())["papers"]) if SAMPLE.exists() else pick_sample(used_before(plan1, sample3))
    new = T3.build_plan({"reqs": []}, sample=chosen)
    return {"reqs3": [r for r in plan3["reqs"] if r["set"] in "ABC"], "new": [r for r in new["reqs"] if r["set"] in "AB"],
            "pairs": audited_pairs(plan3), "seed": SEED, "prompt_hash": H.PROMPT_HASH, "pair_prompt_hash": PAIR_HASH}


def requests(plan: dict) -> list[dict]:
    """Every request of one candidate, short ones first within a paper set, in a fixed order."""
    out = plan["reqs3"] + plan["new"] + plan["pairs"]
    assert len({r["key"] for r in out}) == len(out), "two requests share a key"
    return out


def record(plan: dict) -> dict:
    """What is committed before the run: the new papers, and a hash of every prompt, so nothing can change afterwards."""
    h = hashlib.sha256()
    for r in requests(plan):
        h.update(f"{r['key']}\0{r['prompt']}\0".encode())
    return {"seed": SEED, "prompts_sha256": h.hexdigest(), "requests": len(requests(plan)), "study_design_prompt": H.PROMPT_HASH,
            "pair_prompt": PAIR_HASH,
            "papers": [{k: r[k] for k in ("paper_id", "library", "src", "gemini_file")} for r in plan["new"] if r["set"] == "B"]}


def check_record(plan: dict, committed: dict) -> None:
    if record(plan) != committed:
        raise SystemExit("REFUSED: the plan differs from the committed data/qa/test4/sample.json; nothing sent")


def project(plan: dict, model: str, plan_name: str | None = None) -> dict:
    cfg = TP.config()
    if plan_name:
        cfg = {**cfg, "plan": plan_name}
    i = sum(r["tokens"] for r in requests(plan)) * PAD
    o = sum(OUT_TOKENS[(r["set"], r.get("src"))] for r in requests(plan)) * PAD
    return {"in": round(i), "out": round(o), "list_usd": TP.list_usd(model, i, o, cfg), "share": TP.share(model, i, o, cfg)}


# ------------------------------------------------------------------ scoring (pure)

def _plan(reqs: list[dict], sets: str) -> dict:
    return {"reqs": [r for r in reqs if r["set"] in sets]}


def numbers(res: dict, slot: str) -> dict:
    """One side's numbers out of a Test 3 score."""
    b = res["bars"]
    pick = lambda k: b[k]["numbers"][slot]  # noqa: E731
    return {"fields": {f: v[slot] for f, v in b["1_deterministic_errors_within_3pts"]["numbers"].items()},
            "invented": pick("2_invented_numbers_no_higher"), "correct": int(pick("3_verdict_accuracy_within_1").split("/")[0]),
            "false_genuine": pick("4_false_genuine_no_higher"), "missed": pick("5_genuine_misses_within_1"),
            "valid": pick("6_validity_at_least_95pct"), "misuse": pick("7_not_reported_misuse_no_higher")}


def compare(c: dict, base: dict) -> dict:
    """Test 3's seven bars with any stored result as the baseline (a test checks it agrees with Test 3's own scorer)."""
    eps = 1e-12
    return {"1_errors_within_3pts": all(c["fields"][f] <= base["fields"][f] + MARGIN + eps for f in base["fields"]),
            "2_invented_numbers": c["invented"]["rate"] <= base["invented"]["rate"] + eps,
            "3_correct_within_1": c["correct"] >= base["correct"] - 1,
            "4_false_genuine": c["false_genuine"] <= base["false_genuine"],
            "5_missed_within_1": c["missed"] <= base["missed"] + 1,
            "6_valid_95pct": c["valid"]["rate"] >= 0.95 and base["valid"]["rate"] >= 0.95,
            "7_not_reported_misuse": c["misuse"]["rate"] <= base["misuse"]["rate"] + eps}


def score_pairs(pairs: list[dict], raw: dict[str, str], gem: dict, hai: dict) -> dict:
    """Set D, for the second-read job only: right as often as the better stored extractor was, and quotes really in the text."""
    ok = missed = false = good = 0
    for r in pairs:
        a = parse_pair(raw.get(r["key"]), r["shown"])
        good += a is not None
        rel = a["relationship"] if a else None
        ok += S1.correct_verdict(r["audit"], rel)
        false += r["audit"] == "artifact" and rel == "contradicts"
        missed += r["audit"] == "genuine" and rel != "contradicts"
    n = len(pairs)
    return {"numbers": {"correct": f"{ok}/{n}", "false_genuine": false, "missed": missed, "usable": f"{good}/{n}"},
            "bars": {"correct": ok >= max(gem["correct"], hai["correct"]),
                     "false_genuine": false <= min(gem["false_genuine"], hai["false_genuine"]),
                     "missed": missed <= max(gem["missed"], hai["missed"]),
                     "usable_95pct": bool(n) and good / n >= 0.95}}


def parse_pair(raw: str | None, texts: list[str]) -> dict | None:
    """A usable second read: an allowed answer whose two quotes are word for word in the text that was shown. A quote may be
    missing only when the answer is none. Anything else is None: not usable, never repaired."""
    d = S1._json_or_none(raw) if raw else None
    if not isinstance(d, dict) or d.get("relationship") not in ("contradicts", "none"):
        return None
    for q, text in zip((d.get("quote_a"), d.get("quote_b")), texts):
        q = str(q or "").strip()
        if q.lower().rstrip(".") == NOT_SHOWN:
            if d["relationship"] == "contradicts":
                return None
        elif len(q) < 15 or not SD._quoted(q, text):
            return None
    return d


def score(plan: dict, raw: dict[str, str], raw_gem: dict[str, str], raw_hai: dict[str, str], repo: Path) -> dict:
    """1: Test 3 repeated against Gemini. 2: the same answers against the current extractor (Haiku medium). 3: the new papers."""
    run = lambda reqs, sets, r: T2.score(_plan(reqs, sets), r, raw_gem, repo, schema=H)  # noqa: E731
    t3 = run(plan["reqs3"], "ABC", raw)
    cand, gem, hai = numbers(t3, "haiku"), numbers(t3, "gemini"), numbers(run(plan["reqs3"], "ABC", raw_hai), "haiku")
    gem_b = numbers(run(plan["reqs3"], "B", raw), "gemini")
    new_b = numbers(run(plan["new"], "B", raw), "haiku")

    def claims(reqs):
        r = run(reqs, "A", raw)
        c, g = numbers(r, "haiku"), numbers(r, "gemini")
        return {"candidate": {"invented": c["invented"], "valid": c["valid"]}, "gemini": {"invented": g["invented"], "valid": g["valid"]},
                "met": c["invented"]["rate"] <= g["invented"]["rate"] + 1e-12 and min(c["valid"]["rate"], g["valid"]["rate"]) >= 0.95}
    allnew, full = claims(plan["new"]), claims([r for r in plan["new"] if r["src"] == "fulltext"])
    eps = 1e-12
    held = {"3a_claims_no_more_invented_numbers_and_valid": allnew["met"],
            "3b_field_errors_within_3pts": all(new_b["fields"][f] <= gem_b["fields"][f] + MARGIN + eps for f in gem_b["fields"]),
            "3c_invented_numbers_within_3pts": new_b["invented"]["rate"] <= gem_b["invented"]["rate"] + MARGIN + eps,
            "3d_not_reported_misuse_within_3pts": new_b["misuse"]["rate"] <= gem_b["misuse"]["rate"] + MARGIN + eps,
            "3e_study_design_valid_95pct": new_b["valid"]["rate"] >= 0.95}
    one = {k: b["met"] for k, b in t3["bars"].items()}
    two = compare(cand, hai)
    pairs = score_pairs(plan["pairs"], raw, gem, hai)
    ok = all((*one.values(), *two.values(), *held.values()))
    return {"verdict": "PASS" if ok else "FAIL", "1_vs_gemini": one, "2_vs_current_extractor": two, "3_new_papers": held,
            "full_text_alone": full, "pairs_with_text": pairs,
            "allowed": {"fulltext_reread": ok and full["met"], "second_read": ok and all(pairs["bars"].values())},
            "numbers": {"candidate": cand, "gemini": gem, "current_extractor": hai, "new_claims": allnew, "new_study_design": new_b,
                        "gemini_study_design_test3": gem_b}}


def winner(results: dict[str, dict]) -> str | None:
    """Test 3's rule: the cheapest candidate that passes. None: keep what we have."""
    return next((c for c in CANDIDATES if (results.get(c) or {}).get("verdict") == "PASS"), None)


# ------------------------------------------------------------------ run

def res_path(model: str) -> Path:
    return OUT / f"results_{model.replace('/', '_')}.jsonl"


def rows(model: str) -> list[dict]:
    p = res_path(model)
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def unfence(text: str) -> str:
    """Removes one code fence around the whole answer, nothing else. Files keep the answer as it came."""
    m = re.fullmatch(r"\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*", text, re.S)
    return m.group(1) if m else text


def load(model: str) -> dict[str, str]:
    return {r["key"]: unfence(r["text"]) for r in rows(model) if r.get("text") is not None}


def answered(model: str) -> set[str]:
    """Keys that are settled: answered, rejected, or without an answer in SITTINGS separate sittings."""
    done, tries = set(), {}
    for r in rows(model):
        if "no_answer" in r:
            t = tries.setdefault(r["key"], [])
            if not t or r["at"] - t[-1] >= APART_S:
                t.append(r["at"])
        else:
            done.add(r["key"])
    return done | {k for k, t in tries.items() if len(t) >= SITTINGS}


def served(model: str) -> dict[str, int]:
    """Which model and snapshot answered, as the gateway named them, and how often."""
    out: dict[str, int] = {}
    for r in rows(model):
        if r.get("served"):
            k = f"{r['served'].get('model')} / {r['served'].get('snapshot')}"
            out[k] = out.get(k, 0) + 1
    return out


def run_model(plan: dict, model: str, client, workers: int = WORKERS, now=time.time) -> str | None:
    """Ask everything not settled yet. Each answer is written as it arrives. Returns why it stopped, or None when complete."""
    done = answered(model)
    todo = [r for r in requests(plan) if r["key"] not in done]
    OUT.mkdir(parents=True, exist_ok=True)
    lock, stop, why, failed, started = threading.Lock(), threading.Event(), [], [], now()

    def save(new: list[dict]) -> None:
        with res_path(model).open("a") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in new)

    def one(r: dict) -> None:
        if stop.is_set():
            return
        try:
            a = client.ask(r["prompt"], key=r["key"], max_tokens=TP.MAX_TOKENS)
            row = {"key": r["key"], "text": a.text, "usage": a.usage, "finish_reason": a.finish_reason, "served": a.served}
        except TP.TokenPassRejected as e:
            row = {"key": r["key"], "text": None, "rejected": str(e)}
        except TP.TokenPassNoAnswer as e:
            row = {"key": r["key"], "text": None, "no_answer": str(e), "at": started}
        except Exception as e:  # noqa: BLE001  any other problem ends the run; what is answered is already on disk
            with lock:
                why.append(f"{type(e).__name__}: {e}")
            stop.set()
            return
        with lock:
            if row["text"] is None:                     # held until another request works: if none does, the fault is not the model's
                failed.append(row)
                if len(failed) >= MAX_FAILED:
                    why.append(f"{MAX_FAILED} requests in a row failed ({row.get('rejected') or row.get('no_answer')})")
                    stop.set()
                return
            save([*failed, row])
            failed.clear()

    if todo:
        one(todo[0])                                    # alone: proves the key, the provider and the format before the rest
        with cf.ThreadPoolExecutor(workers) as ex:
            list(ex.map(one, todo[1:]))
        if not why:
            save(failed)
    left = len({r["key"] for r in todo} - answered(model))
    return why[0] if why else f"{left} requests got no answer. Run again in an hour or more" if left else None


def write_scores(plan: dict, repo: Path = REPO) -> dict:
    raw_gem, raw_hai = T3._load("baseline")[0], T3._load("haiku_medium")[0]
    want = {r["key"] for r in requests(plan)}
    results, left = {}, {}
    for m in CANDIDATES:
        n = len(want - answered(m))
        if n:                                            # never scored half way: a missing answer would count as an error
            left[m] = n
        else:
            r = score(plan, load(m), raw_gem, raw_hai, repo) | {"served": served(m)}
            if len(r["served"]) > 1:                     # the name moved to another snapshot mid-test: that is two models
                r["verdict"], r["allowed"] = "MIXED", dict.fromkeys(r["allowed"], False)
            results[m] = r
    w = None if left else winner(results)
    out = {"winner": w, "unfinished": left, "results": results}
    SCORES.parent.mkdir(parents=True, exist_ok=True)
    SCORES.write_text(json.dumps(out, indent=1, default=str) + "\n")
    VERDICT_MD.parent.mkdir(parents=True, exist_ok=True)
    VERDICT_MD.write_text(verdict_md(out))
    return out


def verdict_md(out: dict) -> str:
    L = ["# Test 4: the Token Pass models against our extractors", "",
         "Scored by committed code (`tools/qa/test4.py`) against `docs/test4-preregistration.md`.", ""]
    L += [f"**Not finished:** {m}, {n} requests left." for m, n in out["unfinished"].items()]
    if not out["unfinished"]:
        L += [f"**Result: {out['winner'] or 'no model passes. The current extractors stay.'}**"]
    for m, r in out["results"].items():
        L += ["", f"## {m}: **{r['verdict']}**", "", "| check | met |", "|:--|:--|"]
        for part in ("1_vs_gemini", "2_vs_current_extractor", "3_new_papers"):
            L += [f"| {part}: {k} | {'met' if v else 'NOT met'} |" for k, v in r[part].items()]
        L += ["", f"May re-read full texts: {'yes' if r['allowed']['fulltext_reread'] else 'no'}. "
              f"May do the second read: {'yes' if r['allowed']['second_read'] else 'no'} ({r['pairs_with_text']['numbers']}).",
              "", f"Answered by (model / snapshot, as the gateway named them): {r['served']}.",
              "", f"Numbers: `{json.dumps(r['numbers'], default=str)}`"]
    return "\n".join(L) + "\n\nNothing from these models reaches the site without the owner's approval, whatever this says.\n"


def main() -> int:
    ap = argparse.ArgumentParser(allow_abbrev=False)      # --g must never mean --go
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--go", action="store_true", help="the real run; needs the owner's go in config/tokenpass.json")
    g.add_argument("--score", action="store_true", help="score the answers on disk")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.go:
        TP.check_go("test4", CANDIDATES[0])              # before anything else
    plan = json.loads(PLAN.read_text()) if PLAN.exists() else build_plan()
    if not PLAN.exists():
        PLAN.write_text(json.dumps(plan))
    papers = record(plan)["papers"]
    print(f"new papers: {len(papers)} ({sum(p['src'] == 'fulltext' for p in papers)} full text); requests per model: {len(requests(plan))}")
    for m in CANDIDATES:
        x, y = project(plan, m, "token-pass"), project(plan, m, "token-pass-plus")
        print(f"  {m}: {x['in']:,} in + {x['out']:,} out (padded x{PAD}), list ${x['list_usd']:.2f} = {x['share']:.1%} of a month "
              f"on the $5 plan, {y['share']:.1%} on the $20 plan")
    if a.score or a.go:
        check_record(plan, json.loads(SAMPLE.read_text()))
    if a.go:
        for m in CANDIDATES:
            why = run_model(plan, m, TP.TokenPassClient(m, purpose="test4", stage="test4"))
            if why:
                print(f"STOPPED at {m}: {why}\nAnswers so far are saved. Run the same command to carry on.")
                write_scores(plan)
                return 1
    if a.score or a.go:
        print(verdict_md(write_scores(plan)))
        return 0
    if not SAMPLE.exists():
        SAMPLE.write_text(json.dumps(record(plan), indent=1) + "\n")
        print(f"wrote {SAMPLE.relative_to(REPO)}: commit it before any run")
    else:
        check_record(plan, json.loads(SAMPLE.read_text()))
    print("free run: nothing was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
