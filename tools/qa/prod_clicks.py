#!/usr/bin/env python3
"""Click-and-timing audit against a live site (default: production).

For each page it clicks every nav link, tab, filter, pill, toggle and button it can find and records, per click:
  * first_visible_ms  click -> first visible change in the page (DOM change, then two animation frames)
  * ready_ms          click -> the page has settled (URL changed and nothing changed for 400 ms), for navigations
  * inp_ms            the longest input-event duration the browser reported for that click
  * dead              nothing at all happened (no DOM change, no URL change, no scroll); `needs_two` if a second
                      click worked
plus console errors, page errors and failed requests (JS chunk 404s counted separately). A stale-tab check blocks
JS chunks the page has not loaded yet (what an old tab sees after a deploy) and navigates.

    python tools/qa/prod_clicks.py --profile desktop --out out.json
    python tools/qa/prod_clicks.py --profile phone --out out.json          # iPhone 13, 4x CPU, Fast 3G
    python tools/qa/prod_clicks.py --gate --out out.json                   # exit 1 if a target is missed

Never run against anything but a site you own. Search text is typed into the page only (it is never in a URL).
"""
import argparse, json, re, statistics, sys, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, Error as PWError

BASE = "https://www.research-map.com"
PAGES = {
    "home": "/",
    "library": "/library/",
    "record": "/q/QNLS7DQG/",
    "paper": "/paper/W2734724639/",
    "matrix": "/matrix/",
    "accuracy": "/accuracy/",
    "briefs": "/briefs/",
}
QUERY = "why do language models sound confident when they're wrong"
SEL = ("a[href], button, [role=tab], [role=button], summary, select, input[type=checkbox], input[type=radio], "
       "input[type=search], input[type=text]")

INSTALL = """
(() => {
  if (window.__rm) return;
  const rm = window.__rm = {armed:false, t0:0, mut:null, vis:null, last:0, inp:0, scrolled:false};
  const note = () => {
    if (!rm.armed) return;
    const n = performance.now(); rm.last = n;
    if (rm.mut === null) { rm.mut = n; requestAnimationFrame(() => requestAnimationFrame(() => { rm.vis = performance.now(); })); }
  };
  new MutationObserver(note).observe(document, {subtree:true, childList:true, attributes:true, characterData:true});
  for (const t of ['change','input','toggle']) addEventListener(t, note, true);
  addEventListener('scroll', () => { if (rm.armed) { rm.scrolled = true; note(); } }, true);
  addEventListener('pointerdown', e => { if (rm.armed) rm.t0 = e.timeStamp; }, true);
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (rm.armed && e.startTime >= rm.t0 - 50) rm.inp = Math.max(rm.inp, e.duration); })
          .observe({type:'event', durationThreshold:16}); } catch (e) {}
})();
"""
ARM = "(() => { const r = window.__rm; r.armed = true; r.mut = null; r.vis = null; r.last = 0; r.inp = 0; r.scrolled = false; r.t0 = performance.now(); r.href0 = location.href; })()"
STATE = "(() => { const r = window.__rm; return r ? {href0: r.href0, href: location.href, now: performance.now(), t0: r.t0, mut: r.mut, vis: r.vis, last: r.last, inp: r.inp, scrolled: r.scrolled, h1: !!(document.querySelector('h1') && document.querySelector('h1').textContent.trim())} : null; })()"

