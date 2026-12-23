"""Scale check: build the site from a synthetic tree with N papers (copies of real paper records under new ids)
and report build time, output size and file count. Local only; nothing is deployed or committed.

  .venv/bin/python tools/qa/scale_build.py --papers 6000 --work /path/to/scratch
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FE = REPO / "frontend"


def synth(work: Path, target: int) -> dict:
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(FE, work, ignore=shutil.ignore_patterns("node_modules", ".next", "out"), symlinks=True)
    os.symlink(FE / "node_modules", work / "node_modules")
    data = work / "public" / "data"
    libs = json.loads((data / "libraries.json").read_text())["libraries"]
    dirs = [data if l["snapshot_path"] == "/data" else data / l["snapshot_path"].removeprefix("/data/") for l in libs]
    now = sum(len(list((d / "paper").glob("*.json"))) for d in dirs if (d / "paper").exists())
    k, added, n = max(1, -(-target // max(now, 1))), 0, 9_000_000_000
    for d in dirs:
        pdir = d / "paper"
        if not pdir.exists():
            continue
        papers = json.loads((d / "papers.json").read_text())
        originals = sorted(pdir.glob("*.json"))
        for rep in range(1, k):
            for f in originals:
                if now + added >= target:
                    break
                n += 1
                wid = f"W{n}"
                rec = json.loads(f.read_text())
                rec["wid"] = wid
                (pdir / f"{wid}.json").write_text(json.dumps(rec))
                papers["items"].append({**next((p for p in papers["items"] if p.get("wid") == f.stem), {}), "wid": wid,
                                        "paper_id": f"openalex:{wid}"})
                added += 1
        papers["total"] = len(papers["items"])
        (d / "papers.json").write_text(json.dumps(papers))
    return {"papers_before": now, "papers_after": now + added}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--papers", type=int, default=6000)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    work = Path(a.work)
    info = synth(work, a.papers)
    t0 = time.time()
    r = subprocess.run(["npx", "next", "build"], cwd=work, capture_output=True, text=True)
    info["build_s"] = round(time.time() - t0)
    info["build_ok"] = r.returncode == 0
    out = work / "out"
    files = [p for p in out.rglob("*") if p.is_file()] if out.exists() else []
    info.update(out_files=len(files), out_mb=round(sum(p.stat().st_size for p in files) / 1e6),
                html_pages=sum(1 for p in files if p.suffix == ".html"),
                largest_file_mb=round(max((p.stat().st_size for p in files), default=0) / 1e6, 2))
    if not info["build_ok"]:
        info["tail"] = (r.stdout + r.stderr)[-1500:]
    print(json.dumps(info))
    return 0 if info["build_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
