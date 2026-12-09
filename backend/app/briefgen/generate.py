"""Brief generator: a question in, a scoped mini-library and a brief out.

  python -m backend.app.briefgen.generate --question "..." --dry-run [--cap 250]

Pipeline (each step behind the project's interfaces):

1. **Scope** (OpenAlex, free): later articles with an abstract whose title
   or abstract matches the question's key terms (`title_and_abstract.search`
   filter, most-cited first), kept only if at least two key terms appear
   (deterministic rule). This is the mini-library.
2. **Extract** (behind `LLMClient`, through the existing `Extractor` and its
   cache): claims, limitations, next steps per paper. Extraction only.
3. **Assemble** (deterministic code): the stated findings per paper, the
   next steps the papers name, and the problems that recur across two or
   more papers (by the extraction's normalized category). It does NOT check
   disagreements or whether later work took a question up; the brief says so.
4. **Render**: a self-contained web page, a PDF of it, and BibTeX from the
   OpenAlex metadata (no LLM).

Spend: a live run (owner decision 2026-12-09: test briefs, kept private)
goes through `money.brief_budget(<id>, cap)` (the "brief" category,
`brief_cap_inr`), batch mode only, and needs --pay, --id and --out:

  python -m backend.app.briefgen.generate --question "..." --dry-run [--cap 250]
  python -m backend.app.briefgen.generate --question "..." --id <brief-id> --out DIR --cap 120 --pay

The projection includes the model's thinking tokens (billed as output):
OUT_TOKENS_LIVE, measured on this project's abstract extractions. A run is
refused if its padded projection exceeds the cap; every paid call is refused
past the brief's cap (money rule). The batch is submitted once (state in
DIR/_batch_state.json, resumed, never re-paid) and billed once, at
collection; the brief records its true cost. Mock output is never
published: it would be invented content.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from backend.app.extraction.pricing import cost as compute_cost
from backend.app.extraction.spend_ledger import FX_USD_TO_INR

N_PAPERS = 40          # mini-library size read per brief
PAD = 1.5
# Billed output per brief paper, thinking included, measured on the first two
# live test briefs (2026-12-09: 60 papers, mean 3,790; the older abstract
# extractions averaged 2,509, which under-projected those briefs by 15-35%).
OUT_TOKENS_LIVE = 3800
STOP = set("""a an the and or of in on for to with by from at as is are be been was were this that these those
what does do how why which who whom whose when where there their its into than also can could may might
should would will about over under between among within across effect effects role impact research
evidence say says studies study paper papers""".split())


@dataclass
class Scoped:
    records: list[dict]
    terms: list[str]
    seen: int


def key_terms(question: str, n: int = 5) -> list[str]:
    words = [w for w in re.findall(r"[a-z][a-z-]{2,}", question.lower()) if w not in STOP]
    return list(dict.fromkeys(words))[:n]


def search_filter(terms: list[str]) -> str:
    return f"title_and_abstract.search:{' '.join(terms)},type:article,has_abstract:true"


def _abstract(rec: dict) -> str:
    inv = rec.get("abstract_inverted_index") or {}
    return " ".join(w for _i, w in sorted((i, w) for w, idx in inv.items() for i in idx))


def in_scope(rec: dict, terms: list[str]) -> bool:
    """At least two key terms (or all, if fewer) in the title or abstract."""
    text = f"{rec.get('title') or ''} {_abstract(rec)}".lower()
    hits = sum(1 for t in terms if re.search(r"\b" + re.escape(t), text))
    return hits >= min(2, len(terms))


def scope(question: str, oa, n: int = N_PAPERS) -> Scoped:
    terms = key_terms(question)
    recs = list(oa.raw_works(filter=search_filter(terms), sort="cited_by_count:desc", limit=n, per_page=min(n, 50)))
    return Scoped([r for r in recs if in_scope(r, terms)], terms, len(recs))


def extract_all(records: list[dict], llm, cache_dir: Path):
    from backend.app.extraction.cache import ExtractionCache
    from backend.app.extraction.extractor import Extractor
    from backend.app.ingestion.normalizer import from_openalex
    ex = Extractor(llm, cache=ExtractionCache(cache_dir))
    papers = [from_openalex(r) for r in records]
    return papers, [ex.extract(p).extraction for p in papers]


def assemble(question: str, papers, extractions, *, terms: list[str], seen: int, made_on: str | None = None) -> dict:
    by_id = {p.id: p for p in papers}
    findings, steps, cats = [], [], defaultdict(set)
    for e in extractions:
        p = by_id[e.paper_id]
        for c in e.claims:
            if str(getattr(c.type, "value", c.type)) == "finding":
                findings.append({"paper_id": p.id, "text": c.text})
        for f in e.future_work:
            steps.append({"paper_id": p.id, "text": f.text})
        for l in e.limitations:
            if getattr(l, "normalized_category", None):
                cats[l.normalized_category].add(p.id)
    recurring = sorted(([k, sorted(v)] for k, v in cats.items() if len(v) >= 2), key=lambda kv: (-len(kv[1]), kv[0]))
    return {
        "question": question, "made_on": made_on or dt.date.today().isoformat(),
        "scope": {"rule": f"OpenAlex articles with an abstract matching {terms}, most cited first; kept if at "
                          f"least {min(2, len(terms))} of these terms appear in the title or abstract.",
                  "seen": seen, "kept": len(papers)},
        "papers": [{"id": p.id, "title": p.title, "year": p.year, "doi": p.doi, "venue": p.venue,
                    "authors": list(p.authors or [])} for p in papers],
        "findings": findings, "next_steps": steps,
        "recurring_problems": [{"category": k, "papers": v} for k, v in recurring],
        "not_checked": ["whether these papers disagree with each other",
                        "whether later work already took up the next steps they name"],
        "accuracy": "Accuracy not yet measured. A brief can miss papers and misread them; check every point "
                    "against the paper it links to.",
    }


def _cite_key(p: dict) -> str:
    last = (p["authors"][0].split()[-1] if p.get("authors") else "anon")
    return re.sub(r"[^A-Za-z0-9]", "", f"{last}{p.get('year') or ''}{p['id'].rsplit(':', 1)[-1]}")


def bibtex(brief: dict) -> str:
    out = []
    for p in brief["papers"]:
        def esc(s):
            return (s or "").replace("{", "\\{").replace("}", "\\}")
        fields = [("title", "{" + esc(p.get("title")) + "}"), ("author", " and ".join(map(esc, p.get("authors") or []))),
                  ("year", str(p.get("year") or "")), ("journal", esc(p.get("venue"))),
                  ("doi", (p.get("doi") or "").removeprefix("https://doi.org/")),
                  ("note", f"OpenAlex {p['id'].rsplit(':', 1)[-1]}")]
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields if v and v != "{}")
        out.append(f"@article{{{_cite_key(p)},\n{body}\n}}")
    return "\n\n".join(out) + "\n"


def render_html(brief: dict) -> str:
    e = html.escape
    title = {p["id"]: p["title"] or p["id"] for p in brief["papers"]}

    def ref(pid):
        return f'<a href="https://openalex.org/{e(pid.rsplit(":", 1)[-1])}">{e(title.get(pid, pid))}</a>'
    li = lambda items: "".join(f"<li>{e(x['text'])} <span class=s>({ref(x['paper_id'])})</span></li>" for x in items)  # noqa: E731
    rec = "".join(f"<li>{e(r['category'])}: {len(r['papers'])} papers ({', '.join(ref(p) for p in r['papers'])})</li>"
                  for r in brief["recurring_problems"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(brief['question'])}</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}}
.note{{border-left:4px solid #b60;padding:.5rem 1rem;background:#fff6e8}}.s{{color:#555;font-size:.9em}}</style></head><body>
<h1>{e(brief['question'])}</h1>
<p class=note><strong>{e(brief['accuracy'].split('.')[0])}.</strong> {e('.'.join(brief['accuracy'].split('.')[1:]).strip())}</p>
<p class=s>Made {e(brief['made_on'])} from {brief['scope']['kept']} papers ({brief['scope']['seen']} seen). {e(brief['scope']['rule'])}</p>
<h2>What the papers report</h2><ul>{li(brief['findings'])}</ul>
<h2>Problems more than one paper ran into</h2><ul>{rec or '<li>None recur across two or more papers.</li>'}</ul>
<h2>Next steps the papers name</h2><ul>{li(brief['next_steps'])}</ul>
<h2>Not checked in this brief</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in brief['not_checked'])}</ul>
<h2>Papers</h2><ol>{''.join(f'<li>{ref(p["id"])} ({e(str(p.get("year") or ""))})</li>' for p in brief['papers'])}</ol>
</body></html>
"""