LIST = """
(root) => {
  const out = [], seen = new Set();
  const scope = root ? document.querySelector(root) : document;
  if (!scope) return out;
  for (const el of scope.querySelectorAll(%r)) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width < 4 || r.height < 4 || cs.visibility === 'hidden' || cs.display === 'none' || el.disabled) continue;
    if (el.closest('[aria-hidden=true],[inert]')) continue;
    if (el.matches('[aria-pressed=true],[aria-selected=true],[aria-current=page]')) continue;   // already the selected one
    { const dt = el.closest('details:not([open])'); if (dt && !(el.tagName === 'SUMMARY' && el.parentElement === dt)) continue; }
    const isA = el.tagName.toUpperCase() === 'A';
    const href = isA ? el.getAttribute('href') : null;
    if (href !== null && (!href.startsWith('/') || href.startsWith('//') || el.target === '_blank' || /\\.(json|csv|txt|pdf|xml)(\\?|$)/.test(href) || el.hasAttribute('download'))) continue;
    if (href && !href.includes('#') && new URL(href, location.href).pathname === location.pathname) continue;   // a link to this very page does nothing, rightly
    const text = (el.getAttribute('aria-label') || el.textContent || el.getAttribute('placeholder') || el.value || '').trim().replace(/\\s+/g, ' ').slice(0, 60);
    const chrome = !!el.closest('header, footer, nav');
    const key = [el.tagName, el.type || '', text, href || ''].join('|');
    const n = [...seen].filter(k => k === key).length; seen.add(key);
    const idx = [...document.querySelectorAll(%r)].filter(e => [e.tagName, e.type || '', (e.getAttribute('aria-label') || e.textContent || e.getAttribute('placeholder') || e.value || '').trim().replace(/\\s+/g, ' ').slice(0, 60), e.tagName.toUpperCase() === 'A' ? e.getAttribute('href') : ''].join('|') === key).indexOf(el);
    out.push({key, idx, tag: el.tagName.toLowerCase(), type: el.type || '', text, href, chrome, dup: n});
  }
  return out;
}
""" % (SEL, SEL)

FIND = """
([key, idx]) => {
  const els = [...document.querySelectorAll(%r)].filter(e => [e.tagName, e.type || '', (e.getAttribute('aria-label') || e.textContent || e.getAttribute('placeholder') || e.value || '').trim().replace(/\\s+/g, ' ').slice(0, 60), e.tagName.toUpperCase() === 'A' ? e.getAttribute('href') : ''].join('|') === key);
  const el = els[idx] || els[0];
  if (!el) return null;
  el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
  const rs = el.getClientRects();
  const r = rs.length ? rs[0] : el.getBoundingClientRect();   // a link that wraps over lines: aim at its first line
  const cs = getComputedStyle(el);
  const dt = el.closest('details:not([open])');
  const visible = r.width > 3 && r.height > 3 && cs.visibility !== 'hidden' && cs.display !== 'none' && !el.closest('[aria-hidden=true],[inert]') && !(dt && !(el.tagName === 'SUMMARY' && el.parentElement === dt));
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const top = document.elementFromPoint(cx, cy);
  const covered = !!visible && !(top && (top === el || el.contains(top) || top.contains(el)));
  const chain = []; for (let n = el; n && chain.length < 4; n = n.parentElement) chain.push(n.tagName.toLowerCase() + (n.className && typeof n.className === 'string' ? '.' + n.className.split(' ')[0] : ''));
  return {chain: chain.join(' < '), x: cx, y: cy, w: r.width, h: r.height, visible, covered, by: covered && top ? top.tagName.toLowerCase() + '.' + String(top.className).slice(0, 40) : ''};
}
""" % SEL


