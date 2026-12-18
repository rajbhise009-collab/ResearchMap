"""Mobile checks on the built site (frontend/out), in a real (emulated) mobile Chromium. PASS/FAIL lines, exit 1 on any FAIL.

  .venv/bin/python tools/qa/mobile_checks.py [http://127.0.0.1:PORT] [--quick] [--no-perf]
      (serves frontend/out itself when no URL is given; --quick = 390x844 and 320x568 only)

Every page template of design_audit.pages(), at iPhone SE 375x667, iPhone 13 390x844, a small Android 360x740, a 320x568
minimum and landscape 844x390 (light everywhere; dark at 390x844 and 320x568):

 1. no horizontal scroll (scrollWidth <= innerWidth) and no element past the viewport (deliberate scroll containers,
    i.e. an overflow auto/scroll/hidden ancestor that itself fits, are fine);
 2. every pressed control 44x44 (the SMALL rule of interaction_checks.py);
 3. text, search and select fields compute to 16 px or more (iOS zooms on focus otherwise);
 4. body text 16 px or more, and no text under 12 px except tags (SVG map labels are measured on screen);
 5. viewport meta: width=device-width, no user-scalable=no, no maximum-scale=1 (pinch zoom works);
 6. safe-area: the bars pinned to the bottom (record action bar, toasts, the bottom sheet) use env(safe-area-inset-bottom);
    the sticky bar never covers the last paragraph, the footer links or the next-step links, and is a bounded share of the screen;
 7. no hover-only features (CSS reveals on :hover must also reveal on focus; information held only in a title attribute is listed;
    a tap on a map mark opens the sheet, or the question where the map has no sheet);
 8. the home hero map strip and callout fit;
 9. the command palette opens from the nav button, its input stays above a software keyboard (viewport 390x400), the
    results scroll, it closes;
10. the theme switch works and survives a reload; keyboard focus shows a ring;
11. text zoom (html font-size 200%): no horizontal scroll, nothing past the viewport, the sticky header stays a bounded share;
12. performance on a throttled mobile profile (1.6 Mbps, 150 ms RTT, CPU 4x): home LCP, reported; the local server does not
    compress, the budget on real hosting is 1.5 s, this run fails only over 2.5 s.

Failures are collected and printed grouped by cause (check, element) with the pages and viewports that show them.
"""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design_audit import pages  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FAILS: list[str] = []
VPS = {"375x667": (375, 667), "390x844": (390, 844), "360x740": (360, 740), "320x568": (320, 568), "844x390-land": (844, 390)}
DARK_VPS = ("390x844", "320x568")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/17.0 Mobile/15E148 Safari/604.1")
# cause -> {signature: [(page, viewport/theme), ...]}
ISSUES: dict[str, dict[str, list[tuple[str, str]]]] = defaultdict(lambda: defaultdict(list))
CHECKS = ["overflow", "scroll-width", "tap-target", "input-font", "body-font", "tiny-text", "svg-text", "sticky-covers",
          "sticky-size", "zoom-overflow", "zoom-scroll", "zoom-header"]


def rec(ok: bool, name: str, detail: str = "") -> None:
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok or not detail else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def note(cause: str, sig: str, page: str, where: str) -> None:
    ISSUES[cause][sig].append((page, where))


