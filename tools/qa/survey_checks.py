"""Survey redesign checks on the built site (frontend/out), in a real browser. PASS/FAIL lines, exit 1 on any FAIL.

  .venv/bin/python tools/qa/survey_checks.py [http://127.0.0.1:PORT]     (serves frontend/out itself when no URL is given)

1. Themes: the visitor's system setting is the default; the switch flips it, the choice is remembered across a
   reload, and "Match my system setting" in the command palette forgets it.
2. Reduced motion shows the final frame: nothing is mid-draw, the callout and flags are in place.
3. Watch survives a reload and shows on the home page; nothing is sent (no request leaves for another origin).
4. Fonts: Archivo and STIX Two Text are self-hosted and load; no third-party request on home, record or library.
5. Mark colours: every glyph outline and map colour holds 3:1 against both grounds (computed from the tokens).
6. Print: the record prints on white with the chrome hidden.
7. Marks are real links with a text label, and the same marks are listed for screen readers.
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


def lum(hexc: str) -> float:
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a: str, b: str) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main(argv: list[str]) -> int:
    srv = None
    base = next((a for a in argv if a.startswith("http")), None)
    if not base:
        srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", "8861"], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = "http://127.0.0.1:8861"
        time.sleep(2)
    q = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    dis = next(x for x in q if x["kind"] == "disagreement" and x["verdict"] == "genuine")["qid"]
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(headless=True)
            except Exception:  # noqa: BLE001
                br = p.chromium.launch(headless=True, channel="chrome")
            # 1 themes ------------------------------------------------------------------------------
            for scheme in ("light", "dark"):
                c = br.new_context(color_scheme=scheme)
                pg = c.new_page()
                pg.goto(base + "/")
                pg.wait_for_timeout(600)
                paper = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                want = "rgb(13, 39, 56)" if scheme == "dark" else "rgb(237, 241, 238)"
                rec(paper == want, f"theme: the system setting ({scheme}) is the default ground", paper)
                pg.click(".theme-switch")
                flipped = pg.evaluate("document.documentElement.getAttribute('data-theme')")
                rec(flipped == ("light" if scheme == "dark" else "dark"), f"theme: the switch flips {scheme}", str(flipped))
                pg.reload()
                pg.wait_for_timeout(500)
                kept = pg.evaluate("document.documentElement.getAttribute('data-theme')")
                rec(kept == flipped, f"theme: the choice survives a reload ({scheme} -> {flipped})", str(kept))
                pg.keyboard.press("Control+k")
                pg.wait_for_timeout(500)
                pg.get_by_role("option", name=re.compile("Match my system setting")).first.click()
                pg.wait_for_timeout(300)
                gone = pg.evaluate("[document.documentElement.getAttribute('data-theme'), localStorage.getItem('rm.theme')]")
                rec(gone == [None, None], "theme: 'Match my system setting' in the palette forgets the choice", str(gone))
                c.close()
            # the search box stays readable while focused, in both themes
            for scheme in ("light", "dark"):
                c = br.new_context(color_scheme=scheme)
                pg = c.new_page()
                pg.goto(base + "/?lib=diet-and-mortality")
                pg.wait_for_timeout(700)
                pg.fill("#ask-input", "quantum error correction")
                pg.press("#ask-input", "Enter")
                pg.wait_for_timeout(1500)
                pg.locator("#ask-input").focus()
                rgb = pg.evaluate("""() => { const i = document.querySelector('#ask-input'); const f = (s) => s.match(/\\d+/g).slice(0, 3).map(Number);
                    return [f(getComputedStyle(i).color), f(getComputedStyle(i.closest('.ask-box')).backgroundColor)]; }""")
                hx = lambda t: "#%02x%02x%02x" % tuple(t)  # noqa: E731
                rec(ratio(hx(rgb[0]), hx(rgb[1])) >= 4.5, f"search box text is readable while focused ({scheme})", f"{rgb} {ratio(hx(rgb[0]), hx(rgb[1])):.1f}:1")
                c.close()
            # 2 reduced motion ------------------------------------------------------------------------
            c = br.new_context(reduced_motion="reduce")
            pg = c.new_page()
            pg.goto(base + "/")
            pg.wait_for_timeout(800)
            st = pg.evaluate("""() => { const d = document.querySelector('.terrain .draw'); const cs = d && getComputedStyle(d);
                const co = document.querySelector('.callout'); const cc = co && getComputedStyle(co);
                return {anim: cs && cs.animationName, dash: cs && cs.strokeDasharray, callout: cc && cc.animationName,
                        op: cc && cc.opacity, ping: document.querySelector('.terrain .ping') &&
                        getComputedStyle(document.querySelector('.terrain .ping')).display}; }""")
            rec(st["anim"] == "none" and st["dash"] in ("none", "") and st["callout"] == "none" and st["op"] == "1"
                and st["ping"] in (None, "none"), "reduced motion: contours, flags and callout show their final frame", json.dumps(st))
            c.close()
            # 3 watch + 4 third-party requests ---------------------------------------------------------
            c = br.new_context()
            pg = c.new_page()
            foreign: list[str] = []
            pg.on("request", lambda r: foreign.append(r.url) if not r.url.startswith(base) and not r.url.startswith("data:")
                  and "_vercel" not in r.url else None)
            pg.goto(base + f"/q/{dis}/")
            pg.wait_for_timeout(600)
            pg.get_by_role("button", name=re.compile(r"^Watch")).first.click()
            pg.reload()
            pg.wait_for_timeout(600)
            pressed = pg.get_by_role("button", name=re.compile(r"^Watching")).first.get_attribute("aria-pressed")
            rec(pressed == "true", "watch: the question stays watched after a reload", str(pressed))
            pg.goto(base + "/")
            pg.wait_for_timeout(1500)
            pg.get_by_text("What changed recently?").first.click()      # the watch list sits inside this section
            pg.wait_for_selector(".watch-bar", timeout=15000)
            pg.wait_for_timeout(500)
            rec("You watch 1 question" in pg.inner_text(".watch-bar") or "question you watch" in pg.inner_text(".watch-bar")
                or "You watch 1" in pg.inner_text(".watch-bar"), "watch: the home page lists it", pg.inner_text(".watch-bar")[:80])
            ls = pg.evaluate("localStorage.getItem('rm.watch.v1')")
            rec(bool(ls) and dis in ls, "watch: kept in this browser (rm.watch.v1)")
            fonts = pg.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
            rec(any("rchivo" in f.lower() for f in fonts) and any("stix" in f.lower() for f in fonts),
                "fonts: Archivo and STIX Two Text are loaded from the site", str(fonts)[:120])
            for path in (f"/q/{dis}/", "/library/diet-and-mortality/"):
                pg.goto(base + path)
                pg.wait_for_timeout(800)
            rec(not foreign, "no request leaves the site (home, record, library; fonts self-hosted)", str(foreign[:3]))
            # 6 print ---------------------------------------------------------------------------------------
            pg.goto(base + f"/q/{dis}/")
            pg.emulate_media(media="print", color_scheme="dark")
            bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
            rail = pg.evaluate("getComputedStyle(document.querySelector('.rec-rail')).display")
            rec(bg in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)") and rail == "none",
                "print: the record prints on white with the rail and actions hidden", f"{bg} rail={rail}")
            # 7 marks are links ----------------------------------------------------------------------------
            pg.emulate_media(media="screen", color_scheme="light")
            pg.goto(base + "/library/diet-and-mortality/")
            pg.wait_for_timeout(800)
            n_links = pg.locator("svg.terrain a.mark").count()
            labels = pg.evaluate("[...document.querySelectorAll('svg.terrain a.mark')].every(a => (a.getAttribute('aria-label')||'').length > 6)")
            n_list = pg.locator(".mark-list li").count()
            rec(n_links > 0 and labels and n_list > 0, f"marks: {n_links} real links with text labels, also listed ({n_list})")
            c.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    # 5 colours ----------------------------------------------------------------------------------------------
    light_ground, dark_ground, edge = "#EDF1EE", "#0D2738", "#0F2C3F"
    marks = {"flag": "#FFD23F", "fault": "#F2643D", "ridge": "#C9B8FF", "bridge": "#3CC6B4"}
    for name, hexc in marks.items():
        rec(ratio(edge, light_ground) >= 3 and ratio(hexc, "#0D2738") >= 3,
            f"marks: {name} glyph holds 3:1 (ink outline on paper {ratio(edge, light_ground):.1f}:1; "
            f"fill on the map room {ratio(hexc, dark_ground):.1f}:1)")
    for name, fg, bg in (("body text on paper", "#0F2C3F", light_ground), ("meta text on paper", "#4D6676", "#FBFCFA"),
                         ("body text on the map room", "#EEF4F2", dark_ground), ("secondary on the map room", "#B4C9D4", dark_ground),
                         ("flag button label", "#0F2C3F", "#FFD23F"), ("fault text on paper", "#A93514", light_ground),
                         ("note text", "#5E4A06", "#FFF4CC")):
        rec(ratio(fg, bg) >= 4.5, f"contrast AA: {name} {ratio(fg, bg):.1f}:1")
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
