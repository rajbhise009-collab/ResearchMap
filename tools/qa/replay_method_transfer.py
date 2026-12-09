#!/usr/bin/env python3
"""Replay the weekly runs offline: method-transfer leads as published (old
method) vs the stable registry (backend/app/reasoning/stable_holes.py).
Free: no API call, no LLM; confirmations are read from the recorded files.

  python tools/qa/replay_method_transfer.py            # prints the before/after churn tables
  python tools/qa/replay_method_transfer.py --json     # also writes data/qa/method_transfer_replay.json (/accuracy)

Builds a scratch copy of this checkout's code, and for each weekly grow
commit below unpacks that commit's data/ into it, then steps the registry
(seeded at the first commit). Numbers on /findings/method-transfer-stability/.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="rm-replay-"))
    tree = tmp / "tree"
    tree.mkdir()
    subprocess.run(f"git -C {ROOT} archive HEAD backend config | tar -x -C {tree}", shell=True, check=True)
    for rel in ("backend/app/reasoning/stable_holes.py", "backend/app/reasoning/scorers.py"):
        (tree / rel).write_text((ROOT / rel).read_text())     # this checkout's method
    out = tmp / "results.json"
    py = sys.executable
    subprocess.run([py, "-c", REPLAY, str(tree), str(out), str(ROOT)], check=True)
    summary = [str(ROOT / "data" / "qa" / "method_transfer_replay.json")] if "--json" in sys.argv else []
    subprocess.run([py, "-c", ANALYSE, str(out), *summary], check=True)
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


REPLAY = r'''
"""Offline replay of the last 6 weekly runs: old (published) vs new method. ₹0."""
import json, subprocess, sys, shutil, os
from pathlib import Path
REPO = Path(sys.argv[3])
TREE = Path(sys.argv[1])
RUNS = [("2026-10-26","4d2c0db"),("2026-11-02","2647896"),("2026-11-09","cb72efe"),("2026-11-16","a02d5b6"),
        ("2026-11-23","d28a912"),("2026-11-30","45a10f0"),("2026-12-08","e6ccdaa")]
LIBS = ["diet-and-mortality","ml-fairness","nudge-effectiveness","social-media-teen-mental-health"]

def show(rev, path):
    r = subprocess.run(["git","-C",str(REPO),"show",f"{rev}:{path}"],capture_output=True,text=True)
    return json.loads(r.stdout) if r.returncode==0 else None

def published(rev):
    out = {}
    for l in show(rev,"frontend/public/data/libraries.json")["libraries"]:
        base = "frontend/public/data" if l["snapshot_path"]=="/data" else "frontend/public"+l["snapshot_path"]
        o = show(rev, base+"/opportunities.json")
        for it in (o or {}).get("items",[]):
            if it["gap_type"]=="method_transfer":
                out[it["slug"]] = {"lib": l["slug"], "verdict": it.get("verdict")}
    return out

latest_conf = {s: (show("HEAD", f"data/domains/{s}/reasoning/structural_hole_confirmations.json") or {}) for s in LIBS}
sys.path.insert(0, str(TREE)); os.chdir(TREE)
results = {"old": [], "new": []}
states = {}
for date, rev in RUNS:
    shutil.rmtree(TREE/"data", ignore_errors=True)
    subprocess.run(f"git -C {REPO} archive {rev} data | tar -x -C {TREE}", shell=True, check=True)
    for m in [k for k in sys.modules if k.startswith("backend")]:
        del sys.modules[m]
    from backend.app.reasoning.library_corpus import load_library_corpus
    from backend.app.reasoning import stable_holes as H
    from backend.app.config import get_settings; get_settings.cache_clear()
    pub = published(rev)
    results["old"].append({"date": date, "leads": {k: v["verdict"] for k, v in pub.items()}})
    snap = {}
    for slug in LIBS:
        rc = load_library_corpus(slug)
        conf_rev = show(rev, f"data/domains/{slug}/reasoning/structural_hole_confirmations.json") or {}
        prev = states.get(slug)
        if prev is None:
            # seeded with the leads published at this commit
            pub_ids = {f"opp:hole:{s.split('-hole-')[1].split('-')[0].upper()}->{s.split('-hole-')[1].split('-')[1].upper()}"
                       for s, v in pub.items() if v["lib"] == slug}
            st = H.seed(rc, pub_ids, today=date)
        elif prev["gen"] == H.generation(rc):
            st = prev
        else:
            st = H.step(prev, rc, today=date)
        states[slug] = st
        conf = {**latest_conf[slug], **conf_rev}
        for oid, L in st["leads"].items():
            a, b = oid.removeprefix("opp:hole:").split("->")
            sl = f"opp-{slug}-hole-{a.lower()}-{b.lower()}"
            v = (conf.get(oid) or {}).get("verdict")
            snap[sl] = {"status": L["status"], "verdict": v, "runs": L["runs"]}
        snap.update({f"__left__{slug}": {"left": st.get("last_step", {}).get("listed_left", [])}})
    results["new"].append({"date": date, "leads": snap})
    print(date, "replayed", flush=True)
(Path(sys.argv[2])).write_text(json.dumps(results, indent=1))
'''

ANALYSE = r'''
import json, sys
R = json.load(open(sys.argv[1]))
SA = {"trivial", "not_addressing", "malformed", "set_aside"}
def vis_old(run):  # slug -> verdict (None shown / set_aside); growing libraries only
    return {k: v for k, v in run["leads"].items() if "-hole-" in k and k.startswith("opp-") and not k.startswith("opp-hole-")}
def vis_new(run):
    return {s: v for s, v in run["leads"].items() if not s.startswith("__") and v["status"] == "listed"}
def cand_new(run):
    return [s for s, v in run["leads"].items() if not s.startswith("__") and v["status"] == "candidate"]
def table(snaps, kind):
    rows = []; cohorts = []
    for i in range(1, len(snaps)):
        cur, prev = snaps[i], snaps[i-1]
        new = [s for s in cur["v"] if s not in prev["v"]]; gone = [s for s in prev["v"] if s not in cur["v"]]
        shown = [s for s in cur["v"] if cur["shown"](s)]
        rows.append((cur["date"], len(cur["v"]), len(shown), len(cur["v"]) - len(shown) - cur.get("await", 0),
                     cur.get("await", 0), cur.get("cand", "-"), len(new), len(gone)))
        cohorts.append((cur["date"], new, [s for s in new if cur["shown"](s)]))
    surv = []
    for j, (d, new, newshown) in enumerate(cohorts, 1):
        if not new: continue
        nxt = sum(s in snaps[j+1]["v"] for s in new) if j+1 < len(snaps) else None
        two = sum(s in snaps[j+1]["v"] and s in snaps[j+2]["v"] for s in new) if j+2 < len(snaps) else None
        sh2 = sum(s in snaps[j+1]["v"] and s in snaps[j+2]["v"] for s in newshown) if j+2 < len(snaps) else None
        surv.append((d, len(new), len(newshown), nxt, two, sh2))
    return rows, surv
old = [{"date": r["date"], "v": vis_old(r), "shown": (lambda r: (lambda s: r["leads"][s] is None))(r)} for r in R["old"]]
new = []
for r in R["new"]:
    v = vis_new(r)
    new.append({"date": r["date"], "v": v, "shown": (lambda v: (lambda s: v[s]["verdict"] == "substantive"))(v),
                "await": sum(1 for x in v.values() if x["verdict"] is None), "cand": len(cand_new(r))})
SUMMARY = {}
for name, snaps in (("OLD (published)", old), ("NEW (replayed)", new)):
    rows, surv = table(snaps, name)
    _j = [x for x in surv if x[4] is not None]; _1 = [x for x in surv if x[3] is not None]
    SUMMARY["before" if name.startswith("OLD") else "after"] = {
        "new leads gone within a week": f"{sum(x[1]-x[3] for x in _1)} of {sum(x[1] for x in _1)}",
        "new leads still there two weeks later": f"{sum(x[4] for x in _j)} of {sum(x[1] for x in _j)}",
        "shown leads still there two weeks later": f"{sum(x[5] for x in _j)} of {sum(x[2] for x in _j)}",
        "leads listed at the last run": str(len(snaps[-1]["v"])),
    }
    SUMMARY.setdefault("runs", [s["date"] for s in snaps[1:]])
    print(f"\n{name}\nrun | listed | shown | set aside | awaiting confirm | candidates | new listed | left")
    for x in rows: print(" | ".join(map(str, x)))
    print("cohort | new listed | of which shown | alive 1 wk later | alive 2 wks later | shown alive 2 wks")
    for x in surv: print(" | ".join("n/a" if y is None else str(y) for y in x))
    judg = [x for x in surv if x[4] is not None]; j1 = [x for x in surv if x[3] is not None]
    print("vanished within 1 week:", sum(x[1]-x[3] for x in j1), "of", sum(x[1] for x in j1),
          "| survived 2+ weeks:", sum(x[4] for x in judg), "of", sum(x[1] for x in judg),
          "| shown survived 2+ weeks:", sum(x[5] for x in judg), "of", sum(x[2] for x in judg))
# all leads shown at any time: did they last 2+ weeks?
for name, snaps in (("OLD", old), ("NEW", new)):
    life = {}
    for i, s in enumerate(snaps[1:], 1):
        for k in s["v"]:
            if s["shown"](k): life.setdefault(k, []).append(i)
    print(name, "distinct leads ever shown:", len(life))
import sys as _sys
if len(_sys.argv) > 2:
    import datetime as _dt
    SUMMARY.update(measured_on=_dt.date.today().isoformat(),
                   method="offline replay of the weekly runs (tools/qa/replay_method_transfer.py), four growing libraries")
    open(_sys.argv[2], "w").write(json.dumps(SUMMARY, indent=1) + "\n")
'''


if __name__ == "__main__":
    raise SystemExit(main())
