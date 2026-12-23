"""Interaction checks on the built site: the journeys and the rules of docs/design/interaction-audit.md, in a real browser.

  .venv/bin/python tools/qa/interaction_checks.py [http://127.0.0.1:PORT]   (serves frontend/out itself without a URL)

PASS/FAIL lines; exit 1 on any FAIL. Runs desktop (1440) and iPhone 13. Rules: affordance and tap targets; map and list in
sync; state in the URL (library, filters, selected mark; never the search text); Back/Forward restore, scroll included;
feedback within 100 ms; keyboard path and focus return; no dead ends and orientation on every inner page; continuity
(a short transition, none under reduced motion; no layout jumps); the six journeys.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
FAILS: list[str] = []


def rec(ok: bool, name: str, detail: str = "") -> None:
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok or not detail else f" — {detail}"))
    if not ok:
        FAILS.append(name)


SMALL = """() => {
  const out = [];
  const sel = 'button, summary, select, label[for], [role=button], header nav a, .foot-links a, .crumbs a, a.btn, a.hero-pill-link, a.keep-card, .next-steps a, a.tile, input[type=text], input:not([type])';
  document.querySelectorAll(sel).forEach((e) => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width < 1 || r.height < 1 || s.visibility === 'hidden' || s.display === 'none' || e.closest('[hidden], svg, .kind-radio, .tg')) return;
    if (e.classList.contains('skip')) return;
    if (r.height < 43.5 || r.width < 43.5) out.push(e.tagName + ':' + (e.getAttribute('aria-label') || e.textContent || e.className).trim().slice(0, 30) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
  });
  return out;
}"""
CURSOR = """() => {
  const bad = [], inert = [];
  document.querySelectorAll('a[href], button:not(:disabled), summary, select, label[for], [role=button]').forEach((e) => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width < 1 || r.height < 1 || s.display === 'none' || e.closest('svg, label.ask-box')) return;
    if (s.cursor !== 'pointer') bad.push(e.tagName + ':' + (e.textContent || '').trim().slice(0, 24));
  });
  document.querySelectorAll('.chip, .sp-tag, .legend li, .tile-counts span, .status, .res-status, .dots i, .facts dd').forEach((e) => {
    if (getComputedStyle(e).cursor === 'pointer' && !e.closest('a, button, label, summary')) inert.push(e.className);
  });
  return [bad, inert];
}"""


def main(argv: list[str]) -> int:
    srv = None
    base = next((a for a in argv if a.startswith("http")), None)
    if not base:
        srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", "8862"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = "http://127.0.0.1:8862"
        time.sleep(2)
    q = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    dis = next(x for x in q if x["kind"] == "disagreement" and x["verdict"] == "genuine")
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(headless=True)
            except Exception:  # noqa: BLE001
                br = p.chromium.launch(headless=True, channel="chrome")
            for device, ctxargs in (("desktop", {"viewport": {"width": 1440, "height": 900}}), ("phone", p.devices["iPhone 13"])):
                ph = device == "phone"
                c = br.new_context(**ctxargs)
                pg = c.new_page()
                pages = {"home": "/", "record": f"/q/{dis['qid']}/", "library": "/library/diet-and-mortality/", "accuracy": "/accuracy/",
                         "questions": "/questions/", "about": "/about/", "briefs": "/briefs/"}
                # ---- affordance and tap targets ------------------------------------------------------------------
                for name, path in pages.items():
                    pg.goto(base + path)
                    pg.wait_for_timeout(1100)
                    bad, inert = pg.evaluate(CURSOR)
                    rec(not bad and not inert, f"{device} {name}: everything clickable has a pointer, nothing else does", str((bad + inert)[:4]))
                    small = pg.evaluate(SMALL)
                    rec(not small, f"{device} {name}: tap targets are 44 px and up", str(small[:4]))
                # hover, focus and pressed states
                pg.goto(base + "/")
                pg.wait_for_timeout(1000)
                if not ph:
                    pill = pg.locator(".map-pills .res-pill:not([aria-pressed=true])").first
                    before = pill.evaluate("e => getComputedStyle(e).backgroundColor + getComputedStyle(e).color")
                    pill.hover()
                    pg.wait_for_timeout(250)
                    after = pill.evaluate("e => getComputedStyle(e).backgroundColor + getComputedStyle(e).color")
                    rec(before != after, "hover changes a pill")
                pg.keyboard.press("Tab")
                pg.keyboard.press("Tab")
                ring = pg.evaluate("(() => { const e = document.activeElement; const s = getComputedStyle(e); return s.boxShadow !== 'none' || s.outlineStyle !== 'none'; })()")
                rec(ring, f"{device}: keyboard focus shows a ring")
                # ---- orientation and no dead ends ------------------------------------------------------------------
                for name, path in pages.items():
                    if name == "home":
                        continue
                    pg.goto(base + path)
                    pg.wait_for_timeout(900)
                    crumb = pg.locator("nav[aria-label='Breadcrumb']").count() > 0
                    nav_on = pg.locator("header nav a.on").count() > 0
                    nxt = pg.locator(".next-steps a, .keep-exploring a").count()
                    rec(crumb and nav_on and nxt >= 3, f"{device} {name}: breadcrumb, active nav item and a next step",
                        f"crumb={crumb} nav={nav_on} next={nxt}")
                # ---- feedback within 100 ms ---------------------------------------------------------------------------
                pg.goto(base + pages["record"])
                pg.wait_for_timeout(900)
                for label in ("Cite", "Share", "Watch"):
                    pg.evaluate("""() => { window.__tt = null; new MutationObserver((m, o) => { if (document.querySelector('[data-toast]')) { window.__tt = performance.now(); o.disconnect(); } })
                        .observe(document.body, { childList: true, subtree: true }); window.__t0 = performance.now(); }""")
                    pg.get_by_role("button", name=re.compile(rf"^{label}")).first.click()
                    pg.wait_for_timeout(300)
                    dt = pg.evaluate("window.__tt && window.__tt - window.__t0")
                    rec(dt is not None and dt < 100, f"{device} record: {label} answers within 100 ms", f"{dt}")
                    pg.wait_for_timeout(3300)
                pg.click(".theme-switch")
                rec(pg.locator("[data-toast]").count() > 0, f"{device}: the theme switch says what changed")
                # ---- map and list in sync, selection in the URL ---------------------------------------------------------
                pg.goto(base + pages["library"])
                pg.wait_for_timeout(1400)
                marks = pg.locator("svg.terrain a.mark:visible")
                rec(marks.count() > 0 and pg.locator(".mapx-list li").count() > 0, f"{device} library: map and list are both there")
                if not ph:
                    m = marks.nth(2)
                    mid = m.get_attribute("data-mark")
                    m.scroll_into_view_if_needed()
                    m.locator("[data-shape], circle, path").last.hover(force=True)      # an end of the mark: the middle of a pair is empty map
                    pg.wait_for_timeout(250)
                    hid = pg.evaluate("document.querySelector('svg a.mark.is-hover')?.getAttribute('data-mark')")
                    rec(bool(hid) and pg.locator(f".mapx-list li.is-hover[data-mark='{hid}']").count() == 1, "hovering a mark lights its list row", str(hid))
                    rec(pg.locator(".maptip").count() == 1, "hovering a mark opens a tooltip")
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(150)
                    rec(pg.locator(".maptip").count() == 0, "Esc closes the tooltip")
                    row = pg.locator(".mapx-list li").nth(3)
                    rid = row.get_attribute("data-mark")
                    row.scroll_into_view_if_needed()
                    row.hover()
                    pg.wait_for_timeout(250)
                    rec(pg.locator(f"svg a.mark.is-hover[data-mark='{rid}']").count() == 1, "hovering a list row lights its mark")
                    row.locator("a").focus()
                    pg.wait_for_timeout(200)
                    rec(pg.locator(f"svg a.mark.is-hover[data-mark='{rid}']").count() == 1, "focusing a list row lights its mark")
                    # select: the mark goes into the URL, the record opens, Back finds it highlighted
                    pg.goto(base + pages["library"])
                    pg.wait_for_timeout(1200)
                    m = pg.locator("svg.terrain a.mark:visible").nth(2)
                    mid = m.get_attribute("data-mark")
                    m.scroll_into_view_if_needed()
                    m.locator("[data-shape], circle, path").last.click(force=True)
                    pg.wait_for_timeout(1200)
                    rec("/q/" in pg.url, "clicking a mark opens its question record", pg.url)
                    pg.go_back()
                    pg.wait_for_timeout(1500)
                    got = re.search(r"mark=([A-Za-z0-9-]+)", pg.url)
                    mid = got.group(1) if got else mid
                    rec(bool(got), "the selected mark is in the URL after Back", pg.url)
                    rec(pg.locator(f"svg a.mark.is-selected[data-mark='{mid}']").count() == 1 and pg.locator(f".mapx-list li.is-selected[data-mark='{mid}']").count() == 1,
                        "Back: the mark and its row are still highlighted")
                    pg.goto(base + pages["library"] + f"#mark={mid}")
                    pg.wait_for_timeout(1200)
                    rec(pg.locator(f"svg a.mark.is-selected[data-mark='{mid}']").count() == 1, "a shared link shows the same selected mark")
                else:
                    m = marks.nth(2)
                    mid = m.get_attribute("data-mark")
                    m.scroll_into_view_if_needed()
                    m.tap(force=True)
                    pg.wait_for_timeout(500)
                    rec(pg.locator(".sheet").count() == 1 and "/q/" not in pg.url, "phone: a tap selects the mark and opens a bottom sheet")
                    rec("mark=" in pg.url, "phone: the selected mark is in the URL", pg.url)
                    pg.locator(".sheet .btn", has_text="Close").tap()
                    pg.wait_for_timeout(300)
                    rec(pg.locator(".sheet").count() == 0, "phone: Close closes the sheet")
                    m.scroll_into_view_if_needed()
                    m.tap(force=True)
                    pg.wait_for_timeout(400)
                    pg.locator(".sheet a", has_text="Open the question").tap()
                    pg.wait_for_timeout(1100)
                    rec("/q/" in pg.url, "phone: 'Open the question' in the sheet opens the record", pg.url)
                # ---- search: filter in the URL, Back restores it, the text is never in the URL --------------------------
                pg.goto(base + "/?lib=diet-and-mortality")
                pg.wait_for_timeout(1500)
                pg.fill("#ask-input", "alcohol and mortality")
                pg.press("#ask-input", "Enter")
                pg.wait_for_timeout(2400)
                rec(pg.locator(".result").count() > 0, f"{device} search: results appear")
                rec("alcohol" not in pg.url.lower(), f"{device} search: the text is not in the URL", pg.url)
                pill = pg.locator(".res-pill", has_text="Disagreements")
                pill.click()
                pg.wait_for_timeout(500)
                rec("f=disagree" in pg.url, f"{device} search: the filter is in the URL", pg.url)
                n_f = pg.locator(".result").count()
                pg.locator(".res-pill", has_text="All").click()
                pg.wait_for_timeout(400)
                pg.go_back()
                pg.wait_for_timeout(500)
                rec("f=disagree" in pg.url and pg.locator(".result").count() == n_f, f"{device} search: Back restores the filter")
                link = pg.locator(".result a").first
                link.scroll_into_view_if_needed()
                pg.wait_for_timeout(200)
                y = pg.evaluate("window.scrollY")
                link.click()
                pg.wait_for_timeout(1100)
                pg.go_back()
                pg.wait_for_timeout(2600)
                rec(pg.locator(".result").count() > 0, f"{device} search: Back from a result brings the results back")
                rec(abs(pg.evaluate("window.scrollY") - y) < 160, f"{device} search: Back restores the scroll position", f"{pg.evaluate('window.scrollY')} vs {y}")
                rec("alcohol" not in pg.url.lower(), f"{device} search: still not in the URL after Back", pg.url)
                # off-topic: a next step
                pg.fill("#ask-input", "quantum error correction")
                pg.press("#ask-input", "Enter")
                pg.wait_for_timeout(1800)
                ask = pg.get_by_role("link", name="Ask for this field")
                rec(ask.count() == 1 and (ask.first.get_attribute("href") or "").startswith("mailto:"), f"{device} off-topic: ends in 'Ask for this field'")
                # ---- hero library in the URL ----------------------------------------------------------------------------
                pg.goto(base + "/")
                pg.wait_for_timeout(1200)
                pg.locator(".map-pills .res-pill", has_text="Nudges").click()
                pg.wait_for_timeout(800)
                rec("lib=nudge-effectiveness" in pg.url, f"{device} home: the library pill puts the library in the URL", pg.url)
                # ---- the hero callout can be clicked ----------------------------------------------------------------------
                pg.goto(base + "/")
                pg.wait_for_timeout(1500)
                pg.locator(".callout-link").first.click(timeout=4000)
                pg.wait_for_timeout(1000)
                rec("/q/" in pg.url, f"{device} home: the featured question's link is clickable", pg.url)
                pg.go_back()
                pg.wait_for_timeout(800)
                rec(pg.url.rstrip("/").endswith(base.rstrip("/")) or "/?" in pg.url or pg.url == base + "/", f"{device}: Back from the question returns home")
                # ---- palette: keyboard path, every result type, focus return ------------------------------------------------
                if not ph:
                    pg.goto(base + "/?lib=diet-and-mortality")
                    pg.wait_for_timeout(1000)
                    pg.locator(".kbd-hint").focus()
                    pg.keyboard.press("Enter")
                    pg.wait_for_timeout(400)
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(300)
                    rec("kbd-hint" in str(pg.evaluate("document.activeElement.className")), "palette: Esc closes it and focus returns to its button")
                    for typed, expect in (("alcohol", "/gap/"), ("Light theme", None), ("Browse the libraries", "/library/")):
                        pg.keyboard.press("Control+k")
                        pg.wait_for_timeout(400)
                        pg.keyboard.type(typed, delay=40)
                        pg.wait_for_timeout(700)
                        if typed == "alcohol":
                            pg.keyboard.press("Enter")
                        else:
                            pg.get_by_role("option", name=re.compile(typed)).first.click()
                        pg.wait_for_timeout(900)
                        ok = (expect in pg.url) if expect else pg.locator("[data-toast]").count() > 0
                        rec(ok, f"palette: '{typed}' result opens or acts", pg.url)
                        pg.goto(base + "/?lib=diet-and-mortality")
                        pg.wait_for_timeout(800)
                # ---- continuity: a short transition, none when reduced; no layout jumps ------------------------------------------
                pg.goto(base + "/library/")
                pg.wait_for_timeout(900)
                pg.evaluate("window.__vt = false; new MutationObserver(() => { if (document.documentElement.dataset.vt) window.__vt = true; }).observe(document.documentElement, { attributes: true })")
                pg.locator("main a[href^='/library/']").first.click()
                pg.wait_for_timeout(900)
                rec(pg.evaluate("window.__vt") is True, f"{device}: moving between pages uses a short transition")
                for name in ("home", "record", "library"):
                    pg.goto(base + pages[name])
                    cls = pg.evaluate("""() => new Promise(res => { let v = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) v += e.value; })
                        .observe({type: 'layout-shift', buffered: true}); setTimeout(() => res(v), 1800); })""")
                    rec(cls < 0.05, f"{device} {name}: no layout jumps (CLS {cls:.3f})")
                # sticky actions never cover content (phone): the bar is sticky inside its column, not fixed
                if ph:
                    pg.goto(base + pages["record"])
                    pg.wait_for_timeout(900)
                    pos = pg.evaluate("getComputedStyle(document.querySelector('.rec-actions')).position")
                    rec(pos == "sticky", "phone record: the action bar is sticky within its column (ends with it)", pos)
                c.close()
            # reduced motion: no transition
            c = br.new_context(reduced_motion="reduce")
            pg = c.new_page()
            pg.goto(base + "/library/")
            pg.wait_for_timeout(900)
            pg.evaluate("window.__vt = false; new MutationObserver(() => { if (document.documentElement.dataset.vt) window.__vt = true; }).observe(document.documentElement, { attributes: true })")
            pg.locator("main a[href^='/library/']").first.click()
            pg.wait_for_timeout(900)
            rec(pg.evaluate("window.__vt") is False, "reduced motion: no page transition")
            c.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