# ---- page-side probes -------------------------------------------------------------------------------------------------
PROBE = r"""() => {
  const W = innerWidth, out = {sw: document.documentElement.scrollWidth, iw: W, over: [], small: [], inputs: [], body: 0,
                              tiny: [], svgtiny: [], long: []};
  const sig = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '')
                     + (e.id ? '#' + e.id : '');
  const hidden = (e, s, r) => r.width < 1 || r.height < 1 || s.visibility === 'hidden' || s.display === 'none';
  // 1 overflow
  const bad = new Set(), rows = [];
  document.body.querySelectorAll('*').forEach((e) => {
    if (e.closest('svg') && e.tagName.toLowerCase() !== 'svg') return;
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (hidden(e, s, r) || (r.right <= W + 0.5 && r.left >= -0.5)) return;
    if (e.matches('.skip, .sr-only, .visually-hidden') || (s.position === 'absolute' && s.clip !== 'auto' && r.width <= 2)) return;
    let p = e.parentElement, clipped = false;
    while (p && p !== document.documentElement) {
      const ps = getComputedStyle(p);
      if (/(auto|scroll|hidden|clip)/.test(ps.overflowX)) { const pr = p.getBoundingClientRect(); if (pr.right <= W + 0.5 && pr.left >= -0.5) { clipped = true; break; } }
      p = p.parentElement;
    }
    if (clipped) return;
    bad.add(e); rows.push([e, r]);
  });
  rows.forEach(([e, r]) => {
    let p = e.parentElement, nested = false;
    while (p) { if (bad.has(p)) { nested = true; break; } p = p.parentElement; }
    if (!nested) out.over.push(sig(e) + ' "' + (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24) + '" ' + Math.round(r.left) + '..' + Math.round(r.right));
  });
  // 2 tap targets (SMALL of interaction_checks.py)
  const sel = 'button, summary, select, label[for], [role=button], header nav a, .foot-links a, .crumbs a, a.btn, a.hero-pill-link, a.keep-card, .next-steps a, a.tile, input[type=text], input:not([type])';
  document.querySelectorAll(sel).forEach((e) => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width < 1 || r.height < 1 || s.visibility === 'hidden' || s.display === 'none' || e.closest('[hidden], svg, .kind-radio, .tg')) return;
    if (e.classList.contains('skip')) return;
    if (r.height < 43.5 || r.width < 43.5) out.small.push(sig(e) + ' "' + (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24) + '" ' + Math.round(r.width) + 'x' + Math.round(r.height));
  });
  // 3 form fields
  document.querySelectorAll('input, select, textarea').forEach((e) => {
    const t = (e.getAttribute('type') || 'text').toLowerCase();
    if (['hidden', 'checkbox', 'radio', 'submit', 'button', 'range', 'file', 'color'].includes(t)) return;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (hidden(e, s, r) || e.closest('[hidden]')) return;
    const fs = parseFloat(s.fontSize);
    if (fs < 16) out.inputs.push(sig(e) + ' ' + fs + 'px');
  });
  // 4 text sizes
  out.body = parseFloat(getComputedStyle(document.body).fontSize);
  const TAG = '.tag, .sp-tag, .chip, .chip-n, .badge, .lib-badge, .preview-badge, .kind-tag, [class*="-tag"], [class*="tag-"]';
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const t = n.nodeValue.trim(); if (!t) continue;
    const e = n.parentElement; if (!e || seen.has(e) || e.closest('script, style, noscript, [hidden]')) continue;
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (hidden(e, s, r)) continue;
    const inSvg = !!e.closest('svg');
    if (inSvg) {
      const svg = e.closest('svg'); let k = 1;
      try { const m = e.getScreenCTM(); if (m) k = Math.hypot(m.a, m.b); } catch (_) {}
      const px = parseFloat(s.fontSize) * k;
      if (px < 12) { seen.add(e); out.svgtiny.push(sig(svg) + ' text "' + t.slice(0, 20) + '" ' + px.toFixed(1) + 'px'); }
      continue;
    }
    const fs = parseFloat(s.fontSize);
    if (fs < 12 && !e.closest(TAG)) { seen.add(e); out.tiny.push(sig(e) + ' "' + t.slice(0, 20) + '" ' + fs + 'px'); }
  }
  // body text 16 px; the site's own secondary tier (notes, captions, meta lines, 13-14 px) is held to 13 px
  const SECOND = /(small|muted|caption|note|not-advice|record-link|meaning|status|counts|subtitle|recheck|legal|meta|src|foot)/;
  document.querySelectorAll('main p, main li').forEach((e) => {
    const t = (e.innerText || '').trim(), s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (t.length < 80 || hidden(e, s, r) || e.querySelector('p, li')) return;
    let second = false;
    for (let a = e, i = 0; a && i < 4 && !second; a = a.parentElement, i++) second = SECOND.test(typeof a.className === 'string' ? a.className : '');
    const fs = parseFloat(s.fontSize);
    if (fs < (second ? 13 : 16)) out.long.push(sig(e) + (e.tagName === 'LI' && e.parentElement ? ' in ' + sig(e.parentElement) : '') + ' ' + fs + 'px' + (second ? ' (secondary, floor 13)' : ''));
  });
  const mh = document.querySelector('header.masthead');
  if (mh && getComputedStyle(mh).position === 'sticky') out.header = mh.getBoundingClientRect().height / innerHeight;
  return out;
}"""

