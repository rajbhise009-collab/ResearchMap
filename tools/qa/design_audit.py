"""Design audit capture: every page template at 390 px and 1440 px, light and
dark, plus the facts an audit needs (title, description, h1s, landmarks,
console errors, axe serious/critical, page height, first-screen text).

  .venv/bin/python tools/qa/design_audit.py [--out DIR] [--port 8812]

Serves frontend/out with tools/qa/serve.py. Screenshots and facts.json go to
DIR (default ~/ResearchMap-private/design-audit/<date>/); the repo keeps
only the written audit (docs/design/). Example pages are picked from the
shipped JSON (one of each kind), never hard-coded.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
AXE_JS = ROOT / "tools" / "qa" / "node_modules" / "axe-core" / "axe.min.js"
ALL_VIEWPORTS = {"390": (390, 844), "768": (768, 1024), "1024": (1024, 768), "1440": (1440, 900)}
VIEWPORTS = {"390": (390, 844), "1440": (1440, 900)}   # the default pair; --widths 390,768,1024,1440 for all four


def pages() -> list[tuple[str, str]]:
    """(name, path) for one example of every template."""
    out = [("home", "/"), ("library", "/library/"), ("gaps", "/gaps/"), ("papers", "/papers/"),
           ("about", "/about/"), ("method", "/method/"), ("contact", "/contact/"), ("check", "/check/"), ("updates", "/updates/"), ("privacy", "/privacy/"),
           ("terms", "/terms/"), ("not-found", "/no-such-page/")]
    libs = json.loads((DATA / "libraries.json").read_text())["libraries"]
    grow = next(l for l in libs if l["snapshot_path"] != "/data")
    out.append(("library-scoped", f"/library/?lib={grow['slug']}"))
    out.append(("library-page", f"/library/{grow['slug']}/"))
    seen: set[str] = set()
    for l in libs:
        d = DATA if l["snapshot_path"] == "/data" else DATA / l["snapshot_path"].removeprefix("/data/")
        for it in json.loads((d / "opportunities.json").read_text())["items"]:
            kind = f"{it['gap_type']}-{it.get('verdict') or 'shown'}"
            if kind not in seen:
                seen.add(kind)
                out.append((f"result-{kind}", f"/gap/{it['slug']}/"))
        for f in sorted((d / "opportunity").glob("*.json")):
            j = json.loads(f.read_text())
            if j.get("status_change") and "result-retired" not in seen:
                seen.add("result-retired")
                out.append(("result-retired", f"/gap/{f.stem}/"))
    papers = json.loads((DATA / "library" / grow["slug"] / "papers.json").read_text())["items"]
    out.append(("paper", f"/paper/{papers[0]['wid']}/"))
    rec = DATA / ".." / ".." / ".." / "data" / "retractions.json"
    retracted = list(json.loads(rec.resolve().read_text()).get("retracted", {}))
    if retracted:
        out.append(("paper-retracted", f"/paper/{retracted[0]}/"))
    fnd = json.loads((DATA / "findings.json").read_text())["items"]
    out.append(("finding", f"/findings/{fnd[0]['slug']}/"))
    out += [("questions", "/questions/"), ("accuracy", "/accuracy/"), ("briefs", "/briefs/"), ("matrix", "/matrix/")]
    qi = DATA / "questions" / "index.json"
    if qi.exists():
        recs = json.loads(qi.read_text())["items"]
        for kind in ("open question", "disagreement", "limitation"):
            r = next((x for x in recs if x["kind"] == kind and x["status"] == "listed"), None)
            if r:
                out.append((f"record-{kind.replace(' ', '-')}", f"/q/{r['qid']}/"))
        gone = next((x for x in recs if x["status"] != "listed"), None)
        if gone:
            out.append(("record-no-longer-listed", f"/q/{gone['qid']}/"))
    topics = re.findall(r'^\s*slug: "([a-z0-9-]+)"', (DATA / ".." / ".." / "lib" / "topics.ts").resolve().read_text(), re.M)
    if topics:
        out += [("topic", f"/topics/{topics[0]}/"), ("debate", "/debate/")]
    bi = DATA / "briefs" / "index.json"
    if bi.exists():
        b = json.loads(bi.read_text())["items"]
        if b:
            out.append(("brief", f"/briefs/{b[0]['slug']}/"))
    return out


FACTS_JS = """() => {
  const q = (s) => Array.from(document.querySelectorAll(s));
  const meta = (n) => (document.querySelector(`meta[name="${n}"]`) || {}).content || null;
  const vis = document.body.innerText.slice(0, 600);
  return {title: document.title, description: meta('description'),
          h1: q('h1').map(h => h.innerText.trim()), h2: q('h2').length,
          landmarks: {main: q('main').length, nav: q('nav').length, header: q('header').length, footer: q('footer').length},
          links: q('a[href]').length, buttons: q('button').length, images_no_alt: q('img:not([alt])').length,
          height: document.documentElement.scrollHeight, first_screen_text: vis};
}"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path.home() / "ResearchMap-private" / "design-audit" / dt.date.today().isoformat()))
    ap.add_argument("--port", default="8812")
    ap.add_argument("--widths", default="390,1440", help="comma list from 390,768,1024,1440")
    a = ap.parse_args(argv)
    viewports = {w: ALL_VIEWPORTS[w] for w in a.widths.split(",")}
    out = Path(a.out)
    (out / "shots").mkdir(parents=True, exist_ok=True)
    srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", a.port], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{a.port}"
    facts = {}
    try:
        time.sleep(2)
        axe = AXE_JS.read_text() if AXE_JS.exists() else None
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for name, path in pages():
                facts[name] = {"path": path, "shots": {}}
                for vw, size in viewports.items():
                    for scheme in ("light", "dark"):
                        ctx = br.new_context(viewport={"width": size[0], "height": size[1]}, color_scheme=scheme,
                                             device_scale_factor=1)
                        pg = ctx.new_page()
                        errs: list[str] = []
                        pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
                        pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                        pg.route("**/_vercel/insights/**", lambda r: r.fulfill(status=200, body="",
                                                                               content_type="text/javascript"))
                        t0 = time.time()
                        pg.goto(base + path, wait_until="networkidle")
                        load_s = round(time.time() - t0, 2)
                        shot = out / "shots" / f"{name}-{vw}-{scheme}.png"
                        pg.screenshot(path=str(shot), full_page=True)
                        fold = out / "shots" / f"{name}-{vw}-{scheme}-fold.png"
                        pg.screenshot(path=str(fold), full_page=False)
                        f = {"load_s": load_s, "console_errors": errs[:5]}
                        if vw == "1440" and scheme == "light":
                            f.update(pg.evaluate(FACTS_JS))
                        if axe:                      # every width and both themes (it used to run at 1440 only)
                            pg.add_script_tag(content=axe)
                            res = pg.evaluate("async () => (await axe.run(document, {resultTypes: ['violations']})).violations"
                                              ".map(v => ({id: v.id, impact: v.impact, n: v.nodes.length, help: v.help}))")
                            f["axe"] = res
                        if scheme == "light":
                            f["overflow_x"] = pg.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                            f["first_screen_text_mobile"] = pg.evaluate("() => document.body.innerText.slice(0, 300)")
                        facts[name]["shots"][f"{vw}-{scheme}"] = f
                        ctx.close()
                print(f"captured {name} {path}", flush=True)
            br.close()
    finally:
        srv.terminate()
    (out / "facts.json").write_text(json.dumps(facts, indent=1, ensure_ascii=False))
    print(f"{len(facts)} templates -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
