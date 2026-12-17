"""Run the effect-size extraction (schema v1) for every live disagreement paper, as ONE Gemini batch.

  python -m backend.app.effectsize.run --dry-run                 # free: projected paper count and cost; writes
                                                                 # docs/runs/effect-size-dryrun.md
  python -m backend.app.effectsize.run --cap 40 --pay            # paid, batch. ONLY on the owner's dispatch.

Money (same rule as backend/app/studydesign/run.py): a free dry run first (projected cost, padded x1.5); --pay needs
--cap (₹): the run is refused if its padded projection exceeds the cap or the money rule's available budget
(config/money.json), and every paid call is refused past ledger-now + cap (RUN_CAP_LEDGER_INR, checked at call time).
Batch mode only. The batch is submitted once (state in data/effectsize/_batch_state.json, resumed, never re-paid) and
billed to the ledger exactly once, at collection.

An item already extracted with the same prompt is skipped (free). Each result is validated by code
(extract.validate) and written to data/effectsize/<library>/<wid>-<claim_key>.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
from pathlib import Path

from backend.app.config import REPO_ROOT, get_settings
from backend.app.effectsize import extract as E

MULT = 1.5
FX = 84.0
REPORT = REPO_ROOT / "docs" / "runs" / "effect-size-dryrun.md"


def _entries(slug: str) -> dict[str, dict]:
    pre = json.loads((REPO_ROOT / "data" / "domains" / slug / "prelabelled.json").read_text())
    return {e["wid"]: e for e in pre["entries"]}


def plan(out: Path | None = None, pub: Path | None = None) -> dict:
    """Every live disagreement (paper, claim), split into what is already extracted, what has no text to read, and what
    would be sent."""
    from backend.app.studydesign import extract as SD
    out = out or E.OUT
    items = E.disagreement_items(pub)
    todo, done, no_text = [], 0, []
    ent: dict[str, dict] = {}
    for it in items:
        f = out / it["library"] / f"{it['wid']}-{it['claim_key']}.json"
        if f.exists() and json.loads(f.read_text()).get("prompt_hash") == E.PROMPT_HASH:
            done += 1
            continue
        ent.setdefault(it["library"], _entries(it["library"]))
        e = ent[it["library"]].get(it["wid"])
        text, src = SD._paper_text(e) if e else ("", "abstract")
        if not text:
            no_text.append(it)
            continue
        todo.append({**it, "entry": e, "text": text, "src": src,
                     "prompt": E.render((e or {}).get("title") or "", it["claim_text"], text, src)})
    return {"items": items, "todo": todo, "done": done, "no_text": no_text}


def projection(todo: list[dict]) -> dict:
    from backend.app.extraction.pricing import cost
    from backend.app.extraction.rate_limiter import estimate_tokens
    tin = sum(estimate_tokens(i["prompt"]) for i in todo)
    inr = cost(tin, len(todo) * E.OUT_TOKENS, batch=True) * FX
    return {"calls": len(todo), "input_tokens": tin, "output_tokens": len(todo) * E.OUT_TOKENS,
            "batch_inr": round(inr, 2), "padded_inr": round(inr * MULT, 2)}


def dispatch_cap(padded: float) -> float:
    """The smallest whole-rupee cap that covers the padded projection, if it fits the available budget."""
    import math
    return float(math.ceil(padded))


def write_report(p: dict, proj: dict, status: dict, path: Path | None = None, today: str | None = None) -> str:
    today = today or dt.date.today().isoformat()
    items, todo = p["items"], p["todo"]
    papers = {i["paper_id"] for i in items}
    by_lib: dict[str, int] = {}
    for i in todo:
        by_lib[i["library"]] = by_lib.get(i["library"], 0) + 1
    avail = status["available_inr"]
    cap = dispatch_cap(proj["padded_inr"])
    fits = proj["padded_inr"] <= avail
    cmd = f"python -m backend.app.effectsize.run --cap {cap:g} --pay"
    lines = [
        "# Effect sizes for disagreement papers: free dry run",
        "",
        f"Run on {today}. Nothing was spent and no model was called: this counts what would be sent and prices it.",
        "",
        "## What would be extracted",
        "",
        f"- Live disagreement results (every library, whatever the audit verdict; set-aside pages are live too): "
        f"{len({r for i in items for r in i['results']})}",
        f"- Distinct papers in them: {len(papers)}",
        f"- Distinct (paper, claim) items, one model call each: {len(items)}",
        f"- Already extracted with this prompt: {p['done']}",
        f"- No readable text (no abstract or full text in the corpus), skipped, listed below: {len(p['no_text'])}",
        f"- **Projected calls: {proj['calls']}**" + "".join(f" ({n} {lib})" for lib, n in sorted(by_lib.items())),
        "",
        "## Projected cost (Gemini batch, the same model and pricing as the study-design run)",
        "",
        f"- Input: about {proj['input_tokens']:,} tokens. Output: {proj['output_tokens']:,} tokens "
        f"({E.OUT_TOKENS:,} per call, the figure measured for the study-design run: answer plus thinking tokens).",
        f"- **Projected: ₹{proj['batch_inr']:.2f}. Padded x{1.5:g} (what the cap is checked against): ₹{proj['padded_inr']:.2f}.**",
        f"- Money rule (config/money.json): remaining ₹{status['remaining_inr']:.2f}, minus batches already submitted and "
        f"not yet billed (₹{status['pending_inr']:.2f}) = available ₹{avail:.2f}. "
        + ("The padded projection fits." if fits else "**The padded projection does NOT fit the available budget: "
                                                       "do not dispatch as is.**"),
        "",
        "## Dispatch (owner only)",
        "",
        "```",
        cmd if fits else f"# does not fit: padded ₹{proj['padded_inr']:.2f} > available ₹{avail:.2f}",
        "```",
        "",
        "The command is refused by code if the padded projection exceeds `--cap` or the money rule's budget, and every paid call "
        "is refused past the ledger total plus the cap. One batch, submitted once and billed once at collection. "
        "Re-run it to collect a pending batch. After it, `python -m backend.app.effectsize.publish` writes the pages' data.",
        "",
        "## What the extraction does and does not do",
        "",
        "- Extracts per item: effect measure, estimate, confidence interval (and its level), standard error, n, direction, each "
        "with the exact sentence it came from. A value the paper does not give is \"not reported\": nothing is inferred, "
        "converted or computed.",
        "- Code checks each value: the sentence is in the paper text; the number is in its sentence; the measure is allowed; "
        "units are sane; direction agrees with the sign; the interval contains the estimate; n is a positive whole number. "
        "A failure is shown as \"Not yet verified\" with the reason, never dropped.",
        "- No pooled estimate, no meta-analysis, no verdict.",
        "",
    ]
    if p["no_text"]:
        lines += ["## Skipped: no readable text", ""] + [f"- {i['paper_id']} ({i['library']})" for i in p["no_text"]] + [""]
    text = "\n".join(lines)
    path = path or REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text


def run(*, cap: float, pay: bool, client=None, wait_s: float = 6 * 3600, out: Path | None = None) -> dict:
    out = out or E.OUT
    p = plan(out)
    items = p["todo"]
    proj = projection(items)
    res = {"to_extract": len(items), "already": p["done"], "no_text": len(p["no_text"]),
           "projected_inr": proj["batch_inr"], "padded_inr": proj["padded_inr"], "cap_inr": cap}
    if not pay or not items:
        res["status"] = "dry run: nothing spent" if not pay else "nothing to extract"
        return res
    from backend.app.extraction import money
    avail = money.status()["available_inr"]
    if proj["padded_inr"] > cap:
        res["status"] = f"refused: padded projection ₹{proj['padded_inr']:.2f} exceeds the cap ₹{cap:.2f}"
        return res
    if proj["padded_inr"] > avail:
        res["status"] = f"refused: padded projection ₹{proj['padded_inr']:.2f} exceeds the money rule's available ₹{avail:.2f}"
        return res
    from backend.app.extraction.batch_client import record_batch_usage
    from backend.app.extraction.spend_gate import preflight
    from backend.app.extraction.spend_ledger import SpendLedger
    l0 = SpendLedger.load().snapshot()["cumulative_inr"]
    os.environ["RUN_CAP_LEDGER_INR"] = str(round(l0 + cap, 6))
    out.mkdir(parents=True, exist_ok=True)
    sp = out / "_batch_state.json"
    model = get_settings().gemini_model
    if client is None:
        from backend.app.extraction.batch_client import GeminiBatchClient
        client = GeminiBatchClient(model_name=model)
    by_key = {f"{i['paper_id']}#{i['claim_key']}": i for i in items}
    if sp.exists():
        st = json.loads(sp.read_text())
    else:
        preflight(stage="effectsize", projected_inr=proj["batch_inr"], n_calls=len(items), multiplier=MULT)
        bid = client.submit({k: i["prompt"] for k, i in by_key.items()}, display_name="researchmap-effectsize")
        st = {"batch_id": bid, "n": len(items), "keys": sorted(by_key), "projected_inr": proj["batch_inr"],
              "ledger_recorded": False, "submitted_at": time.time(), "prompt_hash": E.PROMPT_HASH}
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
        st["recorded_inr"] = record_batch_usage(with_usage, stage="effectsize", model=model)
        st["ledger_recorded"] = True
        sp.write_text(json.dumps(st, indent=1))
    ok, bad = 0, []
    for key, (text, _u) in sorted(with_usage.items()):
        i = by_key.get(key)
        if i is None:
            continue
        try:
            es = E.validate(text, paper_id=i["paper_id"], claim_text=i["claim_text"], text=i["text"], source=i["src"],
                            model=f"gemini:{model}")
        except Exception as e:  # noqa: BLE001  (unparseable answer: recorded, nothing guessed)
            bad.append((key, type(e).__name__))
            continue
        d = out / i["library"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{i['wid']}-{i['claim_key']}.json").write_text(json.dumps(es.model_dump(), ensure_ascii=False, indent=1))
        ok += 1
    sp.unlink()
    res.update(status="collected", extracted=ok, failed=bad, recorded_inr=round(st["recorded_inr"], 4),
               ledger_after_inr=round(SpendLedger.load().snapshot()["cumulative_inr"], 4))
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Effect-size extraction for disagreement papers (schema v1)")
    ap.add_argument("--dry-run", action="store_true", help="free: projected count and cost; writes docs/runs/effect-size-dryrun.md")
    ap.add_argument("--cap", type=float, help="₹, hard cap for the run (needed with --pay)")
    ap.add_argument("--pay", action="store_true", help="paid batch: ONLY on the owner's dispatch")
    a = ap.parse_args(argv)
    if a.pay:
        if a.cap is None:
            ap.error("--pay needs --cap")
        print(json.dumps(run(cap=a.cap, pay=True), indent=1, default=str))
        return 0
    from backend.app.extraction import money
    p = plan()
    proj = projection(p["todo"])
    write_report(p, proj, money.status())
    print(json.dumps({"calls": proj["calls"], "projected_inr": proj["batch_inr"], "padded_inr": proj["padded_inr"],
                      "report": str(REPORT.relative_to(REPO_ROOT))}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