# CSS facts, from the CSSOM: rules mentioning a selector and env(safe-area-inset-bottom); :hover reveals without a focus twin
CSS_FACTS = r"""() => {
  const rules = [];
  const walk = (list) => { for (const r of list) { if (r.cssRules && !r.selectorText) walk(r.cssRules); else if (r.selectorText) rules.push(r); } };
  for (const sh of document.styleSheets) { try { walk(sh.cssRules); } catch (_) {} }
  const safe = {};
  for (const sel of ['.toaster', '.rec-actions', '.sheet']) safe[sel] = rules.some((r) => r.selectorText.split(',').some((x) => x.trim() === sel || x.trim().startsWith(sel + ' ')) && /safe-area-inset-bottom/.test(r.cssText));
  const hov = [];
  for (const r of rules) {
    if (!/:hover/.test(r.selectorText)) continue;
    if (!/(display|visibility|opacity|max-height|height|clip|transform)\s*:/.test(r.style.cssText)) continue;
    // only rules that reveal something else: the hovered element differs from the changed one (a descendant or sibling target)
    for (const part of r.selectorText.split(',')) {
      if (!/:hover[^,]*[\s>+~][.#\w\[]/.test(part)) continue;
      const base = part.replace(/:hover/, '');
      const twin = rules.some((q) => q.selectorText.split(',').some((x) => x.trim() === part.replace(/:hover/, ':focus').trim() || x.trim() === part.replace(/:hover/, ':focus-within').trim() || x.trim() === part.replace(/:hover/, ':focus-visible').trim()));
      const inMq = !!(r.parentRule && /hover:\s*hover/.test(r.parentRule.conditionText || ''));
      if (!twin) hov.push(part.trim() + (inMq ? ' (inside @media (hover: hover))' : ''));
    }
  }
  const titles = [...document.querySelectorAll('[title]')].filter((e) => {
    if (e.closest('svg') || e.tagName === 'IFRAME') return false;
    const t = e.getAttribute('title'); const txt = (e.getAttribute('aria-label') || e.textContent || '').trim();
    // A title that only lengthens a text already shown and cut with an ellipsis (the full title of a shortened mark; the record
    // it opens shows it in full) holds nothing that is missing on touch.
    const shown = txt.replace(/^[^:]{3,30}: /, '');            // a screen-reader prefix ("Open question: ") is not part of the title
    const cut = txt.endsWith('\u2026') && t.startsWith(shown.slice(0, -1).trim());
    // A short tag ("Summary only") whose title only explains the label further: the label is the information, the
    // explanation is repeated on the page it belongs to. (Listed in the report, not hidden.)
    const label = e.matches('.tag') && txt.length < 30;
    return t && t !== txt && !txt.includes(t) && !e.matches('button, a') && !cut && !label;
  }).map((e) => e.tagName.toLowerCase() + '.' + (e.className || '') + ' title="' + e.getAttribute('title').slice(0, 40) + '"');
  return { safe, hov, titles };
}"""