class Run:
    def __init__(self, ctx, page, prof, base, log):
        self.ctx, self.page, self.prof, self.base, self.log = ctx, page, prof, base, log
        self.events = []     # console errors, page errors, failed requests with a timestamp
        self.step = "load"
        self.t_start = time.time()
        page.on("console", lambda m: self.events.append(("console", m.text[:200], m.location.get("url", "")[:140])) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.events.append(("pageerror", str(e)[:200], "")))
        page.on("requestfailed", lambda r: None if "ERR_ABORTED" in (r.failure or "") else self.events.append(("requestfailed", (r.failure or "")[:80], r.url[:160])))
        page.on("response", lambda r: self.events.append(("chunk404" if "/_next/static/" in r.url else "http%d" % r.status, str(r.status), r.url[:160])) if r.status >= 400 else None)

    def goto(self, path):
        for attempt in range(2):
            try:
                self.page.goto(self.base + path, wait_until="load", timeout=60000)
                self.page.wait_for_selector("h1", timeout=30000)
                self.page.evaluate(INSTALL)
                self.page.wait_for_timeout(600 if self.prof == "desktop" else 1500)   # let hydration finish
                return True
            except PWError as e:
                self.log("goto %s failed (%s)" % (path, str(e)[:80]))
        return False

    def open_menu(self):
        try:
            b = self.page.locator(".menu-btn")
            if b.count() and b.first.is_visible():
                b.first.click(timeout=3000)
                self.page.wait_for_timeout(400)
        except PWError:
            pass

    def click_one(self, spec, root_state=None, menu=False):
        page = self.page
        if menu:
            self.open_menu()
        pos = page.evaluate(FIND, [spec["key"], spec["idx"]])
        if pos and pos.get("covered"):
            page.wait_for_timeout(500)     # a drawer or sheet that is still sliding away is not a dead click
            pos = page.evaluate(FIND, [spec["key"], spec["idx"]])
        if not pos or not pos["visible"]:
            return None          # not on screen in this state of the page (an earlier click closed or changed it)
        n_ev = len(self.events)
        path0 = urlparse(page.url).path + urlparse(page.url).query
        page.evaluate(ARM)
        t0py = time.perf_counter()
        if spec["tag"] == "select":
            sidx = page.evaluate("([x, y]) => [...document.querySelectorAll('select')].findIndex(s => { const r = s.getBoundingClientRect(); return Math.abs(r.x + r.width / 2 - x) < 3 && Math.abs(r.y + r.height / 2 - y) < 3; })", [pos["x"], pos["y"]])
            sel = page.locator("select").nth(max(sidx, 0))
            vals = sel.evaluate("s => [...s.options].map(o => o.value)")
            cur = sel.input_value()
            nxt = next((v for v in vals if v != cur), cur)
            sel.select_option(nxt)
        elif spec["tag"] == "input" and spec["type"] in ("search", "text"):
            page.mouse.click(pos["x"], pos["y"])
            page.keyboard.type("a", delay=0)
        else:
            page.mouse.click(pos["x"], pos["y"])
        hard = False
        timeout = 6 if self.prof == "desktop" else 14
        res = {"first_visible_ms": None, "ready_ms": None, "inp_ms": 0, "dead": False, "navigated": False, "hard": False}
        deadline = time.time() + timeout
        s = None
        while time.time() < deadline:
            try:
                s = page.evaluate(STATE)
            except PWError:
                hard = True
                try:
                    page.wait_for_load_state("load", timeout=30000)
                    page.wait_for_selector("h1", timeout=15000)
                except PWError:
                    pass
                res["ready_ms"] = round((time.perf_counter() - t0py) * 1000)
                res["first_visible_ms"] = res["ready_ms"]
                res["hard"] = True
                res["navigated"] = True
                page.evaluate(INSTALL)
                break
            if s is None:
                page.evaluate(INSTALL)
                time.sleep(0.05)
                continue
            changed_url = s["href"] != s["href0"]
            if s["mut"] is not None or changed_url:
                if s["now"] - s["last"] > 400 and (s["vis"] is not None):
                    res["navigated"] = changed_url
                    res["first_visible_ms"] = round(s["vis"] - s["t0"])
                    res["ready_ms"] = round(s["last"] - s["t0"])
                    res["inp_ms"] = round(s["inp"])
                    break
            else:
                time.sleep(0.05)
                if time.time() > deadline - (timeout - 2.5):
                    # 2.5 s with no response of any kind
                    pass
            time.sleep(0.03)
        else:
            if s and s["mut"] is None and s["href"] == s["href0"] and not s["scrolled"]:
                res["dead"] = True
            elif s:
                res["first_visible_ms"] = round((s["vis"] or s["last"] or s["now"]) - s["t0"])
                res["ready_ms"] = round(s["last"] - s["t0"]) if s["last"] else None
        if res["dead"]:
            # a second try
            try:
                pos = page.evaluate(FIND, [spec["key"], spec["idx"]])
                page.evaluate(ARM)
                page.mouse.click(pos["x"], pos["y"])
                page.wait_for_timeout(1500)
                s2 = page.evaluate(STATE)
                res["needs_two"] = bool(s2 and (s2["mut"] is not None or s2["scrolled"] or s2["href"] != s2["href0"]))
            except PWError:
                res["needs_two"] = True
        if pos.get("covered"):
            res["dead"] = True
            res["covered_by"] = pos["by"]
        if res["dead"]:
            res["where"] = pos.get("chain")
        res["events"] = [e for e in self.events[n_ev:]]
        res["label"] = (spec["text"] or spec["href"] or spec["tag"])[:50]
        res["tag"] = spec["tag"]
        res["href"] = spec["href"]
        res["path_after"] = urlparse(page.url).path
        return res

    def restore(self, path):
        try:
            self.page.keyboard.press("Escape")
        except PWError:
            pass
        now = urlparse(self.page.url).path
        if now != path:
            return self.goto(path)
        return True

    def pick(self, specs, cap, on_home):
        """Buttons and controls first, then links; header/footer links only on the home page."""
        ctl = [s for s in specs if s["tag"] != "a" and (on_home or not s["chrome"])]
        lnk = [s for s in specs if s["tag"] == "a" and (on_home or not s["chrome"])]
        seen, out, per = set(), [], {}
        for s in ctl + lnk:
            k = (s["tag"], s["text"], s["href"])
            if k in seen:
                continue
            seen.add(k)
            if s["tag"] == "a":
                seg = (s["href"] or "").split("/")[1] if s["href"] else ""
                per[seg] = per.get(seg, 0) + 1
                if per[seg] > 3 and seg in ("paper", "q", "gap", "findings", "gaps"):
                    continue
            out.append(s)
        return out[:cap]


