"""Verifier v2: is an open question still open BEYOND the library?

  python -m backend.app.verify.still_open --dry-run --library ml-fairness
  python -m backend.app.verify.still_open --dry-run --brief social-media-and-teen-depression

The library's "open question" rule only looks inside the library. This
checker looks at later work outside it, for one open question at a time:

1. **Gather** (OpenAlex, free `filter=` list calls): papers that CITE the
   question's source paper, published after it; plus later work whose
   title or abstract matches the question's key terms
   (`title_and_abstract.search`, from the year after the source).
2. **Extract** (behind `LLMClient`; MOCKS ONLY on this branch): from each
   candidate's title and abstract, the research aims and main findings it
   states, as a JSON list of short sentences. Extraction only: the model is
   never asked whether the question was answered.
3. **Match** (deterministic code): cosine similarity between the question
   and every extracted statement (behind `EmbeddingClient`), against the
   library's threshold tau calibrated in October 2026 (validation protocol
   v1 amendment, data/validation/v1/result.json: the 95th percentile of
   similarity between a library's open questions and its OLDER papers).
4. **Status** (deterministic, four values):

     addressed          two or more candidates at or above tau, at least one
                        of them citing the source paper
     partly addressed   at least one candidate at or above tau otherwise
     still open         candidates were read and none reached tau
     undetermined       nothing could be read (no candidates with an
                        abstract), or the library has no calibrated tau

The status rule is a DRAFT: its accuracy has not been measured (that is the
benchmark kit's job). The dry run spends nothing on Gemini: it counts the
candidates with free OpenAlex calls and prints the projected cost.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from backend.app.config import REPO_ROOT
from backend.app.extraction.errors import RetryableResponseError
from backend.app.extraction.pricing import cost as compute_cost
from backend.app.extraction.spend_ledger import EMBED_IN_PER_M, FX_USD_TO_INR

PUB = REPO_ROOT / "frontend" / "public" / "data"
TAU_FILE = REPO_ROOT / "data" / "validation" / "v1" / "result.json"
CAP = 10                      # candidates read per source (citing + search each)
ABSTRACT_CHARS = 1500
PAD = 1.5                     # projections padded like every other spend
ADDRESSED, PARTLY, OPEN, UNDETERMINED = "addressed", "partly addressed", "still open", "undetermined"
STATUSES = (ADDRESSED, PARTLY, OPEN, UNDETERMINED)
STOP = set("""a an the and or of in on for to with by from at as is are be been was were this that these those
future research studies study should further more need needed needs investigate investigation examine
explore determine whether how what which their its into than also use using used can could may might
work works paper papers effect effects role across among between within over such other
test tests testing assess evaluate understand conduct develop identify clarify address""".split())


@dataclass
class Question:
    fw_id: str
    text: str
    source_wid: str
    source_year: int | None
    library: str
    result_slug: str | None = None


@dataclass
class Candidate:
    wid: str
    title: str
    abstract: str
    year: int | None
    cites_source: bool


@dataclass
class Verdict:
    status: str
    reason: str
    tau: float | None
    best: float | None = None
    evidence: list[dict] = field(default_factory=list)


# ---- thresholds ------------------------------------------------------------

def taus() -> dict[str, float]:
    return json.loads(TAU_FILE.read_text())["tau"] if TAU_FILE.exists() else {}


# ---- gather (OpenAlex, free filter calls) -----------------------------------

def key_terms(text: str, n: int = 4) -> list[str]:
    words = [w for w in re.findall(r"[a-z][a-z-]{3,}", text.lower()) if w not in STOP]
    return list(dict.fromkeys(words))[:n]


def _abstract(rec: dict) -> str:
    inv = rec.get("abstract_inverted_index") or {}
    if not inv:
        return ""
    pos = sorted((i, w) for w, idx in inv.items() for i in idx)
    return " ".join(w for _i, w in pos)[:ABSTRACT_CHARS]


def candidate_filters(q: Question) -> list[tuple[str, bool]]:
    after = f"{(q.source_year or 0) + 1}-01-01"
    out = [(f"cites:{q.source_wid},from_publication_date:{after}", True)]
    terms = key_terms(q.text)
    if terms:
        out.append((f"title_and_abstract.search:{' '.join(terms)},from_publication_date:{after}", False))
    return out


def gather(q: Question, oa, cap: int = CAP) -> list[Candidate]:
    seen: dict[str, Candidate] = {}
    for flt, citing in candidate_filters(q):
        for rec in oa.raw_works(filter=flt, limit=cap, per_page=cap):
            w = rec["id"].rsplit("/", 1)[-1]
            if w == q.source_wid:
                continue
            if w in seen:
                seen[w].cites_source = seen[w].cites_source or citing
                continue
            seen[w] = Candidate(w, rec.get("title") or "", _abstract(rec), rec.get("publication_year"), citing)
    return list(seen.values())


def count_candidates(q: Question, oa, cap: int = CAP) -> int:
    """For the dry run: how many candidates a real run would read (free:
    one per-page=1 filter call per source, using meta.count)."""
    n = 0
    for flt, _c in candidate_filters(q):
        payload = oa._request(path="/works", params={"filter": flt, "per-page": "1", "select": "id"},
                              endpoint_label="works.list")
        n += min(cap, int(((payload.get("body") or {}).get("meta") or {}).get("count") or 0))
    return n


# ---- extract (LLMClient; extraction only) ------------------------------------

PROMPT = """You extract, you do not judge. From the paper below, list the research aims and the main
findings it states, as a JSON array of at most 8 short sentences in the paper's own terms. Do not
compare it with anything else and do not say whether it answers any question.

