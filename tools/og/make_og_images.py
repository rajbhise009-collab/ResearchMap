"""Share images (1200x630) and app icons, rendered from the design tokens
and each library's real stats. Free; offline; uses system Chrome via
Playwright (outside frontend/).

  .venv/bin/python tools/og/make_og_images.py

Writes frontend/public/og/<slug>.png and og/default.png (each must be
< 150 KB), plus apple-touch-icon.png (180), icon-192.png, icon-512.png
rendered from frontend/public/favicon.svg. Colours are read from
frontend/app/globals.css (the light theme's tokens), type is the site's own
(Newsreader, Inter, JetBrains Mono from frontend/app/fonts); numbers from
frontend/public/data/site-facts.json; the name from site.config.json.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend"
OUT = FE / "public" / "og"
MAX_BYTES = 150_000
LEAD = "See where the research disagrees, and why."     # the home page's own lead (frontend/app/page.tsx)
SMALLEST_TITLE = 24                                      # px; still readable when a feed shows the card at half size


def drawn_by() -> str:
    """Changes when this file does, so a new wording or layout is redrawn by the next regeneration."""
    return hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:16]


def fit_title(pg) -> int:
    """Make the title smaller until the whole card fits: a title is never cut. Returns the size used; raises if even
    the smallest size does not fit, so a card with hidden words is never written."""
    size = pg.evaluate("""min => {
        const box = document.querySelector('.txt'), t = document.querySelector('.title');
        const over = () => box.scrollHeight > box.clientHeight || t.scrollWidth > t.clientWidth;
        let s = parseFloat(getComputedStyle(t).fontSize);
        while (over() && s > min) { s -= 1; t.style.fontSize = s + 'px'; }
        return over() ? 0 : s; }""", SMALLEST_TITLE)
    if not size:
        raise ValueError(f"title does not fit at {SMALLEST_TITLE}px: {pg.inner_text('.title')!r}")
    return int(size)


def shrink(path: Path) -> None:
    """Save the card with 256 colours. The same card is about a third bigger when drawn on Linux (the weekly run) than on
    a Mac, which put library cards over MAX_BYTES and stopped the run; with a palette both are well under it. This
    method keeps the rare colours (the mark's orange dot): no pixel moves by more than a few steps in 255."""
    from PIL import Image
    with Image.open(path) as im:
        small = im.convert("RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE, kmeans=3, dither=Image.Dither.NONE)
    small.save(path, optimize=True)


def tokens() -> dict:
    css = (FE / "app" / "globals.css").read_text()
    root = css[css.index(":root"):]
    root = root[:root.index("}")]
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{3,8})", root))


SITE_FONTS = FE / "app" / "fonts"   # the site's own type, embedded so a card never depends on the machine's fonts


def _b64(p: Path) -> str:
    import base64
    return base64.b64encode(p.read_bytes()).decode()


def font_css() -> str:
    """Newsreader for the question, Inter for the interface words, JetBrains Mono for the address: the site's type."""
    return "".join(
        f"@font-face{{font-family:'RM {name}';font-weight:{w};font-style:normal;"
        f"src:url(data:font/woff2;base64,{_b64(SITE_FONTS / f)}) format('woff2');}}"
        for name, f, w in (("Newsreader", "Newsreader-latin-variable.woff2", "200 800"),
                           ("Inter", "Inter-latin-variable.woff2", "100 900"),
                           ("Mono", "JetBrainsMono-latin-variable.woff2", "100 800")))


def site_tokens() -> dict:
    """Every `--name: #hex` in globals.css, first (light-theme) value of each."""
    out: dict = {}
    for k, v in re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})", (FE / "app" / "globals.css").read_text()):
        out.setdefault(k, v)
    return out


# The site's light theme: a share card is always light, whatever theme the visitor uses.
_T = site_tokens()
PAPER, INK, STRONG, SOFT, MUTED, RULE, ACCENT = (_T["paper"], _T["ink"], _T["ink-strong"], _T["ink-soft"], _T["muted"],
                                                  _T["rule"], _T["accent"])
