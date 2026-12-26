"""Two jobs prepared for the Token Pass, not run. Lists and estimates only: free, offline, nothing is sent.

  .venv/bin/python tools/qa/tokenpass_jobs.py               # writes the two lists and docs/runs/tokenpass-dryrun.md

(a) fulltext_reread: open-access papers a library has read only from the abstract, papers of the strongest disagreements first.
(b) second_read: an independent second read of the 37 standing and 152 "less sure" disagreements of the 2026-12-24 re-check.

There is no run command here on purpose. Each job needs a model that passed Test 4 for it AND the owner's go for it
(config/tokenpass.json), and its results need the owner's approval before anything reaches the site.

Order is code's, never a model's: standing before less sure, then the project's own disagreement score
(reasoning/scorers.py, score_unresolved_contradictions: closeness of the two claims, neither paper citing the other, both
read in full), then the pair's id.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.extraction import tokenpass_client as TP  # noqa: E402

_s = importlib.util.spec_from_file_location("test4_for_jobs", Path(__file__).with_name("test4.py"))
T4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T4)

OUT = REPO / "data" / "qa" / "tokenpass"
REPORT = REPO / "docs" / "runs" / "tokenpass-dryrun.md"
TIERS = ("standing disagreement", "less sure disagreement", "no listed disagreement")
PAD = T4.PAD
NEAR_CHARS = 5000                              # a cached text shorter than this is not a full paper (tools/launch)


def _wid(x: str) -> str:
    return (x or "").rsplit("/", 1)[-1].split(":")[-1]


def cites(slug: str) -> set[tuple[str, str]]:
    """(citing, cited) paper ids inside one library, from the committed OpenAlex records."""
    from backend.app.corpus import records
    s = records.load(slug)
    return {(_wid(r["id"]), _wid(w)) for r in s["records"] + s["rejected_records"] for w in r.get("referenced_works") or []}


def strength(rows: list[dict], edges: set, read_in_full: set[str]) -> dict[str, float]:
    """The project's own score for each pair, by its own code."""
    from backend.app.reasoning.scorers import score_unresolved_contradictions
    rels = [SimpleNamespace(id=r["slug"], from_paper_id=r["wids"][0], to_paper_id=r["wids"][1], similarity=r["similarity"],
                            from_claim_id=r["claims"][0], to_claim_id=r["claims"][1], evidence_note="") for r in rows]
    papers = {w: SimpleNamespace(input_source="fulltext" if w in read_in_full else "abstract") for r in rows for w in r["wids"]}
    corpus = SimpleNamespace(_loaded=SimpleNamespace(extractions={}), contradictions=rels, citation_edges=edges, papers=papers)
    return {o.contradiction_ids[0]: o.score for o in score_unresolved_contradictions(corpus)}


def disagreements() -> list[dict]:
    """The 189 pairs, strongest first. Status comes from the re-check files as the site reads them."""
    from backend.app.api.contradiction_audit import _key, load_current
    from backend.app.grow import core
    from tools.launch import disagreement_papers as D
    from tools.launch import passages as P
    rows, status, ids = [], {}, {}
    for slug in sorted({p["lib"] for p in D.pairs()}):
        for c in json.loads((REPO / "data" / "domains" / slug / "reasoning" / "contradictions.json").read_text())["items"]:
            ids[(slug, c["a_paper_id"], c["b_paper_id"], c["a_text"], c["b_text"])] = [c["from_claim_id"], c["to_claim_id"]]
        for v in load_current(slug).get("verdicts", []):
            if v.get("rechecked"):
                status[(slug, _key(v["a_paper_id"], v["b_paper_id"], v.get("a_text_starts", ""), v.get("b_text_starts", "")))] = v
    for d in P.dossier():
        a, b = d["sides"]
        v = status[(d["lib"], _key(f"openalex:{a['wid']}", f"openalex:{b['wid']}", a["claim"], b["claim"]))]
        tier = 0 if v["verdict"] == "genuine" else 1 if v.get("second_read") == "less_sure" else None
        if tier is None:
            continue                                                       # the 27 read as not a disagreement
        o = json.loads((D.PUB / "library" / d["lib"] / "opportunity" / f"{d['slug']}.json").read_text())
        rows.append({"slug": d["slug"], "library": d["lib"], "tier": tier, "wids": [a["wid"], b["wid"]],
                     "claims": ids[(d["lib"], o["a_paper_id"], o["b_paper_id"], o["a_text"], o["b_text"])],
                     "similarity": o["similarity"], "sides": d["sides"]})
    for slug in {r["library"] for r in rows}:
        mine = [r for r in rows if r["library"] == slug]
        full = {e["wid"] for e in core._library(slug)[1] if e.get("input_source") == "fulltext"}
        s = strength(mine, cites(slug), full)
        for r in mine:
            r["strength"] = round(s[r["slug"]], 4)
    return sorted(rows, key=lambda r: (r["tier"], -r["strength"], r["slug"]))