def render_pdf(html_path: Path, pdf_path: Path) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto(html_path.resolve().as_uri())
        pg.pdf(path=str(pdf_path), format="A4")
        b.close()
    return True


def write_outputs(brief: dict, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "brief.json").write_text(json.dumps(brief, indent=1, ensure_ascii=False))
    (out / "brief.html").write_text(render_html(brief))
    (out / "brief.bib").write_text(bibtex(brief))
    pdf = render_pdf(out / "brief.html", out / "brief.pdf")
    return {"json": True, "html": True, "bib": True, "pdf": pdf}


# ---- dry run -----------------------------------------------------------------

def _prompt_tokens() -> int:
    from backend.app.extraction.prompt_versions import PROMPTS_DIR, latest_version
    return len((PROMPTS_DIR / latest_version() / "extract.md").read_text()) // 4


def projected(n_papers: int, *, batch: bool = False) -> dict:
    """Per paper: one extraction (the extraction prompt + a ~1,500-char
    abstract in; OUT_TOKENS_LIVE out, the model's thinking included).
    Padded x1.5."""
    try:
        tmpl = _prompt_tokens()
    except Exception:  # noqa: BLE001  (prompt layout differs: a fixed, generous estimate)
        tmpl = 1500
    usd = compute_cost(in_tokens=tmpl + 375 + 60, out_tokens=OUT_TOKENS_LIVE, batch=batch) * n_papers * PAD
    return {"papers": n_papers, "usd": round(usd, 4), "inr": round(usd * FX_USD_TO_INR, 2),
            "mode": "batch" if batch else "interactive", "padded": PAD}