Paper ID: `{wid}`
Title: {title}
Abstract: {abstract}

Return only the JSON array."""


def _validate(text: str) -> list[str]:
    try:
        v = json.loads(text)
    except ValueError as e:
        raise RetryableResponseError("parse", f"not JSON: {e}") from e
    if not isinstance(v, list) or not v or len(v) > 8 or not all(isinstance(s, str) and s.strip() for s in v):
        raise RetryableResponseError("schema", "expected a JSON array of 1-8 non-empty strings")
    return [s.strip() for s in v]


def extract_statements(llm, c: Candidate) -> list[str]:
    prompt = PROMPT.format(wid=c.wid, title=c.title, abstract=c.abstract)
    return _validate(llm.generate(prompt, validate=_validate))


# ---- match + status (deterministic) -----------------------------------------

def status(q: Question, cands: list[Candidate], statements: dict[str, list[str]], embedder,
           tau: float | None) -> Verdict:
    if tau is None:
        return Verdict(UNDETERMINED, f"No calibrated threshold for the {q.library} library (validation "
                                     "protocol v1 covered four libraries).", None)
    readable = [c for c in cands if c.abstract and statements.get(c.wid)]
    if not readable:
        return Verdict(UNDETERMINED, "No later paper with an abstract could be read.", tau)
    texts = [q.text] + [s for c in readable for s in statements[c.wid]]
    v = np.asarray(embedder.embed(texts), dtype=float)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    qv, i, ev = v[0], 1, []
    for c in readable:
        k = len(statements[c.wid])
        sims = v[i:i + k] @ qv
        j = int(np.argmax(sims))
        ev.append({"wid": c.wid, "year": c.year, "cites_source": c.cites_source,
                   "cosine": round(float(sims[j]), 4), "statement": statements[c.wid][j]})
        i += k
    ev.sort(key=lambda e: (-e["cosine"], e["wid"]))
    hits = [e for e in ev if e["cosine"] >= tau]
    best = ev[0]["cosine"]
    if len(hits) >= 2 and any(e["cites_source"] for e in hits):
        return Verdict(ADDRESSED, f"{len(hits)} later papers state aims or findings at or above the threshold "
                                  f"({tau}), at least one citing the source.", tau, best, hits)
    if hits:
        return Verdict(PARTLY, f"{len(hits)} later paper(s) at or above the threshold ({tau}).", tau, best, hits)
    return Verdict(OPEN, f"{len(readable)} later papers read; none at or above the threshold ({tau}); "
                         f"closest {best}.", tau, best, ev[:3])


def verify(q: Question, oa, llm, embedder, tau: float | None, cap: int = CAP) -> Verdict:
    cands = gather(q, oa, cap)
    statements = {c.wid: extract_statements(llm, c) for c in cands if c.abstract}
    return status(q, cands, statements, embedder, tau)


# ---- questions from the published data ---------------------------------------

def _lib_dir(slug: str) -> Path:
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    lib = next(l for l in libs if l["slug"] == slug)
    return PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")


def questions_for_library(slug: str) -> list[Question]:
    d = _lib_dir(slug)
    years = {p["wid"]: p.get("year") for p in json.loads((d / "papers.json").read_text())["items"]}
    out = []
    for it in json.loads((d / "opportunities.json").read_text())["items"]:
        if (it.get("consumer") or {}).get("kind_id") != "unfollowed_future_work":
            continue
        card = json.loads((d / "opportunity" / f"{it['slug']}.json").read_text())
        if card.get("status_change"):
            continue
        fw = next((e for e in card.get("evidence_trail") or [] if e.get("kind") == "future_work"), None)
        if not fw:
            continue
        w = fw["paper_id"].rsplit(":", 1)[-1]
        out.append(Question(fw["id"], fw.get("text") or card["consumer"]["headline"], w, years.get(w), slug, it["slug"]))
    return out


def _brief(slug: str) -> dict:
    p = PUB / "briefs" / f"{slug}.json"
    if p.exists():
        return json.loads(p.read_text())
    # the sample briefs live on branch briefs-page until it merges
    r = subprocess.run(["git", "show", f"briefs-page:frontend/public/data/briefs/{slug}.json"],
                       cwd=REPO_ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"no brief {slug!r} here or on branch briefs-page")
    return json.loads(r.stdout)


def questions_for_brief(slug: str) -> list[Question]:
    b = _brief(slug)
    keep = {r["slug"] for r in b["results"] if r["kind_id"] == "unfollowed_future_work"}
    return [q for q in questions_for_library(b["library"]) if q.result_slug in keep]


# ---- dry run: projected Gemini cost ------------------------------------------

def projected_inr(n_candidates: int, *, batch: bool = False) -> dict:
    """Per candidate: one extraction call (prompt ~ template + title + 1,500
    abstract chars; output ~ 8 short sentences) and the embeddings of its
    statements plus the question. Padded x1.5 like every projection."""
    in_tok = 140 + 30 + ABSTRACT_CHARS // 4
    out_tok = 8 * 30
    ext = compute_cost(in_tokens=in_tok, out_tokens=out_tok, batch=batch) * n_candidates
    emb = (n_candidates * 8 * 30 + 40) * EMBED_IN_PER_M / 1e6
    usd = (ext + emb) * PAD
    return {"candidates": n_candidates, "usd": round(usd, 4), "inr": round(usd * FX_USD_TO_INR, 2),
            "mode": "batch" if batch else "interactive", "padded": PAD}


def dry_run(questions: list[Question], oa, label: str) -> dict:
    n = sum(count_candidates(q, oa) for q in questions)
    t = taus()
    out = {"scope": label, "open_questions": len(questions),
           "calibrated_tau": t.get(questions[0].library) if questions else None,
           "openalex_calls": sum(len(candidate_filters(q)) for q in questions),
           "interactive": projected_inr(n), "batch": projected_inr(n, batch=True)}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", required=True,
                    help="the only mode on this branch: counts candidates (free) and prints the projected cost")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--library")
    g.add_argument("--brief")
    a = ap.parse_args(argv)
    qs = questions_for_library(a.library) if a.library else questions_for_brief(a.brief)
    from backend.app.ingestion.openalex import OpenAlexClient
    with OpenAlexClient() as oa:
        r = dry_run(qs, oa, f"library {a.library}" if a.library else f"brief {a.brief}")
        r["openalex_credits"] = oa.credits.as_dict()
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
