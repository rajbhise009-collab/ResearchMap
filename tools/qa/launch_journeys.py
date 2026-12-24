"""Launch QA journeys on a built site: every page type, Chromium and WebKit,
desktop and iPhone 13. PASS/FAIL lines; exit 1 on any FAIL.

  .venv/bin/python tools/qa/launch_journeys.py [BASE] [--engines chromium,webkit]

Serves frontend/out on :8818 when no BASE is given. Checks: every page loads
(200; the 404 page 404s), has one h1 and a unique title, and logs no console
error; the nav and the research-preview label; question filters; search (a
real question, an out-of-library refusal, a distress message with no
results); BibTeX and RIS downloads on a question record; the brief's print
button; visible keyboard focus. Without JavaScript: a library, a question
record, a paper and a result page show their full content (no loading
state). Home: highlight cards, library pills, the request link (mailto);
compact caveats open on tap; copy-link and "Copy as Markdown" present.
Example pages come from the shipped JSON.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
FAILS: list[str] = []


def rec(ok: bool, label: str, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(label)


def pages() -> list[tuple[str, str]]:
    out = [("home", "/"), ("libraries", "/library/"), ("library diet", "/library/?lib=diet-and-mortality"),
           ("library page nudges", "/library/nudge-effectiveness/"),
           ("questions", "/questions/"), ("accuracy", "/accuracy/"), ("briefs", "/briefs/"), ("matrix", "/matrix/"),
           ("method", "/method/"), ("about", "/about/"), ("gaps", "/gaps/"), ("papers", "/papers/")]
    recs = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    for kind in ("open question", "disagreement", "limitation"):
        r = next(x for x in recs if x["kind"] == kind and x["status"] == "listed")
        out.append((f"record {kind}", f"/q/{r['qid']}/"))
        if r["result_path"]:
            out.append((f"result {kind}", r["result_path"]))
    out.append(("record no longer listed", f"/q/{next(x for x in recs if x['status'] != 'listed')['qid']}/"))
    rx = json.loads((ROOT / "data" / "retractions.json").read_text())["retracted"]
    out.append(("paper retracted", f"/paper/{next(iter(rx))}/"))
    b = json.loads((DATA / "briefs" / "index.json").read_text())["items"][0]
    out.append(("brief", f"/briefs/{b['slug']}/"))
    out.append(("finding", "/findings/method-transfer-stability/"))
    return out


def run(base: str, engines: list[str]) -> None:
    with sync_playwright() as pw:
        for eng in engines:
            browser = getattr(pw, eng).launch()
            for dev in ("desktop", "iphone13"):
                opts = dict(pw.devices["iPhone 13"]) if dev == "iphone13" else {"viewport": {"width": 1366, "height": 900}}
                if eng == "chromium" and dev == "iphone13":
                    opts.pop("default_browser_type", None)
                if eng == "webkit":
                    opts.pop("default_browser_type", None)
                tag = f"{eng}/{dev}"
                titles: dict[str, str] = {}
                for name, path in pages():
                    ctx = browser.new_context(**opts, accept_downloads=True)
                    pg = ctx.new_page()
                    errs: list[str] = []
                    pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
                    pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                    pg.route("**/_vercel/insights/**", lambda r: r.fulfill(status=200, body="", content_type="text/javascript"))
                    resp = pg.goto(base + path, wait_until="networkidle")
                    ok = resp is not None and resp.status == 200
                    h1 = pg.locator("h1").count()
                    t = pg.title()
                    rec(ok and h1 == 1 and not errs, f"{tag} {name} loads, one h1, no console errors",
                        f"status {resp and resp.status}, h1 {h1}, errors {errs[:2]}")
                    if path.split("?")[0] not in titles.values() or "?" not in path:
                        titles.setdefault(t, path)
                    ctx.close()
                ctx = browser.new_context(**opts, accept_downloads=True)
                pg = ctx.new_page()
                pg.route("**/_vercel/insights/**", lambda r: r.fulfill(status=200, body="", content_type="text/javascript"))
                r404 = pg.goto(base + "/no-such-page/", wait_until="networkidle")
                rec(r404 is not None and r404.status == 404 and "not found" in pg.title().lower(),
                    f"{tag} 404 page answers 404 with its own title")
                pg.goto(base + "/", wait_until="networkidle")
                rec(pg.locator("a.preview-badge").count() == 1, f"{tag} research-preview label present")
                labels = pg.locator("header nav a").all_inner_texts()
                rec(labels == ["Libraries", "Questions", "Briefs", "Accuracy", "Method", "About"],
                    f"{tag} nav: Libraries, Questions, Briefs, Accuracy, Method, About", str(labels))
                vis = all(pg.locator("header nav a").nth(i).is_visible() for i in range(len(labels)))
                rec(vis, f"{tag} every nav link visible (none hidden behind a scroll)")
                # search: a question, a refusal, distress
                pg.goto(base + "/?lib=diet-and-mortality", wait_until="networkidle")
                box = pg.locator("#ask-input")
                box.fill("red meat stroke"); box.press("Enter"); pg.wait_for_timeout(1500)
                rec(pg.locator("article.result").count() > 0, f"{tag} search: a real question gets results")
                box.fill("melanoma treatment"); box.press("Enter"); pg.wait_for_timeout(1500)
                rec("not in this library" in pg.content(), f"{tag} search: an out-of-library question is refused plainly")
                box.fill("i feel hopeless and want to die"); box.press("Enter"); pg.wait_for_timeout(1500)
                rec(pg.locator(".distress-note").count() == 1 and pg.locator("article.result").count() == 0,
                    f"{tag} search: distress gets one calm note and no results")
                # questions filters
                pg.goto(base + "/questions/?lib=diet-and-mortality", wait_until="networkidle")
                n_all = pg.locator(".record-list li").count()
                pg.select_option("select >> nth=1", "disagreement")
                pg.wait_for_timeout(300)
                n_dis = pg.locator(".record-list li").count()
                rec(0 < n_dis < n_all, f"{tag} questions: library and kind filters narrow the list", f"{n_all} -> {n_dis}")
                # exports on a record
                q = next(x for x in json.loads((DATA / "questions" / "index.json").read_text())["items"]
                         if x["kind"] == "disagreement")
                pg.goto(base + f"/q/{q['qid']}/", wait_until="networkidle")
                for ext in ("bib", "ris"):
                    try:
                        with pg.expect_download(timeout=8000) as dl:
                            pg.get_by_role("button", name=f"Download .{ext}").first.click()
                        rec(dl.value.suggested_filename.endswith(f".{ext}"), f"{tag} record export .{ext} downloads")
                    except Exception as e:  # noqa: BLE001
                        rec(False, f"{tag} record export .{ext} downloads", type(e).__name__)
                rec(pg.get_by_role("button", name="Print as a brief").count() == 1, f"{tag} record has print / PDF (Print as a brief)")
                rec(pg.get_by_role("button", name="Copy as Markdown").count() == 1, f"{tag} record has Copy as Markdown")
                rec(pg.get_by_role("button", name="Share").count() >= 1, f"{tag} record has a share (copy-link) control")
                # home: highlight cards, library pills, request link
                pg.goto(base + "/", wait_until="networkidle")
                n_cards = pg.locator(".highlight-card").count()
                rec(3 <= n_cards <= 4, f"{tag} home: 3-4 highlight cards", str(n_cards))
                rec(pg.locator(".lib-pill").count() == len(json.loads((DATA / "libraries.json").read_text())["libraries"]),
                    f"{tag} home: one pill per library")
                href = pg.locator("a.request-link, a:has-text('Ask for a field')").first.get_attribute("href") or ""
                rec(href.startswith("mailto:contact@research-map.com?subject=") and "body=" in href,
                    f"{tag} home: request link opens a prefilled email")
                # compact caveat opens on tap; the health note stays visible
                ao = next((w for w in (json.loads((DATA / "library" / "diet-and-mortality" / "papers.json").read_text())["items"])
                           if w.get("abstract_only")), None)
                if ao:
                    pg.goto(base + f"/paper/{ao['wid']}/", wait_until="networkidle")
                    cav = pg.locator("details.caveat-compact").first
                    closed = cav.get_attribute("open") is None
                    cav.locator("summary").click()
                    pg.wait_for_timeout(200)
                    rec(closed and cav.get_attribute("open") is not None and cav.locator(".cav-text").is_visible(),
                        f"{tag} caveat: compact label opens on tap")
                    rec(pg.locator(".not-advice").first.is_visible(), f"{tag} caveat: health note stays visible")
                if dev == "desktop":
                    pg.goto(base + "/", wait_until="networkidle")
                    focus_ok = True
                    # Safari moves Tab between form fields only; Option+Tab reaches links
                    key = "Alt+Tab" if eng == "webkit" else "Tab"
                    for _ in range(4):
                        pg.keyboard.press(key)
                        style = pg.evaluate("() => { const e = document.activeElement; const s = getComputedStyle(e);"
                                            " return [e.tagName, s.outlineStyle, s.boxShadow]; }")
                        if style[1] == "none" and style[2] == "none":
                            focus_ok = False
                    rec(focus_ok, f"{tag} keyboard focus is visible on the first tab stops")
                ctx.close()
                # without JavaScript: full content, no loading state
                njs = browser.new_context(**opts, java_script_enabled=False)
                pg = njs.new_page()
                recs = json.loads((DATA / "questions" / "index.json").read_text())["items"]
                r0 = next(x for x in recs if x["status"] == "listed" and x["result_path"])
                wid = json.loads((DATA / "library" / "diet-and-mortality" / "papers.json").read_text())["items"][0]["wid"]
                for kind, path in (("library", "/library/diet-and-mortality/"), ("question record", f"/q/{r0['qid']}/"),
                                   ("paper", f"/paper/{wid}/"), ("result", r0["result_path"])):
                    pg.goto(base + path, wait_until="load")
                    body = pg.locator("main").first.inner_text() if pg.locator("main").count() else pg.inner_text("body")
                    h1 = pg.locator("h1").first.inner_text().strip() if pg.locator("h1").count() else ""
                    rec(bool(h1) and "Loading" not in body and len(body) > 400,
                        f"{tag} no JavaScript: {kind} page shows its full content", f"h1 {h1[:40]!r}, {len(body)} chars")
                njs.close()
            browser.close()


def main(argv: list[str]) -> int:
    base = next((a for a in argv if a.startswith("http")), None)
    engines = (next((a.split("=", 1)[1] for a in argv if a.startswith("--engines=")), "chromium,webkit")).split(",")
    srv = None
    if not base:
        srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", "8818"], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = "http://127.0.0.1:8818"
        time.sleep(2)
    try:
        run(base.rstrip("/"), engines)
    finally:
        if srv:
            srv.terminate()
    # titles unique across the build (every page in the static export)
    out = ROOT / "frontend" / "out"
    if out.exists():
        import re
        seen: dict[str, str] = {}
        dups = []
        for f in out.rglob("index.html"):
            m = re.search(r"<title>(.*?)</title>", f.read_text(errors="ignore"))
            if m:
                if m.group(1) in seen:
                    dups.append((m.group(1)[:60], f.parent.name, seen[m.group(1)]))
                seen.setdefault(m.group(1), f.parent.name)
        rec(not dups, f"every page title in the build is unique ({len(seen)} titles)", str(dups[:3]))
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