FLAG, FAULT, RIDGE, BRIDGE, CONTOUR = _T["flag"], _T["fault"], _T["ridge"], _T["bridge"], _T["contour"]
GLYPH = {
    "open": f"<circle cx='8' cy='8' r='5.2' fill='{FLAG}' stroke='{INK}' stroke-width='1.6'/>",
    "real": f"<path d='M8 2 14 8 8 14 2 8Z' fill='{FAULT}' stroke='{INK}' stroke-width='1.6' stroke-linejoin='round'/>",
    "set-aside": f"<path d='M8 2.4 13.6 8 8 13.6 2.4 8Z' fill='none' stroke='{INK}' stroke-width='1.6' stroke-linejoin='round'/>",
    "unchecked": f"<circle cx='8' cy='8' r='5.2' fill='none' stroke='{INK}' stroke-width='1.6' stroke-dasharray='2.2 2.2'/>",
    "limit": f"<path d='M8 2.2 14 13H2Z' fill='{RIDGE}' stroke='{INK}' stroke-width='1.6' stroke-linejoin='round'/>",
    "gone": f"<path d='M3 8h10' stroke='{INK}' stroke-width='2' stroke-linecap='round'/>",
}
ICON = (f"<svg width='40' height='40' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='#0D2738'/>"
        "<path d='M32 11.5c9.6-.4 19.8 6.3 20.7 16.6.9 10.4-6.2 20.9-17.4 22.3-11.4 1.4-21.6-5.9-22.5-16.5C11.9 23.2 21 12 32 11.5Z' "
        "fill='none' stroke='#EEF4F2' stroke-width='2.6' stroke-linejoin='round'/>"
        "<path d='M32.6 21.6c5.6-.5 10.9 3.2 11.5 8.9.6 6-3.5 11.1-9.4 11.7-6 .6-11.2-3.4-11.8-9.1-.5-5.4 3.3-10.9 9.7-11.5Z' "
        "fill='none' stroke='#EEF4F2' stroke-width='2.6' stroke-linejoin='round'/>"
        f"<circle cx='48.4' cy='17.4' r='4.6' fill='{FLAG}' stroke='#0D2738' stroke-width='1.6'/></svg>")


def terrain_svg(tr: dict | None, lit: list[list[int]] | None = None, kind: str = "open", status: str | None = None) -> str:
    """The library's terrain as a quiet backdrop with the record's own mark lit (a flag, two disagreement marks, a
    triangle). A disagreement is drawn by its status, never by its kind: real = filled diamonds joined by a solid
    line, set aside = hollow diamonds, not yet checked = two dashed circles joined by a dashed line."""
    if kind == "disagreement" and lit and status not in ("real", "set-aside", "unchecked"):
        raise ValueError(f"a disagreement needs its status (real, set-aside or unchecked), got {status!r}")
    if not tr:
        return ""
    x0, y0, x1, y1 = tr["bbox"]
    paths = "".join(f"<path d='{c['d']}' fill='none' stroke='{CONTOUR}' stroke-opacity='{0.22 + 0.06 * c['level']:.2f}' "
                    f"stroke-width='{0.8 + 0.12 * c['level']:.2f}'/>" for c in tr["contours"] if c["level"] % 2 == 0)
    dots = "".join(f"<circle cx='{x}' cy='{y}' r='1.9' fill='{MUTED}' fill-opacity='.55'/>" for _, x, y in tr["papers"])
    mark = ""
    for i, (mx, my) in enumerate(lit or []):
        if kind == "disagreement" and status == "unchecked":
            mark += (f"<circle cx='{mx}' cy='{my}' r='7' fill='{PAPER}' stroke='{INK}' stroke-width='1.8' stroke-dasharray='3 3' "
                     "data-shape='circle-dash'/>")
        elif kind == "disagreement" and status == "set-aside":
            mark += (f"<path d='M0 -7 7 0 0 7 -7 0Z' transform='translate({mx} {my})' fill='{PAPER}' stroke='{INK}' stroke-width='1.8' "
                     "data-shape='diamond-open'/>")
        elif kind == "disagreement":
            mark += (f"<path d='M0 -7 7 0 0 7 -7 0Z' transform='translate({mx} {my})' fill='{FAULT}' stroke='{INK}' stroke-width='1.8' "
                     "data-shape='diamond'/>")
        elif kind == "limit":
            mark += f"<path d='M0 -8 8 6 -8 6Z' transform='translate({mx} {my})' fill='{RIDGE}' stroke='{INK}' stroke-width='1.8'/>"
        else:
            mark += (f"<circle cx='{mx}' cy='{my}' r='15' fill='none' stroke='{FLAG}' stroke-width='3' stroke-opacity='.8'/>"
                     f"<circle cx='{mx}' cy='{my}' r='8' fill='{FLAG}' stroke='{INK}' stroke-width='2'/>")
    if kind == "disagreement" and len(lit or []) == 2:
        (ax, ay), (bx, by) = lit
        line = {"unchecked": f"stroke='{INK}' stroke-width='2' stroke-dasharray='5 5'",
                "set-aside": f"stroke='{MUTED}' stroke-width='2'"}.get(status or "", f"stroke='{FAULT}' stroke-width='3'")
        mark = f"<path d='M{ax} {ay}L{bx} {by}' fill='none' {line}/>" + mark
    return (f"<svg viewBox='{x0} {y0} {x1 - x0} {y1 - y0}' width='640' height='630' preserveAspectRatio='xMidYMid slice' "
            f"style='position:absolute;right:0;top:0'>{paths}{dots}{mark}</svg>")


