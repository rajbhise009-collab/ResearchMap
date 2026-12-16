"""Screenshots to files, for visual decisions only.
  .venv/bin/python tools/qa/shot.py OUTDIR PORT 'name=/path' ... [--w 1440] [--dark] [--full]
Serves frontend/out with tools/qa/serve.py."""
import subprocess, sys, time, argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("port"); ap.add_argument("pages", nargs="+")
ap.add_argument("--w", type=int, default=1440); ap.add_argument("--dark", action="store_true"); ap.add_argument("--full", action="store_true")
a = ap.parse_args()
Path(a.out).mkdir(parents=True, exist_ok=True)
srv = subprocess.Popen([sys.executable, str(ROOT / "tools/qa/serve.py"), a.port]); time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": a.w, "height": 900}, color_scheme="dark" if a.dark else "light")
        pg = ctx.new_page()
        for spec in a.pages:
            n, path = spec.split("=", 1)
            pg.goto(f"http://127.0.0.1:{a.port}{path}"); pg.wait_for_timeout(1200)
            pg.screenshot(path=f"{a.out}/{n}-{a.w}{'-dark' if a.dark else ''}.png", full_page=a.full)
        b.close()
finally:
    srv.terminate()
