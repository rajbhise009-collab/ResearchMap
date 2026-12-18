"""Print axe violations (rule, target, contrast detail) for given paths.
  .venv/bin/python tools/qa/axe_probe.py PORT WIDTH [--dark] [--firefox|--webkit] [--strict] [--templates] /path ...
--templates adds one page of every template (design_audit.pages()); --strict exits 1 on any violation. QA only."""
import os, subprocess, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]
port, w, *rest = sys.argv[1:]
dark = "--dark" in rest; engine = "firefox" if "--firefox" in rest else "webkit" if "--webkit" in rest else "chromium"
paths = [r for r in rest if r.startswith("/")]
if "--templates" in rest:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import design_audit as DA  # noqa: E402
    paths += [p for _, p in DA.pages()]
AXE = os.environ.get("AXE_PATH") or str(ROOT / "tools/qa/node_modules/axe-core/axe.min.js")
n_viol = 0
srv = subprocess.Popen([sys.executable, str(ROOT / "tools/qa/serve.py"), port]); time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = getattr(p, engine).launch(); pg = b.new_context(viewport={"width": int(w), "height": 900}, color_scheme="dark" if dark else "light").new_page()
        for path in paths:
            pg.goto(f"http://127.0.0.1:{port}{path}"); pg.wait_for_timeout(1200)
            pg.add_script_tag(path=AXE)
            r = pg.evaluate("axe.run().then(r=>r.violations.map(v=>({id:v.id,nodes:v.nodes.slice(0,4).map(n=>({t:n.target.join(' '),m:(n.any[0]||{}).message})) })))")
            for v in r:
                n_viol += 1
                for n in v["nodes"]: print(path, v["id"], n["t"], "|", (n["m"] or "")[:140])
        b.close()
finally: srv.terminate()
print(f"axe {engine} {w}px {'dark' if dark else 'light'}: {len(paths)} pages, {n_viol} violations")
sys.exit(1 if n_viol and "--strict" in rest else 0)
