"""Bulk grow, stage 3: ONE combined publish PR for every library a bulk run grew.

  python tools/grow/bulk_publish.py --run 2026-12-21            # from main, after haiku-ab is merged

Order: refuse unless on main with only data changes from the run -> regenerate (deterministic scorers,
labels, exports) -> queue new disagreements as Pending review -> branch bulk-grow/<run> -> gates (the
weekly gates: typecheck, build, full tests incl. frozen URLs / public surface / query privacy, browser
hunt, smoke incl. axe, claims guard; plus the browser privacy check, click-through and the Lighthouse JS
ceiling) -> commit -> the grow e2e ONCE on that final commit -> push -> one PR. Any failure stops before
the push; the branch stays local for inspection. No API call, no spend.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def weekly():
    spec = importlib.util.spec_from_file_location("run_weekly", REPO / "tools" / "grow" / "run_weekly.py")
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    return W


def extra_gates(W) -> list[dict]:
    out = []
    r = W._serve(lambda base: W.sh([W.PY, "tools/qa/query_privacy.py", base], check=False, timeout=3600))
    out.append(W._gate_result("query privacy (browser)", r))
    out.append(W._gate_result("click-through", W.sh([W.PY, "tools/qa/clickthrough.py", "--port", "8815", "--out",
                                                     str(REPO / "data" / "bulk" / "clickthrough.json")],
                                                    check=False, timeout=3600)))
    out.append(W._gate_result("JS ceiling (Lighthouse)", W.sh([W.PY, "tools/qa/lh_gate.py", "--out",
                                                               str(REPO / "data" / "bulk" / "lh.json")],
                                                              check=False, timeout=3600)))
    return out


def publish(run: str, W=None) -> dict:
    W = W or weekly()
    if W.git("rev-parse", "--abbrev-ref", "HEAD").strip() != "main":
        return {"ok": False, "why": "publish runs from main (merge haiku-ab first)"}
    dirty = [ln[3:] for ln in W.git("status", "--porcelain").splitlines() if ln.strip()]
    if not dirty:
        return {"ok": False, "why": "nothing to publish"}
    stray = [p for p in dirty if not p.startswith(("data/", "frontend/public/"))]
    if stray:
        return {"ok": False, "why": f"non-data changes in the tree: {stray[:5]}"}
    W.regenerate()
    W.sh([W.PY, "-m", "backend.app.provenance.labels", "queue", "--kind", "disagreement"])
    branch = f"bulk-grow/{run}"
    W.git("checkout", "-b", branch)
    res = W.gates() + extra_gates(W)
    failed = [g["gate"] for g in res if not g.get("ok")]
    if failed:
        return {"ok": False, "why": f"gates failed: {failed}", "branch": branch, "gates": res}
    W.git("add", "-A")
    W.git("commit", "-m", f"Bulk grow {run}: new papers across libraries (Machine-generated; new disagreements "
                          "Pending review)")
    e2e = W.sh([W.PY, "tools/grow/e2e_mock.py"], check=False, timeout=6 * 3600)
    if e2e.returncode != 0:
        return {"ok": False, "why": "grow e2e failed on the final commit", "branch": branch}
    W.git("push", "-u", "origin", branch)
    W.sh(["gh", "pr", "create", "--base", "main", "--head", branch, "--title", f"Bulk grow {run}",
          "--body", f"Bulk grow run {run}, all libraries in one PR. Every gate and the grow e2e passed on this commit. "
                    "New items are Machine-generated; new disagreements are Pending review and not featured until "
                    f"audited. Run report: docs/runs/bulk-grow-{run}.md"])
    return {"ok": True, "branch": branch}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    r = publish(ap.parse_args(argv).run)
    print(r.get("why") or f"PR opened from {r['branch']}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