def dry_run(question: str, oa, cap_inr: float) -> dict:
    terms = key_terms(question)
    payload = oa._request(path="/works", params={"filter": search_filter(terms), "per-page": "1", "select": "id"},
                          endpoint_label="works.list")
    found = int(((payload.get("body") or {}).get("meta") or {}).get("count") or 0)
    n = min(N_PAPERS, found)
    inter, bat = projected(n), projected(n, batch=True)
    return {"question": question, "terms": terms, "matching_in_openalex": found, "papers_read": n,
            "interactive": inter, "batch": bat, "cap_inr": cap_inr,
            "fits_cap": {"interactive": inter["inr"] <= cap_inr, "batch": bat["inr"] <= cap_inr}}


# ---- live run (paid, batch) -----------------------------------------------------

def live_prompts(records: list[dict]):
    """Papers (from the OpenAlex records) and their abstract-extraction prompts."""
    from backend.app.corpus.run_batch_corpus import _make_renderer
    from backend.app.ingestion.normalizer import from_openalex
    papers = [from_openalex(r) for r in records]
    ren = _make_renderer("abstract")
    return papers, {p.id: ren._render(p) for p in papers}


def live_projection(prompts: dict[str, str]) -> float:
    from backend.app.extraction.rate_limiter import estimate_tokens
    tin = sum(estimate_tokens(x) for x in prompts.values())
    return compute_cost(in_tokens=tin, out_tokens=OUT_TOKENS_LIVE * len(prompts), batch=True) * FX_USD_TO_INR