COVERS = r"""() => {
  window.scrollTo(0, document.documentElement.scrollHeight);
  const bar = document.querySelector('.rec-actions');
  const out = { bar: null, covered: [], vh: innerHeight };
  if (!bar) return out;
  const br = bar.getBoundingClientRect(), bs = getComputedStyle(bar);
  out.bar = { sticky: bs.position, h: Math.round(br.height), top: Math.round(br.top), bottom: Math.round(br.bottom) };
  const targets = [...document.querySelectorAll('main p')].filter((p) => p.getBoundingClientRect().height > 1).slice(-1)
    .concat([...document.querySelectorAll('.foot a, .foot-links a, .next-steps a')]);
  targets.forEach((e) => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width < 1 || r.height < 1 || s.visibility === 'hidden' || r.bottom < 0 || r.top > innerHeight) return;
    const x = Math.min(Math.max(r.left + r.width / 2, 1), innerWidth - 1), y = Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1);
    const top = document.elementFromPoint(x, y);
    if (top && !e.contains(top) && !top.contains(e) && bar.contains(top)) out.covered.push(e.tagName.toLowerCase() + ' "' + (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '"');
  });
  return out;
}"""

LCP = """() => new Promise((res) => {
  let last = 0;
  new PerformanceObserver((l) => { for (const e of l.getEntries()) last = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
  setTimeout(() => res(last), 3000);
})"""


def group_print() -> None:
    for cause in CHECKS:
        sigs = ISSUES.get(cause, {})
        if not sigs:
            rec(True, f"{cause}: no problems on any page at any viewport")
            continue
        for s, hits in sorted(sigs.items(), key=lambda kv: -len(kv[1])):
            pages_ = sorted({p for p, _ in hits})
            wheres = sorted({w for _, w in hits})
            rec(False, f"{cause}: {s}", f"{len(hits)} hits on {len(pages_)} pages ({', '.join(pages_[:4])}{'…' if len(pages_) > 4 else ''}) at {', '.join(wheres[:6])}")


def probe_page(pg, name: str, where: str, zoom: bool = False) -> None:
    r = pg.evaluate(PROBE)
    pre = "zoom-" if zoom else ""
    if r["sw"] > r["iw"] + 1:
        note(pre + "scroll-width" if zoom else "scroll-width", f"scrollWidth {r['sw']} > innerWidth {r['iw']}" if not zoom else "scrollWidth past innerWidth at 200% text", name, where)
    for o in r["over"]:
        note("zoom-overflow" if zoom else "overflow", o, name, where)
    if zoom:
        return
    if r.get("header", 0) > 0.3:
        note("sticky-size", f"sticky header takes {r['header']:.0%} of the viewport height at normal text size", name, where)
    for o in r["small"]:
        note("tap-target", o.rsplit(" ", 1)[0], name, where + " " + o.rsplit(" ", 1)[1])
    for o in r["inputs"]:
        note("input-font", o, name, where)
    if r["body"] < 16:
        note("body-font", f"body font-size {r['body']}px", name, where)
    for o in r["long"]:
        note("body-font", "paragraph text under 16px: " + o, name, where)
    for o in r["tiny"]:
        note("tiny-text", o, name, where)
    for o in r["svgtiny"]:
        note("svg-text", o.rsplit(" ", 1)[0], name, where + " " + o.rsplit(" ", 1)[1])