def reread(pairs: list[dict]) -> list[dict]:
    """Open-access papers whose library extraction came from the abstract, in the order of their strongest disagreement."""
    from backend.app.grow import core
    from backend.app.ingestion.fulltext import load_cached_fulltext
    oa = json.loads((REPO / "data" / "openalex_meta.json").read_text())["works"]
    first: dict[str, tuple[int, dict]] = {}
    for n, r in enumerate(pairs):
        for w in r["wids"]:
            first.setdefault(w, (n, r))
    out: dict[str, dict] = {}
    full = set()
    for slug in core.grow_slugs():
        for e in core._library(slug)[1]:
            w = e["wid"]
            if e.get("label") in ("off_domain", "excluded"):
                continue
            if e.get("input_source") == "fulltext":
                full.add(w)
            if not ((oa.get(w) or {}).get("open_access") or {}).get("is_oa"):
                continue
            n, r = first.get(w, (len(pairs), None))
            text = load_cached_fulltext(f"openalex:{w}")
            text = text if text and len(text) >= NEAR_CHARS else None
            row = out.setdefault(w, {"wid": w, "libraries": [], "tier": r["tier"] if r else 2, "strength": r["strength"] if r else None,
                                     "disagreement": r["slug"] if r else None, "text_chars": len(text) if text else None, "_n": n})
            row["libraries"].append(slug)
    rows = sorted((r for r in out.values() if r["wid"] not in full), key=lambda r: (r["_n"], r["wid"]))
    return [{k: v for k, v in r.items() if k != "_n"} for r in rows]


def overhead() -> tuple[int, int]:
    """Characters of the two prompts around the paper: production extraction and hardened study design."""
    from backend.app.corpus.run_batch_corpus import _make_renderer
    from backend.app.models import Paper, Source
    p = Paper(id="openalex:W0", source=Source.OPENALEX, source_id="W0", title="t", abstract="", fulltext="x")
    return len(_make_renderer("fulltext")._render(p)), len(T4.H.PROMPT)


def reread_tokens(rows: list[dict], typical: int) -> tuple[int, int]:
    """Both stages Test 4 covers (claims and study design), each reading the whole text, before the 1.5 pad. A paper whose text
    is not on this Mac yet counts at the typical length of the texts that are. Four characters to a token."""
    chars = sum(2 * (r["text_chars"] or typical) + sum(overhead()) for r in rows)
    out = sum(T4.OUT_TOKENS[(s, "fulltext")] for s in "AB")
    return round(chars / 4), out * len(rows)


def second_read(pairs: list[dict]) -> list[dict]:
    """The exact requests (Test 4's set D prompt). The model is not told the status or the first reader's reason."""
    from backend.app.ingestion.fulltext import load_cached_fulltext
    from backend.app.grow import core
    entries = {(slug, e["wid"]): e for slug in {p["library"] for p in pairs} for e in core._library(slug)[1]}
    out = []
    for n, p in enumerate(pairs):
        sides = []
        for x, y in (p["sides"], p["sides"][::-1]):
            e = entries[(p["library"], x["wid"])]
            text, kind = T4.shown(x["claim"], y["claim"], e.get("abstract") or "", load_cached_fulltext(f"openalex:{x['wid']}"))
            sides.append({**x, "shown": text, "kind": kind})
        r = T4.pair_request(f"D|{p['slug']}|{T4.PAIR_HASH}", sides)
        out.append({"slug": p["slug"], "library": p["library"], "tier": TIERS[p["tier"]], "strength": p["strength"], "wids": p["wids"],
                    "read_from": [s["kind"] for s in sides], "tokens": r["tokens"],
                    "prompt_sha256": T4.hashlib.sha256(r["prompt"].encode()).hexdigest()})
    return out


