"""Every width from 320 to 1600 px, in 20 px steps: nothing scrolls sideways and the header never loses a control.

  .venv/bin/python tools/qa/width_checks.py http://127.0.0.1:PORT [--page /papers/ ...]

One page per type is loaded once and then resized, so the whole run takes about a minute. At every width it fails if
  - the document is wider than the window (html and body clip sideways overflow, so their scrollWidth is read, not the
    scroll bar);
  - a header control is outside the window, is squeezed below what it holds, or lies on top of another one.
A Windows browser is used on the home page as well: its search hint says "Ctrl", which is wider than the Command sign.
PASS/FAIL lines, exit 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import sys

from playwright.sync_api import sync_playwright

WIDTHS = range(320, 1601, 20)
PAGES = ["/", "/overview/", "/library/diet-and-mortality/", "/questions/", "/q/QGESHM3J/", "/papers/", "/explore/", "/accuracy/"]
WINDOWS = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36")

JS = r"""() => {
  const W = document.documentElement.clientWidth, out = [];
  const wide = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  if (wide > W + 1) out.push(`the page is ${wide} px wide`);
  const head = document.querySelector('.masthead-in');
  if (!head) return ['no header'];
  const items = [...head.querySelectorAll('a, button')].filter((e) => e.getClientRects().length)
    .map((e) => ({ n: (e.className && String(e.className).split(' ')[0]) || e.textContent.trim().slice(0, 20), r: e.getBoundingClientRect(), e }));
  for (const { n, r, e } of items) {
    if (r.left < -0.5 || r.right > W + 0.5) out.push(`${n} is outside the window (${Math.round(r.left)} to ${Math.round(r.right)})`);
    // what it holds, as drawn (a pseudo-element that only widens the tap area does not count)
    const held = [...e.querySelectorAll('*')].concat(e).filter((x) => x.getClientRects().length && [...x.childNodes].some((t) => t.nodeType === 3 && t.data.trim()))
      .filter((x) => getComputedStyle(x).position !== 'absolute')
      .map((x) => { const g = document.createRange(); g.selectNodeContents(x); return g.getBoundingClientRect(); }).filter((b) => b.width);
    if (held.some((b) => b.left < r.left - 1 || b.right > r.right + 1)) out.push(`${n} is squeezed`);
  }
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const a = items[i].r, b = items[j].r;
    if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1)
      out.push(`${items[i].n} overlaps ${items[j].n}`);
  }
  if (!items.some((x) => x.n === 'theme-switch')) out.push('no theme button');
  return out;
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--page", action="append")
    a = ap.parse_args()
    base, failed = a.base.rstrip("/"), 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for agent, name, pages in ((None, "", a.page or PAGES), (WINDOWS, " (Windows)", ["/"] if not a.page else [])):
            ctx = b.new_context(viewport={"width": WIDTHS[0], "height": 900}, **({"user_agent": agent} if agent else {}))
            pg = ctx.new_page()
            for url in pages:
                pg.goto(base + url, wait_until="load")
                pg.wait_for_function("document.documentElement.hasAttribute('data-js')")
                pg.wait_for_timeout(600)
                bad: dict[str, list[int]] = {}
                for w in WIDTHS:
                    pg.set_viewport_size({"width": w, "height": 900})
                    pg.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                    for msg in pg.evaluate(JS):
                        bad.setdefault(msg.split(" (")[0], []).append(w)
                failed += bool(bad)
                print(f"[{'FAIL' if bad else 'PASS'}] {url}{name}: {len(WIDTHS)} widths, {WIDTHS[0]} to {WIDTHS[-1]} px")
                for msg, ws in bad.items():
                    print(f"    {msg}: at {ws[0]}" + (f" to {ws[-1]} px ({len(ws)} widths)" if len(ws) > 1 else " px"))
            ctx.close()
        b.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