def card(t: dict, site: str, eyebrow: str, title: str, lines: list[str], note: str | None,
         terrain: dict | None = None, lit: list[list[int]] | None = None, kind: str = "open",
         status: tuple[str, str] | None = None, url: str | None = None) -> str:
    """A 1200x630 share card in the site's look: the warm paper ground, Inter for the interface words, Newsreader for
    the question, JetBrains Mono for the address, the library's terrain with the record's mark lit, and the research
    preview line the site keeps visible. Always the light theme."""
    e = html.escape
    body = "".join(f"<div class='line'>{e(x)}</div>" for x in lines)
    foot = f"<div class='note'>{e(note)}</div>" if note else ""
    size = 58 if len(title) <= 70 else 48 if len(title) <= 110 else 41
    st = (f"<div class='status'><svg width='26' height='26' viewBox='0 0 16 16'>{GLYPH.get(status[0], GLYPH['open'])}</svg>"
          f"<span>{e(status[1])}</span></div>") if status else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{font_css()}
  html,body{{margin:0;width:1200px;height:630px;background:{PAPER};overflow:hidden}}
  .c{{position:relative;box-sizing:border-box;width:1200px;height:630px;padding:52px 64px 44px;display:flex;flex-direction:column}}
  .txt{{position:relative;z-index:2;width:{700 if terrain else 1000}px;display:flex;flex-direction:column;height:100%}}
  .site{{display:flex;align-items:center;gap:14px;font:600 30px 'RM Inter',Arial,sans-serif;letter-spacing:-0.01em;color:{STRONG}}}
  .pre{{margin-left:6px;font:500 17px 'RM Inter',Arial,sans-serif;color:{SOFT};border:1px solid {RULE};background:#fffdf7;
        border-radius:999px;padding:5px 12px}}
  .eyebrow{{margin-top:36px;font:500 21px 'RM Inter',Arial,sans-serif;color:{MUTED}}}
  .status{{display:flex;align-items:center;gap:10px;margin-top:14px;font:600 24px 'RM Inter',Arial,sans-serif;color:{INK}}}
  .title{{margin-top:16px;font:500 {size}px/1.14 'RM Newsreader',Georgia,serif;letter-spacing:-0.012em;color:{STRONG};
          text-wrap:balance}}
  .lines{{margin-top:22px}}
  .line{{font:400 23px/1.45 'RM Inter',Arial,sans-serif;color:{SOFT}}}
  .grow{{flex:1}}
  .note{{font:400 19px/1.4 'RM Inter',Arial,sans-serif;color:{MUTED};border-top:1px solid {RULE};padding-top:14px}}
  .url{{margin-top:10px;font:500 20px 'RM Mono',monospace;color:{ACCENT}}}