def live(question: str, brief_id: str, cap_inr: float, out: Path, oa, batch_client, *,
         model: str, wait_s: float = 6 * 3600) -> dict:
    """Scope (free) -> one extraction batch (paid, inside brief_budget) ->
    assemble (code) -> outputs. Returns the run record, true cost included."""
    import os
    import time

    from backend.app.corpus.run_batch_corpus import V11, _validate_and_cache
    from backend.app.extraction import money
    from backend.app.extraction.batch_client import record_batch_usage
    from backend.app.extraction.cache import ExtractionCache
    from backend.app.extraction.spend_gate import preflight
    from backend.app.extraction.spend_ledger import SpendLedger
    out.mkdir(parents=True, exist_ok=True)
    sp = out / "_batch_state.json"
    if sp.exists():
        st = json.loads(sp.read_text())
        sc = Scoped(st["records"], st["terms"], st["seen"])
    else:
        sc = scope(question, oa)
    papers, prompts = live_prompts(sc.records)
    proj = live_projection(prompts)
    res = {"brief_id": brief_id, "question": question, "papers": len(papers), "projected_inr": round(proj, 2),
           "padded_inr": round(proj * PAD, 2), "cap_inr": cap_inr}
    if not papers:
        return {**res, "status": "nothing in scope: no brief made, nothing spent"}
    if not sp.exists() and proj * PAD > cap_inr:
        return {**res, "status": f"refused: padded projection ₹{proj * PAD:.2f} exceeds the cap ₹{cap_inr:.2f}"}
    stage = f"brief_extract_{brief_id}"
    with money.brief_budget(brief_id, cap_inr) as bud:
        if not sp.exists():
            preflight(stage=stage, projected_inr=proj, n_calls=len(prompts), multiplier=PAD)
            bid = batch_client.submit(prompts, display_name=f"researchmap-brief-{brief_id}")
            st = {"batch_id": bid, "records": sc.records, "terms": sc.terms, "seen": sc.seen,
                  "projected_inr": proj, "ledger_recorded": False, "submitted_at": time.time()}
            sp.write_text(json.dumps(st))
        job = batch_client.wait(st["batch_id"], poll_interval_s=30, timeout_s=wait_s)
        if not job.done:
            return {**res, "status": f"pending: batch still {job.state} (state kept; rerun to collect)"}
        if not job.succeeded:
            sp.unlink()
            return {**res, "status": f"failed: batch ended {job.state}"}
        with_usage = batch_client.results_with_usage(job)
        if not st.get("ledger_recorded"):
            st["recorded_inr"] = record_batch_usage(with_usage, stage=stage, model=model)
            st["ledger_recorded"] = True
            sp.write_text(json.dumps(st))
        res["ledger_category"] = os.environ.get("SPEND_CATEGORY")
        res["brief_cap_inr"] = bud["cap_inr"]
    cache = ExtractionCache(out / "cache")
    by_id = {p.id: p for p in papers}
    mid = f"gemini:{model}"
    ok, failed = [], []
    for pid, (text, _u) in sorted(with_usage.items()):
        if pid not in by_id:
            failed.append([pid, "unknown-paper"])
            continue
        r = _validate_and_cache(by_id[pid], text, src="abstract", model=mid, cache=cache)
        (ok.append(pid) if r == "ok" else failed.append([pid, r]))
    kept = [p for p in papers if p.id in ok]
    exts = [cache.get(p.id, mid, "abstract", V11.hash) for p in kept]
    brief = assemble(question, kept, exts, terms=sc.terms, seen=sc.seen)
    brief["cost"] = {"projected_inr": round(proj, 2), "padded_inr": round(proj * PAD, 2),
                     "recorded_inr": round(st["recorded_inr"], 4), "papers_extracted": len(kept),
                     "papers_failed": len(failed), "mode": "batch",
                     "per_paper_inr": round(st["recorded_inr"] / max(1, len(with_usage)), 4)}
    files = write_outputs(brief, out)
    sp.unlink()
    return {**res, "status": "made", "recorded_inr": round(st["recorded_inr"], 4), "extracted": len(kept),
            "failed": failed, "outputs": files,
            "ledger_after_inr": round(SpendLedger.load().snapshot()["cumulative_inr"], 4)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--question", required=True)
    ap.add_argument("--cap", type=float, default=None, help="spend cap for this brief, INR (never above brief_cap_inr)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--pay", action="store_true", help="live run: paid, batch, inside the brief's budget")
    ap.add_argument("--id", default=None, help="brief id (live run)")
    ap.add_argument("--out", default=None, help="output folder (live run)")
    a = ap.parse_args(argv)
    from backend.app.extraction import money
    cap = money.brief_cap_inr() if a.cap is None else min(a.cap, money.brief_cap_inr())
    if not a.dry_run and not a.pay:
        raise SystemExit("Say --dry-run (free) or --pay (a live, paid brief; needs --id, --out and --cap).")
    if a.pay:
        if a.dry_run or not a.id or not a.out or a.cap is None:
            raise SystemExit("--pay needs --id, --out and an explicit --cap, and not --dry-run")
        from backend.app.config import get_settings
        from backend.app.extraction.batch_client import GeminiBatchClient
        from backend.app.ingestion.openalex import OpenAlexClient
        model = get_settings().gemini_model
        with OpenAlexClient() as oa:
            r = live(a.question, a.id, cap, Path(a.out).expanduser(), oa, GeminiBatchClient(model_name=model),
                     model=model)
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return 0
    from backend.app.ingestion.openalex import OpenAlexClient
    with OpenAlexClient() as oa:
        r = dry_run(a.question, oa, cap)
        r["openalex_credits"] = oa.credits.as_dict().get("credits_used_this_run")
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