def run_pages(base, prof, cap, only, log):
    rows, stale = [], {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        if prof == "phone":
            ctx = b.new_context(**p.devices["iPhone 13"])
        else:
            ctx = b.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        if prof == "phone":
            cdp = ctx.new_cdp_session(page)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            cdp.send("Network.enable")
            cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 562, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})
        r = Run(ctx, page, prof, base, log)
        for name, path in PAGES.items():
            if only and name not in only:
                continue
            log("== %s %s" % (prof, name))
            t0 = time.perf_counter()
            ok = r.goto(path)
            load_ms = round((time.perf_counter() - t0) * 1000)
            rows.append({"page": name, "kind": "load", "label": "page load (until h1 + hydration wait)", "ready_ms": load_ms, "events": [], "dead": not ok, "inp_ms": 0})
            if not ok:
                continue
            on_home = name == "home"
            menu = prof == "phone" and on_home
            if prof == "phone":
                # phone: header navigation lives behind the menu button on every page
                r.open_menu()
            specs = page.evaluate(LIST, None)
            if menu:
                r.open_menu()
                specs = [s for s in page.evaluate(LIST, None)]
            picks = r.pick(specs, cap, on_home)
            if prof == "phone":
                # header nav links are hidden until the menu opens: test them through the menu on every page's first pass
                nav = [s for s in specs if s["tag"] == "a" and s["chrome"] and s["href"] in ("/library/", "/questions/", "/briefs/", "/accuracy/", "/method/", "/about/")]
                if on_home:
                    picks = (nav or picks[:0]) + [s for s in picks if s not in nav]
            for spec in picks:
                r.step = "%s: %s" % (name, spec["text"] or spec["href"])
                res = r.click_one(spec, menu=(prof == "phone" and spec["chrome"] and spec["tag"] == "a"))
                if res is None:
                    continue
                res.update({"page": name, "kind": "click"})
                rows.append(res)
                log("  %-34s fv=%s ready=%s inp=%s%s%s" % (res["label"][:34], res["first_visible_ms"], res["ready_ms"], res["inp_ms"], " DEAD" if res["dead"] else "", " ERR" if res["events"] else ""))
                if res.get("hard") or urlparse(page.url).path != path:
                    # after a full page load (the library switcher reloads on purpose) start the page again and wait for it
                    # to hydrate, so the next tap is not made on a half-loaded page
                    r.goto(path)
                    if prof == "phone":
                        r.open_menu() if False else None
                else:
                    page.keyboard.press("Escape")
        # ---- search ----
        if not only or "search" in only:
            log("== %s search" % prof)
            if r.goto("/"):
                t0 = time.perf_counter()
                inp = page.locator("form input").first
                inp.fill(QUERY)
                n_ev = len(r.events)
                page.evaluate(ARM)
                t0py = time.perf_counter()
                inp.press("Enter")
                try:
                    # a result list, or the honest "nothing matches in this library" answer: either is a response
                    page.wait_for_function("() => !!document.querySelector('.res-grid') || /so nothing is guessed/.test(document.body.innerText)", timeout=30000)
                    rows.append({"page": "search", "kind": "click", "label": "search: Enter", "ready_ms": round((time.perf_counter() - t0py) * 1000), "first_visible_ms": None, "inp_ms": 0, "dead": False, "events": r.events[n_ev:]})
                except PWError:
                    state = page.evaluate("({url: location.href, input: (document.querySelector('form input') || {}).value, grid: !!document.querySelector('.res-grid'), pal: !!document.querySelector('.cmdk-scrim'), nav: document.documentElement.dataset.nav || ''})")
                    rows.append({"page": "search", "kind": "click", "label": "search: Enter", "ready_ms": None, "dead": True, "events": r.events[n_ev:], "where": json.dumps(state)})
                if page.locator(".res-grid").count():
                    page.wait_for_timeout(1000)
                    specs = page.evaluate(LIST, ".res-grid")
                    for spec in [s for s in specs if s["tag"] != "a"][:8] + [s for s in specs if s["tag"] == "a"][:3]:
                        res = r.click_one(spec)
                        if res is None:
                            continue
                        res.update({"page": "search", "kind": "click"})
                        rows.append(res)
                        log("  %-34s fv=%s ready=%s inp=%s%s" % (res["label"][:34], res["first_visible_ms"], res["ready_ms"], res["inp_ms"], " DEAD" if res["dead"] else ""))
                        if urlparse(page.url).path != "/":
                            break
        # ---- stale tab ----
        if not only or "stale" in only:
            log("== %s stale tab" % prof)
            stale = stale_test(b, p, prof, base, log)
        out_events = list(r.events)
        b.close()
    return rows, stale, out_events