</style></head><body><div class="c">{terrain_svg(terrain, lit, kind, status[0] if status else None)}<div class="txt"><div class="site">{ICON}<span>{e(site)}</span><span class="pre">Research preview · not yet validated</span></div>
<div class="eyebrow">{e(eyebrow)}</div>{st}<div class="title">{e(title)}</div>
<div class="lines">{body}</div><div class="grow"></div>{foot}{f"<div class='url'>{e(url)}</div>" if url else ""}</div></div></body></html>"""


def main() -> int:
    t = tokens()
    site = json.loads((FE / "site.config.json").read_text())["siteName"]
    facts = json.loads((FE / "public" / "data" / "site-facts.json").read_text())["libraries"]
    OUT.mkdir(parents=True, exist_ok=True)
    TER = {p.stem: json.loads(p.read_text()) for p in (FE / "public" / "data" / "terrain").glob("*.json")}
    jobs = []
    for lib in facts:
        read = (f"claims read from {lib['claims_read']} of {lib['papers']}"
                if lib["claims_read"] is not None else "claims read: not measured")
        lines = [f"{lib['papers']} papers · {read}",
                 f"Library built {lib['built']}" if lib["built"] else "Date not recorded"]
        note = ("Research-literature analysis. Not dietary or medical advice."
                if lib["not_advice"] else
                "Results come only from the papers in this library. A starting point, not a verdict.")
        tr = TER.get(lib["slug"])
        jobs.append((OUT / f"{lib['slug']}.png",
                     card(t, site, "Library", lib["name"], lines, note, terrain=tr, url=f"research-map.com/library/{lib['slug']}/")))
    total = sum(l["papers"] for l in facts)
    # a paper in two libraries counts once, as on the site (frontend/lib/data.ts siteTotals)
    manifest = json.loads((FE / "public" / "data" / "libraries.json").read_text())["libraries"]
    distinct = len({p["wid"] for l in manifest for p in json.loads(
        (FE / "public" / l["snapshot_path"].strip("/") / "papers.json").read_text())["items"]})
    jobs.append((OUT / "default.png", card(
        t, site, f"{len(facts)} libraries · {distinct:,} papers",
        LEAD,
        [", ".join(l["name"] for l in facts)],
        "Results come only from the papers in the selected library. A starting point, not a verdict.",
        url="research-map.com")))   # no terrain backdrop: the default card lists every library name and must stay under the size limit as libraries are added
    svg = (FE / "public" / "favicon.svg").read_text()
    icons = [(FE / "public" / "favicon-32.png", 32), (FE / "public" / "apple-touch-icon.png", 180),
             (FE / "public" / "icon-192.png", 192), (FE / "public" / "icon-512.png", 512)]
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        pg = br.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for path, doc in jobs:
            pg.set_content(doc)
            pg.wait_for_timeout(150)
            fit_title(pg)
            pg.screenshot(path=str(path), type="png")
            shrink(path)
        for path, size in icons:
            ip = br.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
            ip.set_content(f"<html><body style='margin:0;background:{t['paper']}'>"
                           f"<div style='width:{size}px;height:{size}px'>{svg}</div></body></html>")
            ip.evaluate("""s => { const v = document.querySelector('svg');
                v.setAttribute('width', s); v.setAttribute('height', s); }""", size)
            ip.screenshot(path=str(path), type="png", clip={"x": 0, "y": 0, "width": size, "height": size})
            ip.close()
        br.close()
    # What each image says, so the consistency check can compare it with the
    # current data (frontend/scripts/consistency.mjs).
    (OUT / "manifest.json").write_text(json.dumps({
        "site_name": site, "drawn_by": drawn_by(),
        "libraries": {l["slug"]: {"papers": l["papers"], "claims_read": l["claims_read"],
                                  "built": l["built"]} for l in facts},
        "total_papers": total, "n_libraries": len(facts),
    }, indent=2) + "\n")
    bad = []
    for path, _ in jobs:
        n = path.stat().st_size
        print(f"{path.relative_to(ROOT)}  {n/1000:.0f} KB")
        if n >= MAX_BYTES:
            bad.append(path.name)
    for path, size in icons:
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size/1000:.0f} KB ({size}px)")
    if bad:
        print("over 150 KB:", bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
