"""List test-2 Haiku deterministic errors on design, exposure, measurement, population, grouped by error type,
with each source sentence and Gemini's value. Free: reads committed test-2 outputs only.
  .venv/bin/python tools/qa/test2_errors.py   -> docs/runs/test2-haiku-errors.md"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
_s = importlib.util.spec_from_file_location("t2", Path(__file__).with_name("haiku_ab_test2.py"))
T = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T)
FIELDS = ("design", "exposure_or_intervention", "measurement", "population")


def kind(field: str, fv: dict, d: dict, text: str) -> str:
    v = str(fv["value"]).lower()
    if d["value"] and field == "design":
        if v == "randomized experiment" and not re.search("random", text or "", re.I):
            return "design: 'randomized' without randomization stated in the text"
        return f"design: value outside the allowed list ({v!r})"
    if d["value"]:
        return f"{field}: value of the wrong type"
    if d["quote"]:
        return "source sentence not verbatim in the text (paraphrased, merged or ellipsis)"
    if d["numbers"]:
        return "number in the value not in its own source sentence"
    return "other"


def main() -> int:
    plan = T.build_plan(json.loads(T.PLAN1.read_text()))
    raw_h, raw_g = T._load(T.RES_H), T._load(T.RES_G)
    groups: dict[str, list] = defaultdict(list)
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        hf, gf = T.fields_v2(r, raw_h.get(r["key"])), T.fields_v2(r, raw_g.get(r["key"]))
        if hf is None:
            groups["invalid output (no JSON object)"].append((r["paper_id"], "all", "", "", ""))
            continue
        for f in FIELDS:
            d = T.det_fail(f, hf[f], r["text"])
            if d["quote"] or d["numbers"] or d["value"]:
                g = (gf or {}).get(f, {})
                groups[kind(f, hf[f], d, r["text"])].append(
                    (r["paper_id"], f, hf[f]["value"], hf[f]["sentence"], g.get("final_value") if g.get("reported") else "not reported"))
    L = ["# Test 2: Haiku (low effort) deterministic errors on four fields, by type", "",
         "From the committed test-2 outputs (`data/qa/haiku/t2_results_*.jsonl`), scored by the committed test-2 checks. "
         "These types (not the individual items) feed the general rules of hardened prompt v2.", ""]
    for k, rows in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        L += [f"## {k} ({len(rows)})", "", "| paper | field | Haiku value | Haiku source sentence | Gemini value |", "|:--|:--|:--|:--|:--|"]
        for pid, f, v, s, g in rows:
            c = lambda x: str(x).replace("|", "\\|").replace("\n", " ")[:300]  # noqa: E731
            L.append(f"| {pid} | {f} | {c(v)} | {c(s)} | {c(g)} |")
        L.append("")
    (REPO / "docs" / "runs" / "test2-haiku-errors.md").write_text("\n".join(L))
    print({k: len(v) for k, v in groups.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