def shares(tin: float, tout: float) -> dict:
    cfg = TP.config()
    return {m: {p: TP.share(m, tin, tout, {**cfg, "plan": p}) for p in ("token-pass", "token-pass-plus")} for m in T4.CANDIDATES}


def row(name: str, n: int, tin: float, tout: float) -> str:
    s = shares(tin * PAD, tout * PAD)
    cells = " | ".join(f"{s[m]['token-pass']:.1%} / {s[m]['token-pass-plus']:.1%}" for m in T4.CANDIDATES)
    return f"| {name} | {n:,} | {tin * PAD / 1e6:.2f}M in, {tout * PAD / 1e6:.2f}M out | {cells} |"


def main() -> int:
    pairs = disagreements()
    papers = reread(pairs)
    local = [r["text_chars"] for r in papers if r["text_chars"]]
    typical = round(statistics.mean(local))
    second = second_read(pairs)
    OUT.mkdir(parents=True, exist_ok=True)
    note = "Prepared, not run (tools/qa/tokenpass_jobs.py). Order: standing, less sure, then the project's own disagreement score."
    (OUT / "second_read.json").write_text(json.dumps({"note": note, "prompt": T4.PAIR_HASH, "pairs": second}, indent=1) + "\n")
    (OUT / "fulltext_reread.json").write_text(json.dumps({"note": note, "papers": [
        {**r, "tier": TIERS[r["tier"]]} for r in papers]}, indent=1) + "\n")
    head = "| part | how many | tokens, padded x1.5 | " + " | ".join(m.split("/")[1] for m in T4.CANDIDATES) + " |"
    L = ["# Token Pass jobs: what they would use", "",
         "Free estimate by `tools/qa/tokenpass_jobs.py`. Nothing was sent. Each share is of ONE month's allowance, on the $5 plan / the "
         "$20 plan. A 5-hour window on the $5 plan allows 20% of the month; the tool stops itself at 19%.", "",
         "## (a) Full-text reads of open-access papers we read only from the abstract", "",
         head, "|:--|--:|:--|--:|--:|--:|"]
    for t, name in enumerate(TIERS):
        sub = [r for r in papers if r["tier"] == t]
        L.append(row(f"{name}: papers", len(sub), *reread_tokens(sub, typical)))
    L.append(row("all", len(papers), *reread_tokens(papers, typical)))
    have = [sum(1 for r in papers if r["tier"] == t and r["text_chars"]) for t in range(3)]
    L += ["", f"Each paper is read twice: claims, then study design. {len(local)} of the {len(papers):,} texts are on this Mac "
          f"({have[0]}, {have[1]} and {have[2]} by row), and count at their real length. The rest still have to be downloaded (free, and some "
          f"will fail) and count at {typical:,} characters, the mean of the ones we have. That is the weakest part of this estimate.", "",
          "## (b) Independent second read of the disagreements", "", head, "|:--|--:|:--|--:|--:|--:|"]
    for name in TIERS[:2]:
        sub = [r for r in second if r["tier"] == name]
        L.append(row(f"{name}s", len(sub), sum(r["tokens"] for r in sub), T4.OUT_TOKENS[("D", None)] * len(sub)))
    L.append(row("all", len(second), sum(r["tokens"] for r in second), T4.OUT_TOKENS[("D", None)] * len(second)))
    both = sum(all("passages" in k for k in r["read_from"]) for r in second)
    L += ["", f"Counted from the real prompts. {both} pairs show full-text passages for both papers; the others rest on an abstract for at "
          "least one. The model is not told the current status or the first reader's reason.", "",
          "Output sizes are Test 3's measured means for Gemini with thinking on (1,200 assumed for a second read, twice its pair answers). "
          "These models may think more or less; Test 4 measures it."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
