#!/usr/bin/env python3
"""Benchmark kit, step 1: draw the item sample and write the blinded form.

  .venv/bin/python tools/benchmark/sample.py [--out DIR] [--seed 20261208]

About 120 items, drawn with a fixed seed from what the system already
recorded (nothing is generated, no LLM is called):

  50 status verdicts    a later paper vs an open question: the recorded
                        addressal verdict (addressed / partial / not
                        addressed), stratified by verdict and library
  40 disagreement pairs two claims the disagreement check classified:
                        "contradicts" vs anything else, half and half where
                        enough "contradicts" exist, else all of them
  30 open questions     open questions the libraries list as results

Writes to DIR (default ~/ResearchMap-private/benchmark/<today>/, never the
repo): items.json (what raters see, shuffled, opaque ids, NO system
verdicts), key.json (the system's verdict per item, for scoring only) and
form.html (the blinded rating form; works offline, saves to the browser,
downloads a CSV). Give raters form.html only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
DOMAINS = ROOT / "data" / "domains"
PUB = ROOT / "frontend" / "public" / "data"
N = {"status": 50, "disagreement": 40, "open_question": 30}
OPTIONS = {
    "status": ["addresses it", "partly addresses it", "does not address it", "can't tell"],
    "disagreement": ["the claims conflict", "they do not conflict", "can't tell"],
    "open_question": ["a real, specific open question", "not a real open question", "can't tell"],
}
SYSTEM_TO_OPTION = {
    "status": {"addressed": "addresses it", "partial": "partly addresses it", "not_addressed": "does not address it"},
    "disagreement": {"contradicts": "the claims conflict", "_other": "they do not conflict"},
    "open_question": {"listed": "a real, specific open question"},
}
QUESTIONS = {
    "status": "Does the LATER paper address the open question raised by the earlier paper?",
    "disagreement": "Do these two claims, from two different papers, conflict with each other?",
    "open_question": "Is this a real, specific open question that the paper states?",
}


def _libs() -> list[str]:
    return sorted(p.name for p in DOMAINS.iterdir() if (p / "prelabelled.json").exists())


def _papers(slug: str) -> dict[str, dict]:
    pre = json.loads((DOMAINS / slug / "prelabelled.json").read_text())
    return {f"openalex:{e['wid']}": e for e in pre["entries"]}


def _fw_text(slug: str) -> dict[str, str]:
    from backend.app.reasoning.library_corpus import load_loaded_corpus
    return {fw.id: fw.text for fw, _m in load_loaded_corpus(slug).future_work()}


def _stratified(rng: random.Random, pools: dict[str, list], n: int) -> list:
    """Round-robin over strata (sorted), each shuffled: as even as the pools allow."""
    pools = {k: rng.sample(v, len(v)) for k, v in sorted(pools.items()) if v}
    out = []
    while len(out) < n and any(pools.values()):
        for k in list(pools):
            if pools[k] and len(out) < n:
                out.append(pools[k].pop())
    return out


def status_items(rng) -> list[dict]:
    pools: dict[str, list] = {}
    for slug in _libs():
        p = DOMAINS / slug / "reasoning" / "fw_addressals.jsonl"
        if not p.exists():
            continue
        papers, fw = _papers(slug), _fw_text(slug)
        for ln in p.read_text().splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            later = papers.get(r["to_paper_id"])
            if r["future_work_id"] not in fw or not later:
                continue
            pools.setdefault(f"{r['label']}|{slug}", []).append({
                "type": "status", "source": r["id"], "library": slug, "system": r["label"],
                "show": {"question": fw[r["future_work_id"]],
                         "earlier_paper": (papers.get(r["from_paper_id"]) or {}).get("title"),
                         "later_paper": later.get("title"), "later_abstract": later.get("abstract")}})
    return _stratified(rng, pools, N["status"])


def disagreement_items(rng) -> list[dict]:
    pools: dict[str, list] = {}
    for slug in _libs():
        p = DOMAINS / slug / "reasoning" / "verdicts.jsonl"
        if not p.exists():
            continue
        for ln in p.read_text().splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            rel = "contradicts" if r.get("relationship") == "contradicts" else "_other"
            pools.setdefault(rel, []).append({
                "type": "disagreement", "source": f"{r['from_claim_id']}|{r['to_claim_id']}", "library": slug,
                "system": rel, "show": {"claim_a": r["a_text"], "claim_b": r["b_text"]}})
    # half "contradicts", half other; when fewer contradicts exist (12 on
    # 2026-12-08), all of them, and the rest from the other verdicts
    con = sorted(pools.get("contradicts", []), key=lambda x: x["source"])
    oth = sorted(pools.get("_other", []), key=lambda x: x["source"])
    picked = rng.sample(con, min(N["disagreement"] // 2, len(con)))
    return picked + rng.sample(oth, min(N["disagreement"] - len(picked), len(oth)))


def open_question_items(rng) -> list[dict]:
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    pools: dict[str, list] = {}
    for lib in libs:
        d = PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")
        papers = {p["wid"]: p for p in json.loads((d / "papers.json").read_text())["items"]}
        for it in json.loads((d / "opportunities.json").read_text())["items"]:
            if (it.get("consumer") or {}).get("kind_id") != "unfollowed_future_work":
                continue
            card = json.loads((d / "opportunity" / f"{it['slug']}.json").read_text())
            if card.get("status_change"):
                continue
            fw = next((e for e in card.get("evidence_trail") or [] if e.get("kind") == "future_work"), None)
            if not fw:
                continue
            src = papers.get(fw["paper_id"].rsplit(":", 1)[-1]) or {}
            pools.setdefault(lib["slug"], []).append({
                "type": "open_question", "source": it["slug"], "library": lib["slug"], "system": "listed",
                "show": {"question": fw.get("text") or card["consumer"]["headline"], "paper": src.get("title")}})
    return _stratified(rng, pools, N["open_question"])


def build(seed: int) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    items = status_items(rng) + disagreement_items(rng) + open_question_items(rng)
    for it in items:
        it["id"] = "i" + hashlib.sha256(f"{seed}|{it['type']}|{it['source']}".encode()).hexdigest()[:8]
    rng.shuffle(items)
    blinded = [{"id": it["id"], "type": it["type"], "question": QUESTIONS[it["type"]],
                "options": OPTIONS[it["type"]], **it["show"]} for it in items]
    key = {"seed": seed, "made_on": dt.date.today().isoformat(),
           "counts": {t: sum(1 for i in items if i["type"] == t) for t in N},
           "items": {it["id"]: {"type": it["type"], "library": it["library"], "source": it["source"],
                                "system": it["system"],
                                "system_option": SYSTEM_TO_OPTION[it["type"]].get(it["system"])} for it in items}}
    return blinded, key


def form_html(items: list[dict]) -> str:
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    return (Path(__file__).with_name("form_template.html").read_text()
            .replace("/*ITEMS*/[]", data).replace("{{N}}", str(len(items))))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path.home() / "ResearchMap-private" / "benchmark" / dt.date.today().isoformat()))
    ap.add_argument("--seed", type=int, default=20261208)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        print(f"{out} already holds a sample; choose another --out (a drawn sample is never overwritten)")
        return 2
    items, key = build(a.seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / "items.json").write_text(json.dumps(items, indent=1, ensure_ascii=False))
    (out / "key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False))
    (out / "form.html").write_text(form_html(items))
    print(f"{len(items)} items {key['counts']} -> {out} (give raters form.html only; key.json is for scoring)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
