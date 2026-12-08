"""Run the study-design extraction (schema v1) as ONE Gemini batch per step.

  python -m backend.app.studydesign.run --step diet-pairs --cap 15            # dry run (free)
  python -m backend.app.studydesign.run --step diet-pairs --cap 15 --pay      # paid, batch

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
import json
import os
import time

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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Study-design extraction, one batch per step")
    ap.add_argument("--step", required=True)
    ap.add_argument("--cap", type=float, required=True, help="₹, hard cap for this step")
    ap.add_argument("--pay", action="store_true")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.step, cap=a.cap, pay=a.pay), indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
