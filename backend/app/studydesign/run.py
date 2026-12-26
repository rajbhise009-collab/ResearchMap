"""Run the study-design extraction (schema v1) as ONE Gemini batch per step.

  python -m backend.app.studydesign.run --step diet-pairs --cap 15            # dry run (free)
  python -m backend.app.studydesign.run --step diet-pairs --cap 15 --pay      # paid, batch
  python -m backend.app.studydesign.run --dry-run-all                         # free: every live library, priced,
                                                                              # writes docs/runs/pico-dryrun.md

Steps (the owner's order): diet-pairs (the papers in the diet library's
disagreement pairs), library:<slug> (every paper in that library).

Money: free dry run first (projected cost, padded x1.5); --pay needs --cap
(₹): the step is refused if its padded projection exceeds the cap, and every
paid call is refused past ledger-now + cap (RUN_CAP_LEDGER_INR, checked at
call time). Batch mode only. The batch is submitted once (its state is kept
in data/studydesign/<slug>/_batch_state.json and resumed, never re-paid)
and billed to the ledger exactly once, at collection.

A paper already extracted with the same prompt is skipped (free). Each
result is validated by code (extract.validate: quotes checked against the
paper text, allowed values) and written to data/studydesign/<slug>/<wid>.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
from pathlib import Path

from backend.app.config import REPO_ROOT, get_settings
from backend.app.studydesign import extract as SD

OUT = REPO_ROOT / "data" / "studydesign"
MULT = 1.5


def papers_for(step: str) -> tuple[str, list[dict]]:
    if step == "diet-pairs":
        slug, wids = "diet-and-mortality", SD.disagreement_papers("diet-and-mortality")
    elif step.startswith("library:"):
        slug, wids = step.split(":", 1)[1], None
    else:
        raise SystemExit(f"unknown step {step!r}")
    pre = json.loads((REPO_ROOT / "data" / "domains" / slug / "prelabelled.json").read_text())
    return slug, [e for e in pre["entries"] if wids is None or e["wid"] in wids]


def todo(slug: str, entries: list[dict]) -> list[dict]:
    out = []
    for e in entries:
        f = OUT / slug / f"{e['wid']}.json"
        if f.exists() and json.loads(f.read_text()).get("prompt_hash") == SD.PROMPT_HASH:
            continue
        text, src = SD._paper_text(e)
        if not text:
            continue
        out.append({"entry": e, "text": text, "src": src, "prompt": SD.render(e.get("title") or "", text, src)})
    return out


def projection(items: list[dict]) -> float:
    from backend.app.extraction.pricing import cost
    from backend.app.extraction.rate_limiter import estimate_tokens
    tin = sum(estimate_tokens(i["prompt"]) for i in items)
    return cost(tin, len(items) * SD.OUT_TOKENS, batch=True) * 84.0


def run(step: str, *, cap: float, pay: bool, client=None, wait_s: float = 6 * 3600) -> dict:
    slug, entries = papers_for(step)
    items = todo(slug, entries)
    proj = projection(items)
    res = {"step": step, "library": slug, "papers": len(entries), "to_extract": len(items),
           "projected_inr": round(proj, 2), "padded_inr": round(proj * MULT, 2), "cap_inr": cap}
    if not pay or not items:
        res["status"] = "dry run: nothing spent" if not pay else "nothing to extract"
        return res
    if proj * MULT > cap:
        res["status"] = f"refused: padded projection ₹{proj * MULT:.2f} exceeds the cap ₹{cap:.2f}"
        return res
    from backend.app.extraction.batch_client import record_batch_usage
    from backend.app.extraction.spend_gate import preflight
    from backend.app.extraction.spend_ledger import SpendLedger
    l0 = SpendLedger.load().snapshot()["cumulative_inr"]
    os.environ["RUN_CAP_LEDGER_INR"] = str(round(l0 + cap, 6))
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    sp = d / "_batch_state.json"
    model = get_settings().gemini_model
    if client is None:
        from backend.app.extraction.batch_client import GeminiBatchClient
        client = GeminiBatchClient(model_name=model)
    by_pid = {f"openalex:{i['entry']['wid']}": i for i in items}
    if sp.exists():
        st = json.loads(sp.read_text())
    else:
        preflight(stage=f"studydesign_{slug}", projected_inr=proj, n_calls=len(items), multiplier=MULT)
        bid = client.submit({pid: i["prompt"] for pid, i in by_pid.items()},
                            display_name=f"researchmap-studydesign-{slug}")
        st = {"batch_id": bid, "n": len(items), "pids": sorted(by_pid), "projected_inr": proj,
              "ledger_recorded": False, "submitted_at": time.time(), "prompt_hash": SD.PROMPT_HASH}
        sp.write_text(json.dumps(st, indent=1))
    job = client.wait(st["batch_id"], poll_interval_s=30, timeout_s=wait_s)
    if not job.done:
        res["status"] = f"pending: batch {st['batch_id']} still {job.state} (state kept; rerun to collect)"
        return res
    if not job.succeeded:
        res["status"] = f"failed: batch ended {job.state}"
        sp.unlink()
        return res
    with_usage = client.results_with_usage(job)
    if not st.get("ledger_recorded"):
        st["recorded_inr"] = record_batch_usage(with_usage, stage=f"studydesign_{slug}", model=model)
        st["ledger_recorded"] = True
        sp.write_text(json.dumps(st, indent=1))
    ok, bad = 0, []
    for pid, (text, _u) in sorted(with_usage.items()):
        i = by_pid.get(pid)
        if i is None:
            continue
        try:
            sd = SD.validate(text, paper_id=pid, text=i["text"], source=i["src"], model=f"gemini:{model}")
        except Exception as e:  # noqa: BLE001  (unparseable answer: recorded, nothing guessed)
            bad.append((pid, type(e).__name__))
            continue
        (d / f"{i['entry']['wid']}.json").write_text(json.dumps(sd.model_dump(), ensure_ascii=False, indent=1))
        ok += 1
    sp.unlink()
    res.update(status="collected", extracted=ok, failed=bad, recorded_inr=round(st["recorded_inr"], 4),
               ledger_after_inr=round(SpendLedger.load().snapshot()["cumulative_inr"], 4))
    return res


REPORT = REPO_ROOT / "docs" / "runs" / "pico-dryrun.md"
FROZEN = "llm-calibration"      # the frozen library: its papers are not in data/domains, so no step covers it


def plan_all(slugs: list[str] | None = None) -> list[dict]:
    """Free: for every live library, how many papers already have study-design fields with this prompt, how many
    have no text to read, and what the rest would cost as one batch per library."""
    if slugs is None:
        from backend.app.api import registry
        slugs = [l["slug"] for l in registry.built()]
    rows = []
    for slug in slugs:
        if slug == FROZEN:
            rows.append({"library": slug, "covered": False})
            continue
        _, entries = papers_for(f"library:{slug}")
        items = todo(slug, entries)
        sent = {i["entry"]["wid"] for i in items}
        done = sum(1 for e in entries if (OUT / slug / f"{e['wid']}.json").exists()
                   and json.loads((OUT / slug / f"{e['wid']}.json").read_text()).get("prompt_hash") == SD.PROMPT_HASH)
        from backend.app.extraction.rate_limiter import estimate_tokens
        tin = sum(estimate_tokens(i["prompt"]) for i in items)
        proj = projection(items)
        rows.append({"library": slug, "covered": True, "papers": len(entries), "done": done,
                     "no_text": len(entries) - done - len(sent), "to_extract": len(items),
                     "fulltext": sum(1 for i in items if i["src"] == "fulltext"), "input_tokens": tin,
                     "output_tokens": len(items) * SD.OUT_TOKENS, "projected_inr": round(proj, 2),
                     "padded_inr": round(proj * MULT, 2)})
    return rows


def write_report(rows: list[dict], status: dict, path: Path | None = None, today: str | None = None) -> str:
    import math
    today = today or dt.date.today().isoformat()
    cov = [r for r in rows if r["covered"]]
    tot = {k: sum(r[k] for r in cov) for k in ("papers", "done", "no_text", "to_extract", "fulltext", "input_tokens",
                                                 "output_tokens", "projected_inr", "padded_inr")}
    avail = status["available_inr"]
    lines = [
        "# Population, exposure and outcomes for every live paper: free dry run",
        "",
        f"Run on {today}. Nothing was spent and no model was called: this counts what would be sent and prices it. "
        "The extraction is the existing study-design pass (schema study-design-v1, prompt "
        f"`{SD.PROMPT_HASH}`), the one already run on {tot['done']} live papers: population, design, sample size, "
        "follow-up, exposure or intervention, outcome definition, measurement, datasets and more, each value with the "
        "sentence it was copied from. Papers already extracted with this prompt are skipped, so only the rest are priced.",
        "",
        "## What would be extracted",
        "",
        "| Library | Live papers | Already extracted | No text to read | **To extract** | of which full text | "
        "Projected | Padded x1.5 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in cov:
        lines.append(f"| {r['library']} | {r['papers']} | {r['done']} | {r['no_text']} | **{r['to_extract']}** | "
                     f"{r['fulltext']} | ₹{r['projected_inr']:.2f} | ₹{r['padded_inr']:.2f} |")
    lines += [
        f"| **All** | {tot['papers']} | {tot['done']} | {tot['no_text']} | **{tot['to_extract']}** | {tot['fulltext']} | "
        f"**₹{tot['projected_inr']:.2f}** | **₹{tot['padded_inr']:.2f}** |",
        "",
    ]
    for r in rows:
        if not r["covered"]:
            lines.append(f"- Not included: **{r['library']}**, the frozen library. Its papers are not in "
                         "`data/domains`, so no step reads them, and its subject (language-model calibration) has no "
                         "study populations or exposures to extract. Adding it would need a new step.")
    lines += [
        "",
        "## Projected cost (Gemini batch, the same model and pricing as the earlier study-design runs)",
        "",
        f"- Input: about {tot['input_tokens']:,} tokens. Output: {tot['output_tokens']:,} tokens ({SD.OUT_TOKENS:,} per "
        "paper, measured on the first study-design run: answer plus thinking tokens).",
        f"- **Projected: ₹{tot['projected_inr']:.2f}. Padded x1.5 (what each cap is checked against): "
        f"₹{tot['padded_inr']:.2f}.**",
        f"- Money rule (config/money.json): remaining ₹{status['remaining_inr']:.2f}, minus batches already submitted "
        f"and not yet billed (₹{status['pending_inr']:.2f}) = available ₹{avail:.2f}. "
        + ("The padded total fits." if tot["padded_inr"] <= avail else
           "**The padded total does NOT fit the available budget: dispatch only the libraries that fit.**"),
        "",
        "## Dispatch (owner only), one batch per library",
        "",
        "```",
    ]
    left = avail
    for r in sorted(cov, key=lambda r: r["padded_inr"]):     # cheapest first, so the most libraries fit
        if not r["to_extract"]:
            continue
        cmd = f"python -m backend.app.studydesign.run --step library:{r['library']} --cap {math.ceil(r['padded_inr']):g} --pay"
        if r["padded_inr"] <= left:
            lines.append(cmd)
            left -= r["padded_inr"]
        else:
            lines.append(f"# does not fit what is left of the budget (padded ₹{r['padded_inr']:.2f} > ₹{left:.2f}): {cmd}")
    lines += [
        "python -m backend.app.api.multi_library_export      # publishes the new fields on paper pages",
        "```",
        "",
        "Each command is refused by code if its padded projection exceeds `--cap`, and every paid call is refused past "
        "the ledger total plus the cap. One batch per library, submitted once and billed once at collection; re-run the "
        "same command to collect a pending batch. Papers already extracted are skipped for free.",
        "",
        "## What the extraction does and does not do",
        "",
        "- The model copies a value and the exact sentence it came from for each field; a value the paper does not give "
        "is \"not reported\". Nothing is inferred.",
        "- Code checks each quoted sentence against the text the model was given. A quote that is not found is not "
        "accepted: the field becomes \"not reported\" with that reason, shown on the paper page.",
        "- No scoring and no ranking use these fields; the disagreement explainer compares them by rule.",
        "",
    ]
    text = "\n".join(lines)
    path = path or REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Study-design extraction, one batch per step")
    ap.add_argument("--step")
    ap.add_argument("--cap", type=float, help="₹, hard cap for this step")
    ap.add_argument("--pay", action="store_true")
    ap.add_argument("--dry-run-all", action="store_true",
                    help="free: every live library, writes docs/runs/pico-dryrun.md")
    a = ap.parse_args(argv)
    if a.dry_run_all:
        from backend.app.extraction import money
        rows = plan_all()
        write_report(rows, money.status())
        print(json.dumps([{k: r.get(k) for k in ("library", "to_extract", "padded_inr")} for r in rows], indent=1))
        return 0
    if not a.step or a.cap is None:
        ap.error("--step and --cap are needed (or --dry-run-all)")
    print(json.dumps(run(a.step, cap=a.cap, pay=a.pay), indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
