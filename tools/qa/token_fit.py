"""Token fit for Claude Haiku 5.5 extraction (FREE: count_tokens only).

  .venv/bin/python tools/qa/token_fit.py            # count (resumable), then summarise
  .venv/bin/python tools/qa/token_fit.py --summary  # summarise what is counted so far

Counts, with POST /v1/messages/count_tokens on claude-haiku-5-5 (free, no
generation), exactly the request a paid Haiku batch would send
(anthropic_client.count_params: prompt + structured-output schema + effort):

  existing   every paper of every library on disk: the frozen llm-calibration
             corpus (expanded manifest) and each domain library's
             prelabelled entries. Full text where the library holds it,
             else the abstract — the same input the Gemini run used.
  candidate  300 OpenAlex candidates sampled (seeded) from the libraries'
             on-disk candidate pools (records.slim.json, not yet in the
             library). Abstracts only: OpenAlex records carry no full text,
             so these understate any candidate that later gets full text.
  output     stored Gemini outputs (extraction JSON, study-design JSON)
             re-counted with Haiku's tokenizer, as the answer-size basis
             for cost (thinking is added separately, padded).
  overhead   each stage's prompt with empty paper text, so paper-text
             tokens = prompt tokens - overhead (used for chunking).

Writes data/qa/haiku/token_counts.jsonl (one line per counted item, resumable)
and data/qa/haiku/token_fit_summary.json. Never prints the key.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import json
import random
import statistics
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import anthropic_client as A  # noqa: E402

OUT = REPO / "data" / "qa" / "haiku"
COUNTS = OUT / "token_counts.jsonl"
SUMMARY = OUT / "token_fit_summary.json"
SEED = 20261219
N_CANDIDATES = 300
N_OUTPUT_SAMPLE = 150
_lock = threading.Lock()


def _abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = sorted((i, w) for w, idxs in inv.items() for i in idxs)
    return " ".join(w for _, w in pos)


def build_items() -> list[dict]:
    from backend.app.corpus.multi_domain import DOMAINS, _prelabel_path
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    from backend.app.corpus.run_batch_corpus import V11, _make_renderer, _paper_for, MANIFEST, _paper_from_record
    from backend.app.extraction.extractor import Extractor  # noqa: F401
    from backend.app.models import Paper, Source
    from backend.app.studydesign import extract as SD
    from backend.app.effectsize import extract as ES

    rend = {s: _make_renderer(s) for s in ("abstract", "fulltext")}
    items: list[dict] = []

    # overheads (empty paper text)
    blank = Paper(id="openalex:W0", source=Source.OPENALEX, source_id="W0", title="T", abstract="")
    items.append({"id": "overhead:extraction", "kind": "overhead", "stage": "extraction",
                  "prompt": rend["abstract"]._render(blank), "schema": "extraction"})
    items.append({"id": "overhead:studydesign", "kind": "overhead", "stage": "studydesign",
                  "prompt": SD.render("", "", "abstract"), "schema": "studydesign"})
    items.append({"id": "overhead:effectsize", "kind": "overhead", "stage": "effectsize",
                  "prompt": ES.render("", "", "", "abstract"), "schema": "effectsize"})

    # existing: llm-calibration (frozen, expanded manifest)
    manifest = json.loads(MANIFEST.read_text())
    for rec in manifest["records"]:
        p = _paper_for(rec, {rec["paper_id"]: _paper_from_record(rec)})
        if p is None:
            continue
        src = "fulltext" if p.fulltext else "abstract"
        items.append({"id": f"existing:llm-calibration:{p.id}", "kind": "existing",
                      "library": "llm-calibration", "src": src, "stage": "extraction",
                      "prompt": rend[src]._render(p), "schema": "extraction", "chars": len(p.fulltext or p.abstract or "")})

    seen_wids: dict[str, set] = {}
    for key, d in DOMAINS.items():
        path = _prelabel_path(d)
        if not path.exists():
            continue
        entries = json.loads(path.read_text())["entries"]
        seen_wids[d.slug] = {e["wid"] for e in entries}
        for e in entries:
            p = _paper_from_entry(e)
            src = "fulltext" if p.fulltext else "abstract"
            items.append({"id": f"existing:{d.slug}:{p.id}", "kind": "existing", "library": d.slug,
                          "src": src, "stage": "extraction", "prompt": rend[src]._render(p),
                          "schema": "extraction", "chars": len(p.fulltext or p.abstract or "")})

    # candidates: seeded sample from on-disk pools, not already in the library
    pool = []
    for f in sorted(glob.glob(str(REPO / "data/domains/*/records.slim.json"))):
        slug = Path(f).parent.name
        recs = json.loads(Path(f).read_text())
        recs = recs["records"] if isinstance(recs, dict) and "records" in recs else recs
        for r in recs:
            wid = r["id"].rsplit("/", 1)[-1]
            if wid in seen_wids.get(slug, set()):
                continue
            ab = _abstract(r.get("abstract_inverted_index"))
            if ab:
                pool.append((slug, wid, r.get("title") or "", r.get("publication_year"), ab))
    random.Random(SEED).shuffle(pool)
    for slug, wid, title, year, ab in pool[:N_CANDIDATES]:
        p = Paper(id=f"openalex:{wid}", source=Source.OPENALEX, source_id=wid, title=title or "Untitled",
                  year=year, abstract=ab)
        items.append({"id": f"candidate:{slug}:{wid}", "kind": "candidate", "library": slug, "src": "abstract",
                      "stage": "extraction", "prompt": rend["abstract"]._render(p), "schema": "extraction",
                      "chars": len(ab)})

    # outputs: stored Gemini answers re-counted with Haiku's tokenizer
    outs = sorted(glob.glob(str(REPO / "data/cache/extractions/*/gemini_*.json")))
    random.Random(SEED).shuffle(outs)
    for f in outs[:N_OUTPUT_SAMPLE]:
        d = json.loads(Path(f).read_text())
        ext = d.get("extraction", d)
        src = "fulltext" if "__fulltext__" in f else "abstract"
        items.append({"id": f"output:extraction:{Path(f).parent.name}:{src}", "kind": "output",
                      "stage": "extraction", "src": src, "prompt": json.dumps(ext, ensure_ascii=False),
                      "schema": None})
    sds = sorted(glob.glob(str(REPO / "data/studydesign/*/W*.json")))
    random.Random(SEED).shuffle(sds)
    for f in sds[:60]:
        d = json.loads(Path(f).read_text())
        items.append({"id": f"output:studydesign:{Path(f).stem}", "kind": "output", "stage": "studydesign",
                      "prompt": json.dumps(d, ensure_ascii=False), "schema": None})
    return items


def _schemas() -> dict:
    from backend.app.models import PaperExtraction
    from backend.app.studydesign.extract import FIELDS as SD_FIELDS
    from backend.app.effectsize.extract import FIELDS as ES_FIELDS
    return {"extraction": A.strict_schema(PaperExtraction), "studydesign": A.answer_schema(SD_FIELDS),
            "effectsize": A.answer_schema(ES_FIELDS)}


def count_all(items: list[dict], workers: int = 6) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    if COUNTS.exists():
        done = {json.loads(line)["id"] for line in COUNTS.read_text().splitlines() if line.strip()}
    todo = [i for i in items if i["id"] not in done]
    print(f"items {len(items)}, already counted {len(done)}, to count {len(todo)}", flush=True)
    client = A.make_sdk_client(max_retries=10)
    schemas = _schemas()

    def one(it):
        r = client.messages.count_tokens(**A.count_params(it["prompt"], schemas.get(it["schema"]) if it["schema"] else None))
        row = {k: v for k, v in it.items() if k not in ("prompt",)}
        row["tokens"] = r.input_tokens
        with _lock, COUNTS.open("a") as fh:
            fh.write(json.dumps(row) + "\n")

    errors = 0
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(one, it) for it in todo]
        for n, f in enumerate(cf.as_completed(futs), 1):
            try:
                f.result()
            except Exception as e:  # recorded, not hidden; rerun resumes
                errors += 1
                print(f"error: {type(e).__name__}: {str(e)[:160]}", flush=True)
            if n % 100 == 0:
                print(f"counted {n}/{len(todo)}", flush=True)
    print(f"done; errors {errors}", flush=True)


def _pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = max(0, min(len(xs) - 1, round(p / 100 * (len(xs) - 1))))
    return xs[k]


def summarise() -> dict:
    rows = [json.loads(line) for line in COUNTS.read_text().splitlines() if line.strip()]
    by_id = {r["id"]: r for r in rows}
    oh = {k.split(":")[1]: v["tokens"] for k, v in by_id.items() if k.startswith("overhead:")}

    def stats(rs):
        t = [r["tokens"] for r in rs]
        chunks = [A.chunks_needed(r["tokens"], max(0, r["tokens"] - oh.get("extraction", 0))) for r in rs]
        per_req = []
        for r, c in zip(rs, chunks):
            text = max(0, r["tokens"] - oh.get("extraction", 0))
            per_req.append(r["tokens"] if c == 1 else oh.get("extraction", 0) + round(text * 1.05 / c))
        return {"n": len(t), "median": _pct(t, 50), "p95": _pct(t, 95), "max": max(t) if t else None,
                "mean": round(statistics.mean(t)) if t else None,
                "over_100k_unchunked": sum(x > A.PRICE_TIER_BOUNDARY for x in t),
                "over_90k_unchunked": sum(x > A.CHUNK_LIMIT_TOKENS for x in t),
                "papers_needing_chunks": sum(c > 1 for c in chunks), "requests_after_chunking": sum(chunks),
                "max_per_request_after_chunking": max(per_req) if per_req else None,
                "sum_input_tokens_after_chunking": sum(per_req[i] * 1 if chunks[i] == 1 else per_req[i] * chunks[i]
                                                       for i in range(len(per_req)))}

    ex = [r for r in rows if r["kind"] == "existing"]
    cand = [r for r in rows if r["kind"] == "candidate"]
    out = {"model": A.MODEL_ID, "counted_with": "POST /v1/messages/count_tokens (free)",
           "request_shape": "prompt + output_config.format json_schema + effort low",
           "overhead_tokens": oh, "existing_all": stats(ex),
           "existing_fulltext": stats([r for r in ex if r["src"] == "fulltext"]),
           "existing_abstract": stats([r for r in ex if r["src"] == "abstract"]),
           "existing_by_library": {lib: stats([r for r in ex if r["library"] == lib])
                                   for lib in sorted({r["library"] for r in ex})},
           "candidates_abstract": stats(cand),
           "candidates_by_library": {lib: len([r for r in cand if r["library"] == lib])
                                     for lib in sorted({r["library"] for r in cand})}}
    for stage in ("extraction", "studydesign"):
        o = [r["tokens"] for r in rows if r["kind"] == "output" and r["stage"] == stage]
        if o:
            out[f"stored_output_tokens_{stage}"] = {"n": len(o), "median": _pct(o, 50), "p95": _pct(o, 95),
                                                    "max": max(o), "mean": round(statistics.mean(o))}
    SUMMARY.write_text(json.dumps(out, indent=2) + "\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if not a.summary:
        items = build_items()
        count_all(items, a.workers)
    s = summarise()
    print(json.dumps({k: s[k] for k in ("existing_all", "candidates_abstract")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
