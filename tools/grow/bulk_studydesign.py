"""Study-design stage with prompt v3 (owner decision 2026-12-20): separate from extraction, with its own dry run
and cap. Haiku 5.5 at medium effort (config/bulk_grow.json), enforced output format, then the validation gate
(backend/app/quality/gate.py): a value whose quote or numbers are not in the paper, or that fails a deterministic
check, is stored as "not verified" and logged. Until this stage runs for a paper, its study-design fields show
"not yet extracted".

  .venv/bin/python tools/grow/bulk_studydesign.py --dry-run                      # free: writes docs/runs/bulk-studydesign-dryrun.md
  .venv/bin/python tools/grow/bulk_studydesign.py --pay --cap <₹> --run <date>   # paid; re-run resumes, never pays twice
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.studydesign import v3  # noqa: E402

CFG = json.loads((REPO / "config" / "bulk_grow.json").read_text())
FX, PAD = 84.0, 1.5
# measured, test 3: Haiku medium study design per paper (batch, unpadded)
PER_PAPER_USD = {"abstract": 0.00048, "fulltext": 0.00254}
SD_DIR = REPO / "data" / "studydesign"
STATE_DIR = REPO / "data" / "bulk" / "studydesign"


def todo(libs: list[str] | None = None) -> list[dict]:
    """Papers in the built, non-frozen libraries without a study-design record."""
    from backend.app.grow import core
    out = []
    for slug in libs or [s for s in CFG["deepen"] if s in core.grow_slugs()]:
        _pre, entries, _ = core._library(slug)
        for e in entries:
            if e.get("label") in ("off_domain", "excluded") or (SD_DIR / slug / f"{e['wid']}.json").exists():
                continue
            out.append({"slug": slug, "entry": e, "src": "fulltext" if e.get("input_source") == "fulltext" else "abstract"})
    return out


def project_usd(items: list[dict]) -> float:
    return sum(PER_PAPER_USD[i["src"]] for i in items) * PAD


def requests(items: list[dict]) -> list[dict]:
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    out = []
    for it in items:
        p = _paper_from_entry(it["entry"])
        text = p.fulltext if it["src"] == "fulltext" and p.fulltext else (p.abstract or "")
        if not text:
            continue
        pid = f"openalex:{it['entry']['wid']}"
        out.append({"key": v3.cache_key(pid), "paper_id": pid, "slug": it["slug"], "wid": it["entry"]["wid"],
                    "src": it["src"] if text == p.fulltext else "abstract", "text": text,
                    "prompt": v3.render(p.title, text, it["src"])})
    return out


def store(r: dict, raw: str, *, run: str, model: str) -> int:
    """Validate (v3), gate, write data/studydesign/<slug>/<wid>.json; returns the number of withheld values."""
    from backend.app.quality import gate as G
    sd = v3.validate(raw, paper_id=r["paper_id"], text=r["text"], source=r["src"], model=model)
    fields = {k: fv.model_dump() for k, fv in sd.fields.items()}
    fields, withheld = G.gate_fields(fields, r["text"], paper_id=r["paper_id"], designs=v3.DESIGNS,
                                     directions=v3.DIRECTIONS)
    d = sd.model_dump(mode="json")
    d["fields"] = fields
    (SD_DIR / r["slug"]).mkdir(parents=True, exist_ok=True)
    (SD_DIR / r["slug"] / f"{r['wid']}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    G.log_withheld(REPO / "data" / "domains" / r["slug"] / "withheld.jsonl", withheld, run=run, provider="haiku")
    return len(withheld)


def pay(reqs: list[dict], *, cap_inr: float, run: str) -> dict:
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    sp = STATE_DIR / f"{run}.json"
    st = json.loads(sp.read_text()) if sp.exists() else {}
    hb = A.AnthropicBatchClient(schema=A.flat_answer_schema(v3.FIELDS), effort=CFG["effort"])
    if not st.get("batch"):
        proj = project_usd([{"src": r["src"]} for r in reqs])
        if proj * FX > cap_inr:
            raise SystemExit(f"REFUSED, nothing submitted: stage cap ₹{cap_inr:.0f} < projection ₹{proj * FX:.2f} (padded)")
        M.guard(proj, pay=True, cap_inr=cap_inr)
        pf = A.preflight_formats(hb._client(), {"studydesign": hb._schema})
        billed = {f"sd_preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}
        if billed:
            M.record_batch(billed, stage="bulk_studydesign_preflight", model=A.cache_model_id(), price_mult=2.0)
        bad = {k: e for k, (e, _u) in pf.items() if e}
        if bad:
            raise SystemExit(f"format pre-flight REFUSED, nothing submitted: {bad}")
        st = {"batch": hb.submit({r["key"]: r["prompt"] for r in reqs}, display_name=f"researchmap-sd-{run}"),
              "keys": [r["key"] for r in reqs], "recorded": False, "stored": False}
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(st))
    job = hb.poll(st["batch"])
    if not job.done:
        raise SystemExit("batch running: re-run the same command to collect (nothing is paid twice)")
    ids = {A._custom_id(k): k for k in st["keys"]}
    res = hb.results_with_usage(job, key_of=lambda c: ids.get(c, c))
    if not st["recorded"]:
        st["billed_usd"] = M.record_batch(res, stage="bulk_studydesign", model=A.cache_model_id())
        st["recorded"] = True
        sp.write_text(json.dumps(st))
    if not st["stored"]:
        by_key = {r["key"]: r for r in reqs}
        st["withheld"] = sum(store(by_key[k], v[0], run=run, model=A.cache_model_id()) for k, v in res.items() if k in by_key)
        st["stored"], st["returned"] = True, len(res)
        sp.write_text(json.dumps(st))
    return st


def write_dryrun(path: Path, items: list[dict]) -> None:
    by: dict[str, list] = {}
    for i in items:
        by.setdefault(i["slug"], []).append(i)
    L = [f"# Study-design stage (prompt v3, {v3.PROMPT_HASH}): free dry run ({dt.date.today().isoformat()})", "",
         f"{CFG['model']}, {CFG['effort']} effort, enforced format, then the validation gate. Cost per paper measured in "
         "test 3 (Haiku medium, study design), padded x1.5, ₹84/$. Its own cap; never started by extraction.", "",
         "| library | papers without study design | of which full text | Haiku $ (padded) |", "|:--|--:|--:|--:|"]
    for s, xs in by.items():
        L.append(f"| {s} | {len(xs)} | {sum(x['src'] == 'fulltext' for x in xs)} | {project_usd(xs):.2f} |")
    t = project_usd(items)
    L += [f"| **total** | {len(items)} | {sum(x['src'] == 'fulltext' for x in items)} | **{t:.2f} (₹{t * FX:,.0f})** |", "",
          "Run after extraction: papers added by bulk grow appear here then."]
    path.write_text("\n".join(L) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--dry-run", action="store_true")
    m.add_argument("--pay", action="store_true")
    ap.add_argument("--cap", type=float, help="₹ cap for this stage (required with --pay)")
    ap.add_argument("--run", default=dt.date.today().isoformat())
    a = ap.parse_args(argv)
    items = todo()
    if a.dry_run:
        out = REPO / "docs" / "runs" / "bulk-studydesign-dryrun.md"
        write_dryrun(out, items)
        print(f"dry run written: {out.relative_to(REPO)} ({len(items)} papers)")
        return 0
    if a.cap is None:
        raise SystemExit("--pay needs --cap (₹)")
    st = pay(requests(items), cap_inr=a.cap, run=a.run)
    print(f"study design: {st.get('returned', 0)} returned, {st.get('withheld', 0)} values withheld (not verified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