def stale_test(b, p, prof, base, log):
    """Load a page, then make every JS chunk it has not loaded yet (and the next page's data) 404, as an old tab
    does after a deploy, then click on to other pages. Reports whether the visitor ends up on a working page."""
    result = []
    for variant in ("chunks", "pagedata"):
        ctx = b.new_context(**(p.devices["iPhone 13"] if prof == "phone" else {"viewport": {"width": 1440, "height": 900}}))
        page = ctx.new_page()
        seen = set()
        page.on("response", lambda r: seen.add(r.url) if "/_next/static/" in r.url else None)
        page.goto(base + "/", wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(1200)
        def block(route):
            u = route.request.url
            if variant == "chunks" and "/_next/static/" in u and u not in seen:
                return route.fulfill(status=404, body="not found")
            if variant == "pagedata" and (u.endswith("index.txt") or "_rsc=" in u or "index.txt?" in u) and "/_next/" not in u:
                return route.fulfill(status=404, body="not found")
            return route.continue_()
        page.route("**/*", block)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:120]))
        if prof == "phone":
            try:
                page.locator(".menu-btn").first.click(timeout=3000); page.wait_for_timeout(400)
            except PWError:
                pass
        for href in ("/questions/", "/accuracy/", "/briefs/", "/method/"):
            # the site navigation first (the sidebar; on a phone the menu), opening a closed More or the phone menu;
            # a content link only when the navigation has none (a link behind an open phone menu is covered)
            nav = 'nav#site-nav a[href="%s"]:visible' % href
            if not page.locator(nav).count():
                try:
                    page.evaluate("""h => { const a = document.querySelector(`nav#site-nav a[href="${h}"]`);
                        const d = a && a.closest('details:not([open])'); if (d) d.open = true; }""", href)
                    if prof == "phone" and not page.locator(nav).count() and page.locator(".menu-btn:visible").count():
                        page.locator(".menu-btn").first.click(timeout=3000)
                    page.wait_for_timeout(400)
                except PWError:
                    pass
            loc = page.locator(nav).first if page.locator(nav).count() else page.locator('a[href="%s"]:visible' % href).first
            if not loc.count():
                result.append({"variant": variant, "to": href, "outcome": "no link on the page"})
                continue
            before = page.url
            t0 = time.perf_counter()
            try:
                loc.click(timeout=5000)
                for _ in range(60):      # up to 12 s: the page may reload or go the plain way after its own wait
                    page.wait_for_timeout(200)
                    try:
                        if urlparse(page.url).path.rstrip("/") == href.rstrip("/") and page.locator("h1").count() > 0 and page.evaluate("document.documentElement.dataset.nav !== 'pending'"):
                            break
                    except PWError:
                        pass
                ok = urlparse(page.url).path.rstrip("/") == href.rstrip("/") and page.locator("h1").count() > 0
                reloads = page.evaluate("performance.getEntriesByType('navigation').length")
                result.append({"variant": variant, "to": href, "outcome": "reached" if ok else "STUCK at %s" % urlparse(page.url).path,
                               "ms": round((time.perf_counter() - t0) * 1000), "errors": errors[-2:]})
            except PWError as e:
                result.append({"variant": variant, "to": href, "outcome": "click failed: %s" % str(e)[:400]})
            if urlparse(page.url).path != "/":
                page.unroute("**/*")
                page.goto(base + "/", wait_until="networkidle", timeout=60000)
                page.route("**/*", block)
                if prof == "phone":
                    try:
                        page.locator(".menu-btn").first.click(timeout=3000); page.wait_for_timeout(400)
                    except PWError:
                        pass
        ctx.close()
    return result