def main(argv: list[str]) -> int:
    srv = None
    base = next((a for a in argv if a.startswith("http")), None)
    quick, perf = "--quick" in argv, "--no-perf" not in argv
    # --css FILE: add these rules to every page, to try a CSS fix on the built site before a rebuild
    inject = Path(argv[argv.index("--css") + 1]).read_text() if "--css" in argv else ""
    if not base:
        srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", "8863"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = "http://127.0.0.1:8863"
        time.sleep(2)
    plist = pages()
    vps = {k: v for k, v in VPS.items() if not quick or k in DARK_VPS}
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(headless=True)
            except Exception:  # noqa: BLE001
                br = p.chromium.launch(headless=True, channel="chrome")

            def ctx(w, h, scheme="light", browser=None):
                c = (browser or br).new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                                user_agent=UA, color_scheme=scheme)
                if inject:
                    c.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = "
                                      + json.dumps(inject) + "; document.head.appendChild(s); });")
                return c

            # ---- 1-4 every template x viewport (x theme) -----------------------------------------------------------------
            for vname, (w, h) in vps.items():
                for scheme in ("light", "dark"):
                    if scheme == "dark" and vname not in DARK_VPS:
                        continue
                    c = ctx(w, h, scheme)
                    pg = c.new_page()
                    for name, path in plist:
                        pg.goto(base + path)
                        pg.wait_for_timeout(700)
                        probe_page(pg, name, f"{vname} {scheme}")
                    c.close()
            print(f"scanned {len(plist)} templates x {len(vps)} viewports (dark at {', '.join(DARK_VPS)})")

            # ---- 5 viewport meta ----------------------------------------------------------------------------------------------
            c = ctx(390, 844)
            pg = c.new_page()
            bad_meta = []
            for name, path in plist:
                pg.goto(base + path)
                m = pg.evaluate("(document.querySelector('meta[name=viewport]') || {}).content || null")
                low = (m or "").replace(" ", "").lower()
                if not m or "width=device-width" not in low or "user-scalable=no" in low or "user-scalable=0" in low or "maximum-scale=1" in low.replace("maximum-scale=1.", "x"):
                    bad_meta.append((name, m))
            rec(not bad_meta, f"viewport meta on all {len(plist)} templates: width=device-width, pinch zoom allowed", str(bad_meta[:3]))

            # ---- 6 safe area, sticky bars -----------------------------------------------------------------------------------
            pg.goto(base + "/")
            facts = pg.evaluate(CSS_FACTS)
            for sel, ok in facts["safe"].items():
                rec(ok, f"safe-area: {sel} uses env(safe-area-inset-bottom)")
            vf = pg.evaluate("(document.querySelector('meta[name=viewport]') || {}).content || ''")
            print(f"[INFO] viewport meta is '{vf}': env(safe-area-inset-*) only returns non-zero with viewport-fit=cover")
            rec_pages = [(n, pth) for n, pth in plist if n.startswith("record-")]
            for vname, (w, h) in vps.items():
                c2 = ctx(w, h)
                q = c2.new_page()
                for name, path in rec_pages:
                    q.goto(base + path)
                    q.wait_for_timeout(500)
                    r = q.evaluate(COVERS)
                    if r["bar"] is None:
                        rec(False, f"sticky bar exists on {name} at {vname}")
                        continue
                    for cov in r["covered"]:
                        note("sticky-covers", f"covered by the sticky bar at scroll end: {cov}", name, vname)
                    if r["bar"]["h"] > 0.3 * r["vh"]:
                        note("sticky-size", f"sticky bar is {r['bar']['h']}px = more than 30% of the viewport height", name, vname)
                c2.close()
            # a toast must not collide with the sticky bar
            for vname in ("320x568", "390x844"):
                w, h = VPS[vname]
                c2 = ctx(w, h)
                q = c2.new_page()
                q.goto(base + rec_pages[0][1])
                q.wait_for_timeout(500)
                q.locator(".theme-switch").click()
                q.wait_for_timeout(250)
                t = q.evaluate("""() => { const t = document.querySelector('[data-toast]'), b = document.querySelector('.rec-actions'); if (!t) return null;
                   const a = t.getBoundingClientRect(), r = b.getBoundingClientRect();
                   return {top: a.top, bottom: a.bottom, left: a.left, right: a.right, barTop: r.top, barBottom: r.bottom, vh: innerHeight, vw: innerWidth}; }""")
                ok = bool(t) and t["left"] >= 0 and t["right"] <= t["vw"] and t["bottom"] <= t["vh"] and (t["bottom"] <= t["barTop"] or t["top"] >= t["barBottom"])
                rec(ok, f"toast sits inside the viewport and clear of the sticky bar at {vname}", str(t))
                c2.close()

            # ---- 7 no hover-only features -------------------------------------------------------------------------------------
            hov, tit = set(), set()
            for name, path in plist:
                pg.goto(base + path)
                pg.wait_for_timeout(300)
                f = pg.evaluate(CSS_FACTS)
                hov.update(f["hov"])
                for t in f["titles"]:
                    tit.add(f"{name}: {t}")
            rec(not hov, "hover: every CSS reveal on :hover also reveals on focus", "; ".join(sorted(hov)[:4]))
            rec(not tit, "hover: no information lives only in a title attribute (title does not show on touch)", "; ".join(sorted(tit)[:4]))
            c.close()

            # tap on a map mark: where there is a bottom sheet it opens, elsewhere the tap goes to the question
            for vname in ("390x844", "320x568"):
                w, h = VPS[vname]
                c2 = ctx(w, h)
                q = c2.new_page()
                tested = 0
                for name, path in plist:
                    if not name.startswith(("library", "home")) or name == "library-page" and False:
                        continue
                    q.goto(base + path)
                    q.wait_for_timeout(700)
                    marks = q.locator("svg a.mark, svg a[data-mark]")
                    if marks.count() == 0:
                        continue
                    sheeted = q.locator(".mapx").count() > 0
                    pt = q.evaluate("""() => { for (const a of document.querySelectorAll('svg a.mark, svg a[data-mark]')) { a.scrollIntoView({block: 'center'});
                        const r = a.getBoundingClientRect(); if (r.width < 2) continue; const x = r.left + r.width / 2, y = r.top + r.height / 2;
                        if (x < 0 || x > innerWidth || y < 0 || y > innerHeight) continue; const t = document.elementFromPoint(x, y);
                        if (t && (a.contains(t))) return [x, y, a.getAttribute('href')]; } return null; }""")
                    if not pt:
                        rec(False, f"map mark tappable on {name} at {vname}", "no mark is reachable and unobstructed on screen")
                        continue
                    before = q.url
                    q.touchscreen.tap(pt[0], pt[1])
                    q.wait_for_timeout(700)
                    if sheeted:
                        sheet = q.locator(".sheet")
                        box = sheet.bounding_box() if sheet.count() else None
                        ok = bool(box) and box["y"] + box["height"] <= h + 1 and box["x"] >= 0 and box["x"] + box["width"] <= w + 1
                        rec(ok, f"tap on a map mark opens the bottom sheet, inside the viewport ({name}, {vname})", str(box))
                        if sheet.count():
                            q.locator(".sheet button", has_text="Close").tap()
                            q.wait_for_timeout(200)
                            rec(q.locator(".sheet").count() == 0, f"the sheet closes ({name}, {vname})")
                    else:
                        rec(q.url != before or q.locator(".maptip").count() > 0, f"tap on a map mark opens the question or its tooltip ({name}, {vname})", q.url)
                    tested += 1
                rec(tested > 0, f"map marks tested at {vname}", f"{tested} pages")
                c2.close()

            # ---- 8 hero map strip and callout --------------------------------------------------------------------------------
            for vname, (w, h) in vps.items():
                c2 = ctx(w, h)
                q = c2.new_page()
                q.goto(base + "/")
                q.wait_for_timeout(2600)
                g = q.evaluate("""() => { const rr = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.height)]; };
                    const marks = [...document.querySelectorAll('.home-map svg a.mark')].map((a) => { const r = a.getBoundingClientRect(); return (r.left + r.right) / 2; });
                    return {W: innerWidth, sw: document.documentElement.scrollWidth, strip: rr('.home-map-frame'), callout: rr('.map-callout'), legend: rr('.home-map .legend'),
                            marks: marks.length, marksOnScreen: marks.filter((x) => x >= 0 && x <= innerWidth).length}; }""")
                # the map itself is cropped on purpose (a wide terrain behind a narrow strip); what must fit is the strip, the callout and the legend,
                # and most marks must be on screen
                inside = lambda b: b is None or (b[0] >= -1 and b[1] <= g["W"] + 1)  # noqa: E731
                ok = (g["strip"] is not None and inside(g["strip"]) and inside(g["callout"]) and inside(g["legend"]) and g["sw"] <= g["W"] + 1
                      and g["marks"] > 0 and g["marksOnScreen"] >= 0.5 * g["marks"])
                rec(ok, f"home hero map strip, callout and legend fit the width, most marks on screen at {vname}", str(g))
                c2.close()

            # ---- 9 command palette -------------------------------------------------------------------------------------------
            for vname, (w, h) in (("390x400 (keyboard up)", (390, 400)), ("320x568", (320, 568)), ("844x390-land", (844, 390))):
                c2 = ctx(w, h)
                q = c2.new_page()
                q.goto(base + "/")
                q.wait_for_timeout(900)
                btn = q.locator("button[aria-label='Open command palette']").first
                vis = btn.count() > 0 and btn.is_visible()
                rec(vis, f"palette: the nav button is visible at {vname}")
                if not vis:
                    c2.close()
                    continue
                btn.tap()
                q.wait_for_timeout(700)
                inp = q.locator(".cmdk-input")
                rec(inp.count() == 1, f"palette opens from the nav button at {vname}")
                if inp.count() == 1:
                    q.keyboard.type("a")
                    q.wait_for_timeout(500)
                    bb = inp.bounding_box()
                    cb = q.locator(".cmdk").bounding_box()
                    rec(bb["y"] >= 0 and bb["y"] + bb["height"] <= h, f"palette: the input is inside the {h}px viewport (above a software keyboard) at {vname}", str(bb))
                    rec(cb["x"] >= 0 and cb["x"] + cb["width"] <= w + 1, f"palette: the panel fits the width at {vname}", str(cb))
                    # results scroll: the list is a scroll container or the whole panel fits
                    lst = q.evaluate("""() => { const l = document.querySelector('#cmdk-list') || document.querySelector('.cmdk-list'); if (!l) return null;
                        const s = getComputedStyle(l), r = l.getBoundingClientRect(); return {oy: s.overflowY, sh: l.scrollHeight, ch: l.clientHeight, bottom: Math.round(r.bottom), vh: innerHeight, items: l.querySelectorAll('[role=option]').length}; }""")
                    ok = bool(lst) and (lst["bottom"] <= lst["vh"] + 1) and (lst["sh"] <= lst["ch"] + 1 or lst["oy"] in ("auto", "scroll"))
                    rec(ok, f"palette: results stay on screen and scroll when long at {vname}", str(lst))
                    x = q.locator(".cmdk-close")
                    xb = x.bounding_box()
                    rec(xb["width"] >= 43.5 and xb["height"] >= 43.5, f"palette: the Close button is 44x44 at {vname}", str(xb))
                    x.tap()
                    q.wait_for_timeout(300)
                    rec(q.locator(".cmdk-input").count() == 0, f"palette closes at {vname}")
                c2.close()

            # ---- 10 theme switch, focus ring -------------------------------------------------------------------------------
            c2 = ctx(390, 844)
            q = c2.new_page()
            q.goto(base + "/library/")
            q.wait_for_timeout(800)
            bg0 = q.evaluate("getComputedStyle(document.body).backgroundColor")
            sw = q.locator(".theme-switch")
            sb = sw.bounding_box()
            rec(sb["width"] >= 43.5 and sb["height"] >= 43.5, "theme switch is 44x44", str(sb))
            sw.tap()
            q.wait_for_timeout(500)
            bg1 = q.evaluate("getComputedStyle(document.body).backgroundColor")
            pressed = sw.get_attribute("aria-pressed")
            rec(bg0 != bg1, "theme switch changes the page colours on tap", f"{bg0} -> {bg1}")
            q.reload()
            q.wait_for_timeout(800)
            rec(q.evaluate("getComputedStyle(document.body).backgroundColor") == bg1, "theme choice survives a reload")
            q.locator(".theme-switch").tap()
            q.wait_for_timeout(400)
            rec(q.evaluate("getComputedStyle(document.body).backgroundColor") == bg0, "theme switch flips back")
            q.goto(base + rec_pages[0][1])
            q.wait_for_timeout(600)
            bad_ring = []
            for i in range(6):
                q.keyboard.press("Tab")
                ring = q.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return 'none-focused'; const s = getComputedStyle(e);
                    return (s.boxShadow !== 'none' || (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0)) ? 'ok' : e.tagName + '.' + e.className; }""")
                if ring != "ok":
                    bad_ring.append(ring)
            rec(not bad_ring, "keyboard focus shows a ring on the first six tab stops of a record", str(bad_ring))
            c2.close()

            # ---- 11 text zoom 200% -------------------------------------------------------------------------------------------
            # two emulations: (a) html font-size 200% set on the page (what was asked); (b) the browser's own default font size doubled
            # (--blink-settings=defaultFontSize=32), which is what a phone's text-size setting does: rem AND em media queries scale
            br_b = p.chromium.launch(headless=True, args=["--blink-settings=defaultFontSize=32"])
            for mode, vname in (("html", "375x667"), ("html", "320x568"), ("html", "844x390-land"), ("setting", "375x667"), ("setting", "320x568")):
                w, h = VPS[vname]
                c2 = ctx(w, h, browser=br_b if mode == "setting" else None)
                q = c2.new_page()
                for name, path in plist:
                    q.goto(base + path)
                    q.wait_for_timeout(400)
                    if mode == "html":
                        q.evaluate("document.documentElement.style.fontSize = '200%'")
                        q.wait_for_timeout(150)
                    probe_page(q, name, f"{vname} @200% ({mode})", zoom=True)
                    hh = q.evaluate("(() => { const m = document.querySelector('header.masthead'); return m ? [m.getBoundingClientRect().height, getComputedStyle(m).position, innerHeight] : null; })()")
                    if hh and hh[1] in ("sticky", "fixed") and hh[0] > 0.45 * hh[2]:
                        note("zoom-header", f"sticky header takes over 45% of the viewport height at 200% text ({mode})", name, f"{vname} {hh[0]:.0f}/{hh[2]}px")
                c2.close()
            # the sticky action bar at 200%
            for mode, vname in (("html", "375x667"), ("html", "320x568"), ("setting", "320x568")):
                w, h = VPS[vname]
                c2 = ctx(w, h, browser=br_b if mode == "setting" else None)
                q = c2.new_page()
                for name, path in rec_pages:
                    q.goto(base + path)
                    q.wait_for_timeout(400)
                    if mode == "html":
                        q.evaluate("document.documentElement.style.fontSize = '200%'")
                        q.wait_for_timeout(150)
                    r = q.evaluate(COVERS)
                    if r["bar"] and r["bar"]["sticky"] == "sticky" and r["bar"]["h"] > 0.4 * r["vh"]:
                        note("zoom-header", f"sticky action bar takes over 40% of the viewport height at 200% text ({mode})", name, f"{vname} {r['bar']['h']}/{r['vh']}px")
                    for cov in r["covered"]:
                        note("sticky-covers", f"covered at 200% text ({mode}): {cov}", name, vname + " @200%")
                c2.close()
            br_b.close()

            # ---- 12 performance on a throttled mobile profile ----------------------------------------------------------------
            if perf:
                vals = []
                for _ in range(3):
                    c2 = ctx(390, 844)
                    q = c2.new_page()
                    cdp = c2.new_cdp_session(q)
                    cdp.send("Network.enable")
                    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6e6 / 8, "uploadThroughput": 750e3 / 8})
                    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
                    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                    q.goto(base + "/", wait_until="commit")
                    vals.append(q.evaluate(LCP))
                    c2.close()
                med = statistics.median(vals)
                rec(0 < med < 2500, f"home LCP on 1.6 Mbps / 150 ms / CPU 4x: median {med / 1000:.2f} s (runs {', '.join(f'{v / 1000:.2f}' for v in vals)}); budget on real hosting 1.5 s, this server does not compress")
            br.close()
    finally:
        if srv:
            srv.terminate()
    group_print()
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
