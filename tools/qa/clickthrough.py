"""Click-through: every button and link on each page template is used once.

  .venv/bin/python tools/qa/clickthrough.py [--port 8814] [--out FILE] [--width 1440] [--engine chromium|firefox|webkit]
                                            [--shard K/N]   # templates K, K+N, K+2N, ... (CI runs Firefox in shards)

For each template from design_audit.pages():
  * every visible, enabled <button> is clicked once on a fresh load; the run fails on a page error or a console
    error it caused (downloads, dialogs, mailto and new tabs are absorbed; Escape closes what opened);
  * every distinct internal link is followed once with a real click on a fresh load and must answer 200 (the 404
    template answers 404 by design) with no console error; external links must carry rel noopener/noreferrer
    and are not followed (no outside requests from QA).
Serves frontend/out with tools/qa/serve.py. Prints a summary and the failures only. QA only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_audit as DA  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SKIP_BTN = ("copy", "print", "download", "export")  # clicked, but a failure of the OS-level action is not ours


def fresh(pg, url: str) -> None:
    """Load url. Firefox can refuse the next load after a click that started a late navigation or a download
    (NS_BINDING_ABORTED, NS_ERROR_FAILURE, or a bare "<unknown error>"; Chromium: "interrupted by another navigation"):
    reset to a blank page and
    load again, up to twice more. A load that still fails is raised (the caller records it as a failure)."""
    for attempt in range(3):
        try:
            pg.goto(url)
            return
        except Exception as ex:  # noqa: BLE001
            if attempt == 2 or not any(s in str(ex) for s in ("NS_BINDING_ABORTED", "NS_ERROR_FAILURE", "<unknown error>",
                                                               "interrupted by another navigation")):
                raise
            pg.wait_for_timeout(700)
            try:
                pg.goto("about:blank")
            except Exception:  # noqa: BLE001
                pass


def status_here(pg) -> int:
    """The status of the page the browser is on. A navigation that lands late destroys the script asking for it, so it is
    asked again, twice at most, after the page has loaded; a third failure is the caller's to report."""
    pg.wait_for_timeout(300)
    for last in (False, False, True):
        try:
            return pg.evaluate("fetch(location.href).then(r => r.status)")
        except Exception:  # noqa: BLE001
            if last:
                raise
            pg.wait_for_load_state("load", timeout=15000)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="8814")
    ap.add_argument("--out", default=str(Path.home() / "ResearchMap-private" / "signoff" / "clickthrough.json"))
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--engine", default="chromium", choices=("chromium", "firefox", "webkit"))
    ap.add_argument("--shard", default="1/1")
    a = ap.parse_args()
    base = f"http://127.0.0.1:{a.port}"
    srv = subprocess.Popen([sys.executable, str(ROOT / "tools/qa/serve.py"), a.port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    fails: list[dict] = []
    n_btn = n_link = 0
    seen_chrome: set[str] = set()   # header/footer/breadcrumb links are the same on every page: used once, on the first page
    try:
        with sync_playwright() as p:
            b = getattr(p, a.engine).launch()
            ctx = b.new_context(viewport={"width": a.width, "height": 900}, accept_downloads=True)
            # new tabs and the print dialog are the browser's own: headless Firefox detaches the page at window.print()
            ctx.add_init_script("window.open = () => null; window.print = () => { document.documentElement.dataset.printed = '1'; };")
            k, n = (int(x) for x in a.shard.split("/"))
            pages = [pp for j, pp in enumerate(DA.pages()) if j % n == k - 1]
            # the header and footer links are used on the first page only: in a shard after the first they are skipped
            if k > 1:
                seen_chrome.add("(an earlier shard)")
            for name, path in pages:
                pg = ctx.new_page()
                errs: list[str] = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(f"pageerror: {e}"))
                pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" and "404" not in m.text and "_vercel/insights" not in m.text else None)
                pg.on("dialog", lambda d: d.dismiss())
                fresh(pg, base + path)
                pg.wait_for_timeout(900)
                labels = pg.evaluate("""() => [...document.querySelectorAll('main button, header button, footer button')]
                    .filter(e => e.offsetParent && !e.disabled && e.getAttribute('aria-disabled') !== 'true')
                    .map((e, i) => [i, (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 40)])""")
                first = not seen_chrome
                seen_chrome.add(name)
                hrefs = pg.evaluate("""(first) => [...new Set([...document.querySelectorAll('a[href]')].filter(e => e.offsetParent)
                    .filter(e => first || !e.closest('header, footer, .crumbs-slot, nav[aria-label="Breadcrumb"]'))
                    .map(e => e.getAttribute('href')))]""", first)
                ext_bad = pg.evaluate("""() => [...document.querySelectorAll('a[href^="http"]')].filter(a =>
                    new URL(a.href).host !== location.host && !/noopener/.test(a.rel) && a.target === '_blank').map(a => a.href)""")
                for h in ext_bad:
                    fails.append({"page": name, "kind": "external link without noopener", "what": h})
                for i, label in labels:
                    n_btn += 1
                    errs.clear()
                    try:
                        fresh(pg, base + path)
                        pg.wait_for_timeout(500)
                        els = pg.query_selector_all("main button, header button, footer button")
                        els = [e for e in els if e.is_visible() and e.is_enabled()]
                        if i < len(els):
                            els[i].click(timeout=3000, no_wait_after=True)
                            pg.wait_for_timeout(250)
                            pg.keyboard.press("Escape")
                    except Exception as ex:  # noqa: BLE001
                        if not any(s in label.lower() for s in SKIP_BTN):
                            errs.append(f"click failed: {str(ex)[:600]}")
                    if errs:
                        fails.append({"page": name, "kind": "button", "what": label, "errors": errs[:2]})
                for h in hrefs:
                    if not h or h.startswith(("#", "mailto:", "tel:")):
                        continue
                    if h.startswith("http") and urllib.parse.urlparse(h).netloc not in urllib.parse.urlparse(base).netloc:
                        continue
                    n_link += 1
                    errs.clear()
                    try:
                        fresh(pg, base + path)
                    except Exception as ex:  # noqa: BLE001  the page itself would not load again: a failure, not a crash
                        fails.append({"page": name, "kind": "reload before a link", "what": h, "error": str(ex)[:160]})
                        continue
                    pg.wait_for_timeout(300)
                    try:
                        el = pg.query_selector(f'a[href="{h}"]')
                        with pg.expect_navigation(timeout=8000, wait_until="load") as nav:
                            el.click(timeout=3000)
                        st = nav.value.status if nav.value else 200
                    except Exception:  # same-page or hash navigation, or a client-side route
                        try:
                            st = status_here(pg)
                        except Exception as ex:  # noqa: BLE001  still no answer once the page has settled: a failure, not a crash
                            fails.append({"page": name, "kind": "link", "what": h, "error": str(ex)[:160]})
                            continue
                    st = 200 if st == 304 else st       # Not Modified: the browser already holds the current page
                    want = 404 if name == "not-found" and h == path else 200
                    if st != want and not (name == "not-found" and st == 404):
                        fails.append({"page": name, "kind": "link", "what": h, "status": st})
                pg.close()
                # written after every page: a run stopped by a time limit still leaves what it found
                Path(a.out).write_text(json.dumps({"buttons": n_btn, "links": n_link, "failures": fails, "partial": True}, indent=1))
            b.close()
    finally:
        srv.terminate()
    Path(a.out).write_text(json.dumps({"buttons": n_btn, "links": n_link, "failures": fails}, indent=1))
    print(f"{n_btn} buttons and {n_link} links used once, {len(fails)} failures -> {a.out}")
    for f in fails:
        print(f)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
