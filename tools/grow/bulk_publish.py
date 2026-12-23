"""Bulk grow, stage 3: ONE combined publish PR for every library a bulk run grew.

  python tools/grow/bulk_publish.py --run 2026-12-22            # on the bulk branch, main merged in

Run on the branch that holds the run's data AND code, so the tree the e2e tests is the tree that merges.
Stages (--from and --to pick a range): prepare (coverage, authors, regenerate, queue new disagreements as Pending
review, commit) -> gates (the weekly gates: typecheck, build, full tests incl. frozen URLs / public surface /
query privacy, browser hunt, smoke incl. axe, claims guard; plus the browser privacy check, click-through and
the Lighthouse JS ceiling) -> e2e (the grow e2e ONCE on that commit; its marker is committed and verified) ->
pr (push, one PR). Any failure stops before the push. No paid API call.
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


STAGES = ("prepare", "gates", "e2e", "pr")
MARKER = "docs/releases/growth-e2e-passed.json"
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"


def published_items(W) -> dict:
    """W.items_snapshot() of the site as main has it, so a repeated prepare compares with what is live."""
    import json
    data = "frontend/public"
    show = lambda p: json.loads(W.git("show", f"origin/main:{data}{p}"))  # noqa: E731
    out = {}
    for lib in show("/data/libraries.json")["libraries"]:
        items = show(f"{lib['snapshot_path']}/opportunities.json")["items"]
        out[lib["slug"]] = {it["slug"]: {"headline": it["consumer"]["headline"], "verdict": it.get("verdict"),
                                         "kind": it["consumer"]["kind_id"]} for it in items}
    return out


def _dirty(W) -> list[str]:
    return [ln.split(maxsplit=1)[1] for ln in W.git("status", "--porcelain").splitlines() if ln.strip()]


def publish(run: str, W=None, start: str = "prepare", stop: str = "pr") -> dict:
    W = W or weekly()
    branch = W.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch == "main":
        return {"ok": False, "why": "publish runs from the bulk branch, never on main"}
    W.git("fetch", "origin", "main")
    if W.sh(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"], check=False).returncode != 0:
        return {"ok": False, "why": "main moved: merge origin/main into this branch first"}
    stages = STAGES[STAGES.index(start):STAGES.index(stop) + 1]
    before = published_items(W) if "prepare" in stages else None
    if "prepare" in stages:
        stray = [p for p in _dirty(W) if not p.strip(chr(34)).startswith(("data/", "docs/", "frontend/public/"))]
        if stray:
            return {"ok": False, "why": f"non-data changes in the tree: {stray[:5]}"}
        W.sh([W.PY, "tools/grow/bulk_coverage.py"])
        W.sh([W.PY, "-m", "backend.app.corpus.paper_meta", "fill"])
        W.regenerate()
        W.sh([W.PY, "-m", "backend.app.provenance.labels", "queue", "--kind", "disagreement"])
        for m in (("provenance.labels", "write"), ("provenance.ledger",), ("api.questions",), ("api.highlights",)):
            W.sh([W.PY, "-m", f"backend.app.{m[0]}", *m[1:]])       # everything that shows the queued state
        diff = W.diff_items(before, W.items_snapshot())
        lines = W.diff_lines(diff)
        print("\n".join(lines))
        lost = [r["id"] for d in diff.values() for r in d["removed_shown"] if r["id"].startswith("opp-contra-")]
        if W.unexplained(diff) or lost:
            return {"ok": False, "why": f"results left without a reason: {(W.unexplained(diff) + lost)[:10]}"}
        W.changelog(run, lines)
        W.git("add", "-A")
        W.git("commit", "-m", f"Bulk grow {run}: new papers across libraries (Machine-generated; new disagreements "
                              "Pending review)" + TRAILER)
    if _dirty(W):
        return {"ok": False, "why": "uncommitted changes: the gates must test what is committed"}
    if "gates" in stages:
        res = W.gates() + extra_gates(W)
        failed = [g["gate"] for g in res if not g.get("ok")]
        if failed:
            return {"ok": False, "why": f"gates failed: {failed}", "branch": branch, "gates": res}
        if _dirty(W):
            return {"ok": False, "why": f"the gates changed tracked files: {_dirty(W)[:5]}"}
    if "e2e" in stages:
        if W.sh([W.PY, "tools/grow/e2e_mock.py"], check=False, timeout=8 * 3600).returncode != 0:
            return {"ok": False, "why": "grow e2e failed on the final commit", "branch": branch}
        W.git("add", MARKER)
        W.git("commit", "-m", "Grow e2e passed on this tree (marker)" + TRAILER)
    if "pr" not in stages:
        return {"ok": True, "branch": branch, "why": f"stopped after {stop}, as asked"}
    if W.sh([W.PY, "tools/grow/e2e_mock.py", "--verify-marker", "HEAD"], check=False).returncode != 0:
        return {"ok": False, "why": "the e2e marker does not match this commit", "branch": branch}
    W.git("push", "-u", "origin", branch)
    W.sh(["gh", "pr", "create", "--base", "main", "--head", branch, "--title", f"Bulk grow {run}",
          "--body", f"Bulk grow run {run}, all libraries in one PR. Every gate and the grow e2e passed on this tree. "
                    "New items are Machine-generated; new disagreements are Pending review and not featured until "
                    "audited. Run report: docs/runs/bulk-all.md\n\n"
                    "🤖 Generated with [Claude Code](https://claude.com/claude-code)"])
    return {"ok": True, "branch": branch}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--from", dest="start", choices=STAGES, default="prepare")
    ap.add_argument("--to", dest="stop", choices=STAGES, default="pr")
    a = ap.parse_args(argv)
    if STAGES.index(a.stop) < STAGES.index(a.start):
        ap.error("--to is before --from")
    r = publish(a.run, start=a.start, stop=a.stop)
    for g in r.get("gates") or []:
        if not g.get("ok"):
            print(f"--- {g['gate']}\n{g.get('tail', '')}")
    print(r.get("why") or f"PR opened from {r['branch']}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
