"""Interaction audit: walk the journeys as a first-time visitor and record what feels wrong.

  .venv/bin/python tools/qa/interaction_audit.py [BASE_URL] [--json out.json]

Desktop 1440 and iPhone 13, light and dark. For each journey it records the steps (click, hover, tap, scroll, back)
and, at each page, automatic observations: interactive elements with no pointer cursor or no hover/focus change, tap
targets under 44 px, things that look like buttons and are not links, dead ends (no next step beyond the chrome),
missing orientation (breadcrumb, active nav), scroll lost after Back, state that is not in the URL, silent buttons
(no toast or state change within 100 ms), layout jumps. Prints one line per problem; the findings are written up in
docs/design/interaction-audit.md. Read-only: it changes nothing on the site.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
FOUND: list[dict] = []


def note(journey: str, device: str, kind: str, where: str, what: str) -> None:
    FOUND.append({"journey": journey, "device": device, "kind": kind, "where": where, "what": what})


JS_AFFORD = """() => {
  const out = [];
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const sel = 'a[href], button, summary, select, input:not([type=hidden]), label[for], [role=button], [role=option]';  // pre and td[tabindex] are focusable only to scroll or reveal; not controls
  document.querySelectorAll(sel).forEach((e) => {
    if (!vis(e) || e.closest('svg') && !e.matches('a')) return;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    const name = (e.getAttribute('aria-label') || e.textContent || e.id || e.className || e.tagName).toString().trim().slice(0, 40);
    if (s.cursor !== 'pointer' && !['INPUT', 'SELECT'].includes(e.tagName) && !(e.tagName === 'A' && e.closest('svg')))
      out.push(['no-pointer', e.tagName + ':' + name]);
    if ((r.height < 44 || r.width < 44) && !e.closest('svg') && e.tagName !== 'INPUT' && !(e.tagName==='A' && r.width>=44 && e.closest('p,li,td,dd,dt,span,small,h1,h2,h3,h4,h5,figcaption')))
      out.push(['small-target', e.tagName + ':' + name + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)]);
  });
  // looks clickable, is not: pill/chip/button-like elements that are neither links nor buttons
  document.querySelectorAll('.chip, .sp-tag, .legend li, .tile-counts span, .status, .res-status, .dots i').forEach((e) => {
    if (!vis(e)) return; const s = getComputedStyle(e);
    if (s.cursor === 'pointer' && !e.closest('a,button,label,summary')) out.push(['pointer-but-inert', e.className + ':' + e.textContent.trim().slice(0, 30)]);
  });
  return out;
}"""

JS_ORIENT = """() => ({
  crumb: !!document.querySelector('.crumbs, nav[aria-label="Breadcrumb"], .crumb, .record-link'),
  navOn: !!document.querySelector('header nav a.on, header nav a[aria-current]'),
  h1: document.querySelectorAll('h1').length,
  nextLinks: [...document.querySelectorAll('main a[href^="/"], .next-steps a, .keep-exploring a')].filter(a => !a.closest('header,footer,.crumbs,.doc-toc')).length,
  toast: !!document.querySelector('[data-toast], .toast'),
  focusRing: (() => { const a = document.querySelector('main a[href]'); if (!a) return null; a.focus(); const s = getComputedStyle(a);
    return s.boxShadow !== 'none' || s.outlineStyle !== 'none'; })()
})"""


def step(journey: str, device: str, fn) -> None:
    """Run one journey; a step that cannot be done (a covered or missing control) is itself a finding."""
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        msg = str(e).split("Call log")[0].strip().splitlines()[0][:160]
        note(journey, device, "step-failed", "journey", msg + " | " + (str(e).split("intercepts pointer events")[0].split("\n")[-1].strip()[:80] if "intercepts" in str(e) else ""))


def audit_page(pg, journey: str, device: str, label: str, expect_inner: bool = True) -> None:
    for kind, what in pg.evaluate(JS_AFFORD):
        note(journey, device, kind, label, what)
    o = pg.evaluate(JS_ORIENT)
    if expect_inner and not o["crumb"]:
        note(journey, device, "orientation", label, "no breadcrumb or 'you are here' cue")
    if expect_inner and not o["navOn"]:
        note(journey, device, "orientation", label, "no active item in the main navigation")
    if expect_inner and o["nextLinks"] < 2:
        note(journey, device, "dead-end", label, f"only {o['nextLinks']} links inside the page: no next step")
    if o["focusRing"] is False:
        note(journey, device, "affordance", label, "first link has no visible focus state")


def back_scroll(pg, journey: str, device: str, label: str) -> None:
    """Scroll down, follow a link, go Back: where are we?"""
    pg.evaluate("window.scrollTo(0, 1400)")
    pg.wait_for_timeout(300)
    y0 = pg.evaluate("window.scrollY")
    link = pg.locator("main a[href^='/q/'], main a[href^='/paper/'], main a[href^='/gap/']").first
    if not link.count():
        return
    link.scroll_into_view_if_needed()
    y1 = pg.evaluate("window.scrollY")
    link.click()
    pg.wait_for_timeout(900)
    pg.go_back()
    pg.wait_for_timeout(1500)
    y2 = pg.evaluate("window.scrollY")
    if abs(y2 - y1) > 120:
        note(journey, device, "lost-scroll", label, f"after Back the page is at {y2}px, it was at {y1}px")


def main(argv: list[str]) -> int:
    base = next((a for a in argv if a.startswith("http")), "http://127.0.0.1:8840")
    out = argv[argv.index("--json") + 1] if "--json" in argv else None
    q = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    dis = next(x for x in q if x["kind"] == "disagreement" and x["verdict"] == "genuine")["qid"]
    opn = next(x for x in q if x["kind"] == "open question" and x["status"] == "listed")["qid"]
    with sync_playwright() as p:
        try:
            br = p.chromium.launch(headless=True)
        except Exception:  # noqa: BLE001
            br = p.chromium.launch(headless=True, channel="chrome")
        for device, ctxargs in (("desktop", {"viewport": {"width": 1440, "height": 900}}), ("iphone13", p.devices["iPhone 13"])):
            for scheme in ("light", "dark"):
                c = br.new_context(color_scheme=scheme, **ctxargs)
                pg = c.new_page()
                dev = f"{device}/{scheme}"
                def j1():
                    pg.goto(base + "/")
                    pg.wait_for_timeout(1500)
                    audit_page(pg, "J1 home", dev, "/", expect_inner=False)
                    cta = pg.locator(".callout a, .callout-link").first
                    if cta.count():
                        cta.click()
                        pg.wait_for_timeout(900)
                        audit_page(pg, "J1 featured question", dev, pg.url.replace(base, ""))
                        pap = pg.locator("a[href^='/paper/']").first
                        if pap.count():
                            pap.click()
                            pg.wait_for_timeout(900)
                            audit_page(pg, "J1 paper", dev, pg.url.replace(base, ""))
                            pg.go_back()
                            pg.wait_for_timeout(900)
                            if "/q/" not in pg.url:
                                note("J1", dev, "navigation", pg.url, "Back from a paper does not return to the question")

                step('J1', dev, j1)
                def j2():
                    pg.goto(base + "/?lib=diet-and-mortality")
                    pg.wait_for_timeout(1200)
                    pg.fill("#ask-input", "alcohol and mortality")
                    pg.press("#ask-input", "Enter")
                    pg.wait_for_timeout(2200)
                    if "alcohol" in pg.url.lower():
                        note("J2", dev, "privacy-ok", "/", "query is (correctly) not in the URL")
                    u_before = pg.url
                    pills = pg.locator(".res-pill")
                    if pills.count() > 1:
                        pills.nth(1).click()
                        pg.wait_for_timeout(400)
                        if pg.url == u_before:
                            note("J2", dev, "state-not-in-url", "/ (results)", "filter pill (Disagreements) is not in the URL; Back/Forward and shared links lose it")
                    audit_page(pg, "J2 results", dev, "/ (results)", expect_inner=False)
                    res = pg.locator(".result a").first
                    if res.count():
                        y = pg.evaluate("window.scrollY")
                        res.click()
                        pg.wait_for_timeout(900)
                        pg.go_back()
                        pg.wait_for_timeout(1500)
                        has_results = pg.locator(".result").count() > 0
                        if not has_results:
                            note("J2", dev, "lost-state", "/ (results)", "after Back from a result the search results are gone (empty page)")
                        elif abs(pg.evaluate("window.scrollY") - y) > 120:
                            note("J2", dev, "lost-scroll", "/ (results)", "after Back the results page scroll position is lost")
                    pg.goto(base + f"/q/{dis}/")
                    pg.wait_for_timeout(900)
                    audit_page(pg, "J2 question", dev, f"/q/{dis}/")
                    rel = pg.locator(".related-list a").first
                    if rel.count():
                        rel.click()
                        pg.wait_for_timeout(900)
                        audit_page(pg, "J2 related question", dev, pg.url.replace(base, ""))

                step('J2', dev, j2)
                def j3():
                    pg.goto(base + "/library/diet-and-mortality/")
                    pg.wait_for_timeout(1200)
                    audit_page(pg, "J3 library map", dev, "/library/diet-and-mortality/")
                    mark = pg.locator("svg.terrain a.mark").first
                    li = pg.locator(".mark-list li a").first
                    if mark.count():
                        mark.hover(force=True)
                        pg.wait_for_timeout(300)
                        lit = pg.evaluate("!!document.querySelector('.mapx-list li.is-hover')")
                        if not lit:
                            note("J3", dev, "sync", "library map", "hovering a mark does not highlight its list item (map and list are not linked)")
                        if device == "iphone13":
                            mark.tap(force=True)
                        else:
                            mark.click(force=True)
                        pg.wait_for_timeout(800)
                        if "/q/" in pg.url:
                            note("J3", dev, "navigation", "library map", "clicking a mark navigates at once; there is no selected state, and Back does not restore a selected mark")
                    pg.goto(base + f"/q/{dis}/")
                    pg.wait_for_timeout(800)
                    for name in ("Cite", "Share", "Watch"):
                        btn = pg.get_by_role("button", name=name).first
                        if not btn.count():
                            continue
                        pg.evaluate("window.__t0 = performance.now()")
                        btn.click()
                        t = None
                        for _ in range(12):
                            pg.wait_for_timeout(25)
                            if pg.evaluate("!!document.querySelector('[data-toast], .toast') || document.querySelector('[role=status]')?.textContent.trim().length > 0"):
                                t = pg.evaluate("performance.now() - window.__t0")
                                break
                        if t is None or t > 160:
                            note("J3", dev, "no-feedback", f"/q/{dis}/ {name}", f"no toast or state change within 100 ms (saw {t})")

                step('J3', dev, j3)
                def j4():
                    pg.goto(base + "/?lib=diet-and-mortality")
                    pg.wait_for_timeout(1000)
                    pg.fill("#ask-input", "quantum error correction")
                    pg.press("#ask-input", "Enter")
                    pg.wait_for_timeout(1800)
                    ask = pg.get_by_role("link", name="Ask for this field")
                    if not ask.count():
                        note("J4", dev, "dead-end", "/ (off-topic)", "no 'Ask for this field' link")
                    else:
                        href = ask.first.get_attribute("href") or ""
                        if not href.startswith("mailto:"):
                            note("J4", dev, "surprise", "/ (off-topic)", "request link is not an email draft")
                        else:
                            note("J4", dev, "info", "/ (off-topic)", "request opens the mail app with no on-page confirmation that anything happened")

                step('J4', dev, j4)
                def j5():
                    pg.goto(base + "/")
                    pg.wait_for_timeout(1000)
                    trigger = pg.locator(".kbd-hint")
                    trigger.focus()
                    pg.keyboard.press("Enter")
                    pg.wait_for_timeout(500)
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(300)
                    active = pg.evaluate("document.activeElement && (document.activeElement.className || document.activeElement.tagName)")
                    if "kbd-hint" not in str(active):
                        note("J5", dev, "keyboard", "palette", f"after Esc focus is on {active!r}, not back on the button that opened it")

                step('J5', dev, j5)
                def j6():
                    pg.goto(base + "/accuracy/")
                    pg.wait_for_timeout(800)
                    audit_page(pg, "J6 accuracy", dev, "/accuracy/")
                    back_scroll(pg, "J6", dev, "/accuracy/")
                    # layout jumps
                    cls = pg.evaluate("""() => new Promise(res => { let v = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) v += e.value; })
                        .observe({type: 'layout-shift', buffered: true}); setTimeout(() => res(v), 800); })""")
                    if cls > 0.05:
                        note("J6", dev, "layout-shift", "/accuracy/", f"CLS {cls:.3f}")

                step('J6', dev, j6)
                c.close()
        br.close()
    uniq = {}
    for f in FOUND:
        uniq.setdefault((f["journey"], f["kind"], f["where"], f["what"]), []).append(f["device"])
    for (j, k, w, what), devs in sorted(uniq.items()):
        if k in ("privacy-ok", "info"):
            continue
        print(f"[{k}] {j} {w}: {what}  ({', '.join(sorted(set(devs)))})")
    if out:
        Path(out).write_text(json.dumps(FOUND, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
