"""Lighthouse gate (mobile, simulated slow 4G), restated 2026-12-16.

Gate, per template:
  JS   gzipped initial-load script transfer: no heavier than the live baseline (5 % noise allowed),
       hard ceiling 160 KB.            Target 120 KB.
  LCP  median of N runs: no slower than the live baseline (5 % noise allowed).   Target 2.5 s.
  CLS  below 0.1.                      Target 0.05.
Targets are reported, not enforced.

  .venv/bin/python tools/qa/lh_gate.py --out FILE [--baseline FILE] [--runs 3] [--all]
  .venv/bin/python tools/qa/lh_gate.py --url https://www.research-map.com --out FILE   # measure live (a baseline)

Without --url it serves frontend/out with tools/qa/serve.py (RM_GZIP=1: text is compressed like Vercel).
Needs tools/qa/node_modules (lighthouse) and a Chromium from Playwright's cache. Prints a table and the
failures only. QA only.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_audit as DA  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LH = ROOT / "tools" / "qa" / "node_modules" / ".bin" / "lighthouse"
KEEP = {"home", "library", "library-page", "gaps", "papers", "about", "method", "accuracy", "briefs",
        "matrix", "questions", "paper", "finding", "topic", "record-disagreement", "record-open-question"}
JS_CEIL, JS_TARGET = 160.0, 120.0
LCP_TARGET, CLS_GATE, CLS_TARGET = 2500, 0.1, 0.05
NOISE = 1.05


def chrome() -> str:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        return p.chromium.executable_path


def one_run(base: str, path: str, env: dict) -> dict | None:
    with tempfile.NamedTemporaryFile(suffix=".json") as tf:
        subprocess.run([str(LH), f"{base}{path}", "--quiet", "--output=json", f"--output-path={tf.name}",
                        "--only-categories=performance,accessibility",
                        "--chrome-flags=--headless=new --no-sandbox"], env=env, capture_output=True, timeout=240)
        try:
            j = json.load(open(tf.name))
        except Exception:
            return None
    au = j["audits"]
    if "details" not in au.get("network-requests", {}):
        return None
    js = sum(i.get("transferSize", 0) for i in au["network-requests"]["details"]["items"] if i.get("resourceType") == "Script")
    return {"lcp_ms": au["largest-contentful-paint"]["numericValue"], "cls": au["cumulative-layout-shift"]["numericValue"],
            "js_kb": js / 1024, "perf": j["categories"]["performance"]["score"] * 100,
            "a11y": j["categories"]["accessibility"]["score"] * 100}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--baseline")
    ap.add_argument("--url")
    ap.add_argument("--port", default="8813")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    base = a.url.rstrip("/") if a.url else f"http://127.0.0.1:{a.port}"
    srv = None
    if not a.url:
        srv = subprocess.Popen([sys.executable, str(ROOT / "tools" / "qa" / "serve.py"), a.port], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, env=dict(os.environ, RM_GZIP="1"))
        time.sleep(2)
    env = dict(os.environ, CHROME_PATH=chrome())
    bl = {r["name"]: r for r in json.load(open(a.baseline))["rows"]} if a.baseline else {}
    rows, fails, targets_missed = [], [], 0
    try:
        for name, path in DA.pages():
            if not a.all and name not in KEEP:
                continue
            runs = [r for r in (one_run(base, path, env) for _ in range(a.runs)) if r]
            if not runs:
                fails.append({"name": name, "path": path, "why": "lighthouse produced no data"})
                print("ERROR", name, flush=True)
                continue
            r = {"name": name, "path": path, "runs": len(runs),
                 "lcp_ms": round(statistics.median(x["lcp_ms"] for x in runs)),
                 "cls": round(statistics.median(x["cls"] for x in runs), 3),
                 "js_kb": round(statistics.median(x["js_kb"] for x in runs), 1),
                 "perf": round(statistics.median(x["perf"] for x in runs)),
                 "a11y": round(statistics.median(x["a11y"] for x in runs))}
            why = []
            if r["js_kb"] >= JS_CEIL:
                why.append(f"JS {r['js_kb']} KB over the {JS_CEIL:.0f} KB ceiling")
            if r["cls"] >= CLS_GATE:
                why.append(f"CLS {r['cls']} over {CLS_GATE}")
            b = bl.get(name)
            if b:
                if r["js_kb"] > b["js_kb"] * NOISE:
                    why.append(f"JS {r['js_kb']} KB heavier than baseline {b['js_kb']} KB")
                if r["lcp_ms"] > b["lcp_ms"] * NOISE:
                    why.append(f"LCP {r['lcp_ms']} ms slower than baseline {b['lcp_ms']} ms")
            if r["js_kb"] >= JS_TARGET or r["lcp_ms"] >= LCP_TARGET or r["cls"] >= CLS_TARGET:
                targets_missed += 1
            r["fail"] = why
            rows.append(r)
            if why:
                fails.append(r)
            print({k: v for k, v in r.items() if k != "runs"}, flush=True)
    finally:
        if srv:
            srv.terminate()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"rows": rows, "failures": fails}, indent=1))
    print(f"\n{len(rows)} templates, {len(fails)} fail the gate, {targets_missed} miss a target -> {a.out}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