def summarize(rows):
    clicks = [r for r in rows if r.get("kind") == "click"]
    dead = [r for r in clicks if r.get("dead")]
    two = [r for r in clicks if r.get("needs_two")]
    errs = [(r["page"], r["label"], e) for r in clicks for e in r.get("events", [])]
    slow = sorted([r for r in clicks if (r.get("ready_ms") or 0) > 0], key=lambda r: -(r["ready_ms"] or 0))
    inp = sorted([r for r in clicks if r.get("inp_ms")], key=lambda r: -r["inp_ms"])
    return {"clicks": len(clicks), "dead": len(dead), "needs_two": len(two), "errors": len(errs),
            "chunk404": sum(1 for e in errs if e[2][0] == "chunk404"),
            "median_ready_ms": statistics.median([r["ready_ms"] for r in clicks if r.get("ready_ms")]) if clicks else None,
            "max_inp_ms": inp[0]["inp_ms"] if inp else 0,
            "slowest": [(r["page"], r["label"], r["ready_ms"], r.get("first_visible_ms")) for r in slow[:8]],
            "worst_inp": [(r["page"], r["label"], r["inp_ms"]) for r in inp[:6]],
            "dead_list": [(r["page"], r["label"]) for r in dead], "two_list": [(r["page"], r["label"]) for r in two]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--profile", choices=["desktop", "phone"], default="desktop")
    ap.add_argument("--cap", type=int, default=0, help="max elements per page (default 40 desktop, 22 phone)")
    ap.add_argument("--only", default="", help="comma list of page names, search, stale")
    ap.add_argument("--out", required=True)
    ap.add_argument("--gate", action="store_true")
    a = ap.parse_args()
    cap = a.cap or (40 if a.profile == "desktop" else 22)
    only = set(x for x in a.only.split(",") if x)
    logf = open(a.out + ".log", "w")
    def log(m):
        logf.write(m + "\n"); logf.flush()
    rows, stale, events = run_pages(a.base, a.profile, cap, only, log)
    if a.base.startswith("http://127.0.0.1") or a.base.startswith("http://localhost"):
        # the local QA server has no Vercel analytics script: its 404 is not a finding about the site
        for r in rows:
            r["events"] = [e for e in r.get("events", []) if "_vercel/insights" not in e[2] and "_vercel/insights" not in e[1]
                           and not (e[0] == "console" and "Refused to execute script" in e[1])]
        events = [e for e in events if "_vercel/insights" not in e[2]]
    summ = summarize(rows)
    json.dump({"profile": a.profile, "base": a.base, "rows": rows, "stale": stale, "summary": summ, "all_events": events}, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k in ("clicks", "dead", "needs_two", "errors", "chunk404", "median_ready_ms", "max_inp_ms")}))
    if a.gate:
        lim = 1000 if a.profile == "desktop" else 2500
        bad = [r for r in rows if r.get("kind") == "click" and r.get("navigated") and (r.get("ready_ms") or 0) > lim]
        stuck = [s for s in stale if not str(s["outcome"]).startswith("reached")]
        fail = summ["dead"] or summ["errors"] or summ["chunk404"] or bad or stuck or summ["max_inp_ms"] > 200
        if fail:
            for page, label in summ["dead_list"]:
                print("  dead click: %s: %s" % (page, label))
            for r in bad:
                print("  slow navigation (%d ms): %s: %s" % (r["ready_ms"], r["page"], r["label"]))
            for r in rows:
                for e in r.get("events", [])[:2]:
                    print("  %s: %s: %s %s" % (r.get("page"), r.get("label"), e[0], str(e[1])[:100]))
            for st in stuck:
                print("  stale tab: %s -> %s: %s" % (st["variant"], st["to"], st["outcome"]))
            print("GATE FAIL: dead=%d errors=%d chunk404=%d slow_nav=%d stale_stuck=%d max_inp=%d" % (summ["dead"], summ["errors"], summ["chunk404"], len(bad), len(stuck), summ["max_inp_ms"]))
            sys.exit(1)
        print("GATE OK")


if __name__ == "__main__":
    main()
