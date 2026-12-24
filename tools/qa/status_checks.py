"""Status checks on the built site (frontend/out), in a real browser. PASS/FAIL lines, exit 1 on any FAIL.

  .venv/bin/python tools/qa/status_checks.py [http://127.0.0.1:PORT]     (serves frontend/out itself when no URL is given)

The owner's rule: a disagreement nobody has checked by hand (verdict "unaudited", status "unchecked") uses the word
"Not yet checked" and the DASHED CIRCLE everywhere. It is never drawn like a set-aside one (hollow diamond) or a real
one (filled diamond). Status, not kind, decides the glyph. Checked on one unaudited disagreement taken from
public/data/questions/index.json: its record page, the library map (two dashed circles joined by a dashed line, no
fault zigzag, "Not yet checked" in the tooltip text), the map's toggle and mark list, the home page, the question list
and the search results. Every real and set-aside mark on the same map is checked against its own status too.
When every flagged pair has been read (none is unaudited), those checks turn round: no page may show the word, its
switch or its mark. A "less sure" and a "set aside" pair are followed through the same pages every time.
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
SHAPE = {"genuine": "diamond", "artifact": "diamond-open", "duplicate": "diamond-open"}   # anything else: circle-dash
DIAMONDS = ("diamond", "diamond-open")


def rec(ok: bool, name: str, detail: str = "") -> None:
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok or not detail else f" - {detail}"))
    if not ok:
        FAILS.append(name)


def shapes(loc) -> list[str]:
    """data-shape of every glyph or map shape inside a locator's elements."""
    out = loc.evaluate_all("els => els.flatMap(e => [...e.querySelectorAll('[data-shape]'), ...(e.matches('[data-shape]') ? [e] : [])]"
                           ".map(x => x.getAttribute('data-shape')))")
    return [s for s in out if s != "dash-line"]      # the dashed line between two marks is not a glyph


def main(argv: list[str]) -> int:
    srv = None
    base = next((a for a in argv if a.startswith("http")), None)
    if not base:
        srv = subprocess.Popen([sys.executable, "tools/qa/serve.py", "8881"], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = "http://127.0.0.1:8881"
        time.sleep(2)
    items = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    dis = [x for x in items if x["kind"] == "disagreement" and x["status"] == "listed"]
    unchecked = [x for x in dis if x["verdict"] == "unaudited"]
    is_less = lambda x: x["verdict"] == "artifact" and x["title"].lower().startswith(("less sure:", "possible disagreement (less sure):"))   # noqa: E731
    less, aside = [x for x in dis if is_less(x)], [x for x in dis if x["verdict"] in ("artifact", "duplicate") and not is_less(x)]
    rec(bool(less and aside), "the data has a listed less sure pair and one set aside to check")
    if not (less and aside):
        return 1
    u = unchecked[0] if unchecked else None
    qid, lib = (u or less[0])["qid"], (u or less[0])["library"]
    on_lib = {x["qid"]: x for x in dis if x["library"] == lib}
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(headless=True)
            except Exception:  # noqa: BLE001
                br = p.chromium.launch(headless=True, channel="chrome")
            for scheme in ("light", "dark"):
                c = br.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})
                pg = c.new_page()
                tag = f"[{scheme}] "
                # 0 a less sure pair and one set aside: record page, map, switch, list ----------------------------
                for x, word, tid, cls in ((less[0], "Possible disagreement (less sure)", "tg-lesssure", "mark-lesssure"),
                                          (aside[0], "Set aside", "tg-setaside", "mark-setaside")):
                    key = "less-sure" if is_less(x) else "set-aside"
                    full = word if is_less(x) else "Set aside: same as another pair" if x["verdict"] == "duplicate" else "Set aside: not a disagreement"
                    n_of = sum(is_less(y) == is_less(x) for y in less + aside if y["library"] == x["library"])
                    pg.goto(f"{base}/q/{x['qid']}/")
                    st = pg.locator(".rec-status .status").first
                    rec(shapes(st) == ["diamond-open"] and st.inner_text().strip() == full,
                        tag + f"record page: '{word}' with the hollow diamond", f"{shapes(st)} {st.inner_text()!r}")
                    h1 = pg.locator("h1").first.inner_text()
                    rec(h1.startswith(f"{word}: “"), tag + f"record page: the heading says '{word}' and names the papers", h1)
                    pg.goto(f"{base}/library/{x['library']}/")
                    pg.wait_for_timeout(600)
                    m = pg.locator(f"svg.terrain a.mark[data-mark='{x['qid']}']")
                    rec(m.count() == 1 and h1.strip() in (m.get_attribute("aria-label") or "") and (m.get_attribute("aria-label") or "").startswith(f"{word}: ") and set(shapes(m)) == {"diamond-open"},
                        tag + f"map: the mark says '{word}', names the papers and is a hollow diamond", m.get_attribute("aria-label") if m.count() else "no mark")
                    sw = pg.locator(f"label[for='{tid}']")
                    rec(sw.count() == 1 and word in sw.inner_text() and f"{n_of}" in sw.inner_text(),
                        tag + f"map switch: '{word}' with its count", sw.inner_text() if sw.count() else "no switch")
                    marks = pg.locator(f"svg.terrain a.{cls}")
                    vis = pg.locator(f"svg.terrain a.{cls}:visible")
                    start = vis.count()
                    sw.click()
                    on = vis.count()
                    sw.click()
                    rec(marks.count() >= 1 and start == 0 and on == marks.count() and vis.count() == 0,
                        tag + f"map switch: '{word}' marks start hidden, and the switch shows and hides exactly them", f"{start} {on}/{marks.count()}")
                    pg.goto(f"{base}/questions/?lib={x['library']}&status={key}")
                    pg.wait_for_timeout(500)
                    row = pg.locator(".record-list li", has=pg.locator(f"a[href='/q/{x['qid']}/']"))
                    rec(row.count() == 1 and shapes(row) == ["diamond-open"] and full in row.inner_text()
                        and pg.locator(".record-list li").count() == n_of,
                        tag + f"question list: the '{word}' filter lists exactly these pairs", f"{pg.locator('.record-list li').count()} vs {n_of}")
                # 1 the record page ------------------------------------------------------------------------------
                if u:
                    pg.goto(f"{base}/q/{qid}/")
                    st = pg.locator(".rec-status .status").first
                    rec(shapes(st) == ["circle-dash"] and "Not yet checked" in st.inner_text(),
                        tag + "record page: status is the dashed circle and 'Not yet checked'", f"{shapes(st)} {st.inner_text()!r}")
                    rec(not any(s in DIAMONDS for s in shapes(pg.locator(".rec-status"))),
                        tag + "record page: no diamond in its status line", str(shapes(pg.locator(".rec-status"))))
                # 2 the library map ------------------------------------------------------------------------------
                pg.goto(f"{base}/library/{lib}/")
                pg.wait_for_timeout(600)
                if u:
                    mark = pg.locator(f"svg.terrain a.mark[data-mark='{qid}']")
                    label = mark.get_attribute("aria-label") if mark.count() else ""
                    rec(mark.count() == 1 and "not yet checked" in label.lower() and label.startswith("Not yet checked: "),
                        tag + "map: the mark's tooltip/aria-label says 'Not yet checked: ...'", label)
                    rec("not yet checked" in (mark.locator("title").text_content() or "").lower(), tag + "map: the <title> tooltip says it too")
                    got = shapes(mark)
                    rec(got.count("circle-dash") == 2 and not any(s in DIAMONDS for s in got),
                        tag + "map: two dashed circles, no diamond", str(got))
                    line = mark.locator("path").first.get_attribute("d") or ""
                    dash = mark.locator("path").first.get_attribute("stroke-dasharray")
                    rec(bool(dash) and line.count("L") == 1, tag + "map: joined by a dashed straight line (no fault zigzag)", f"{line} dash={dash}")
                    rec(mark.get_attribute("data-status") == "unchecked" and "mark-unchecked" in (mark.get_attribute("class") or ""),
                        tag + "map: the mark carries status 'unchecked'")
                # every disagreement mark on this map is drawn by its own status
                bad = []
                for q, r in on_lib.items():
                    m = pg.locator(f"svg.terrain a.mark[data-mark='{q}']")
                    if not m.count():
                        continue
                    want = SHAPE.get(r["verdict"], "circle-dash")
                    if set(shapes(m)) != {want}:
                        bad.append((q, r["verdict"], shapes(m)))
                rec(not bad, tag + "map: every real, set-aside and unchecked mark has the shape of its own status", str(bad[:3]))
                if u:
                    tg = pg.locator("label[for='tg-unchecked']")
                    rec(tg.count() == 1 and "Not yet checked" in tg.inner_text() and shapes(tg) == ["circle-dash"],
                        tag + "map toggle: 'Not yet checked' with the dashed circle", tg.inner_text() if tg.count() else "no toggle")
                    # the unchecked marks start switched off (2026-12-23); the toggle shows and hides exactly them
                    rec(pg.locator("svg.terrain a.mark-unchecked").count() >= 1 and pg.locator("svg.terrain a.mark-unchecked:visible").count() == 0,
                        tag + "map toggle: unchecked marks are drawn but start hidden")
                    pg.locator("label[for='tg-unchecked']").click()
                    before = pg.locator("svg.terrain a.mark-unchecked:visible").count()
                    pg.locator("label[for='tg-unchecked']").click()
                    after = pg.locator("svg.terrain a.mark-unchecked:visible").count()
                    rec(before >= 1 and after == 0 and pg.locator(f"svg.terrain a.mark[data-mark='{u['qid']}']:visible").count() == 0,
                        tag + "map toggle: switching 'Not yet checked' off hides the unchecked marks", f"{before} -> {after}")
                    pg.locator("label[for='tg-unchecked']").click()
                else:
                    rec(pg.locator("label[for='tg-unchecked'], svg.terrain a.mark-unchecked, .mark-list li[data-status='unchecked']").count() == 0,
                        tag + "map: no 'Not yet checked' switch, mark or row when no pair is unchecked")
                # 3 the mark list ------------------------------------------------------------------------------------
                if u:
                    row = pg.locator(f".mark-list li[data-mark='{qid}']")
                    rec(row.count() == 1 and shapes(row) == ["circle-dash"] and "not yet checked" in row.inner_text().lower(),
                        tag + "mark list: dashed circle and 'Not yet checked' on the row", f"{shapes(row)} {row.inner_text()!r}" if row.count() else "no row")
                bad = [q for q, r in on_lib.items() if pg.locator(f".mark-list li[data-mark='{q}']").count()
                       and shapes(pg.locator(f".mark-list li[data-mark='{q}']")) != [SHAPE.get(r["verdict"], "circle-dash")]]
                rec(not bad, tag + "mark list: every disagreement row has the glyph of its own status", str(bad[:3]))
                if u:
                    rail = pg.locator(".lmap-toolbar .tg-label", has_text="Not yet checked")   # the counts are on the map's toolbar (2026-12-22)
                    rec(rail.count() == 1 and shapes(rail) == ["circle-dash"], tag + "library page: 'Not yet checked' count above the map")
                    if scheme == "light":
                        # the tooltip opens on hover and carries the word
                        mark.hover(force=True)
                        pg.wait_for_timeout(300)
                        rec("not yet checked" in (pg.locator(".maptip").first.inner_text().lower() if pg.locator(".maptip").count() else ""),
                            "map: the hover tooltip says 'not yet checked'")
                # 4 the question list ----------------------------------------------------------------------------------
                pg.goto(f"{base}/questions/?lib={lib}")
                pg.wait_for_timeout(400)
                if u:
                    li = pg.locator(".record-list li", has=pg.locator(f"a[href='/q/{qid}/']"))
                    rec(li.count() == 1 and shapes(li) == ["circle-dash"] and "Not yet checked" in li.inner_text(),
                        tag + "question list: dashed circle and 'Not yet checked'", shapes(li).__str__() if li.count() else "no row")
                    rec(not any("△" in t or "◇" in t for t in [pg.locator(".counts").inner_text(), li.inner_text()]),
                        tag + "question list: no triangle or hollow-diamond text glyph for it")
                else:
                    rec("Not yet checked" not in pg.locator(".counts").inner_text() and pg.locator(".record-list .status-unchecked").count() == 0,
                        tag + "question list: no record says 'Not yet checked' when none is")
                # 5 the home page -------------------------------------------------------------------------------------
                pg.goto(f"{base}/?lib={lib}")
                pg.wait_for_timeout(900)
                # the home map leaves unchecked pairs out (it has no switch for them) and says where they are (2026-12-23)
                note = pg.locator(".home-map .map-note", has_text="not yet checked")
                rec(note.count() == 1 and pg.locator(".legend li", has_text="Not yet checked").count() == 0,
                    tag + "home: the map says unchecked pairs are on each library's own map")
                short = next(l for l in json.loads((DATA / "libraries.json").read_text())["libraries"] if l["slug"] == lib)
                pg.locator(".map-pills .res-pill", has_text=short["name"]).first.click()
                pg.wait_for_timeout(900)
                if u:
                    hm = pg.locator(f"#home-terrain a.mark[data-mark='{qid}']")
                    rec(hm.count() == 0 and pg.locator("#home-terrain a.mark").count() > 0 and pg.locator("#home-terrain a.mark-unchecked").count() == 0,
                        tag + "home: the map draws this library's marks and no unchecked pair")
                    wk = pg.locator(".week-log li", has=pg.locator(f"a[href='/q/{qid}/']"))
                    rec(wk.count() == 0 or shapes(wk) == ["circle-dash"], tag + "home: its entry in the weekly log (if shown) is a dashed circle")
                else:
                    rec(pg.locator("#home-terrain a.mark").count() > 0 and pg.locator("#home-terrain a.mark-unchecked").count() == 0,
                        tag + "home: the map draws this library's marks and no unchecked pair")
                # 6 search ---------------------------------------------------------------------------------------------
                pg.fill("#ask-input", "social media depression adolescents")
                pg.press("#ask-input", "Enter")
                pg.wait_for_timeout(1800)
                n = pg.locator(".result").count()
                rec(n > 0, tag + "search: results appear", str(n))
                words = {"Likely disagreement (AI-checked)": ["diamond"], "Possible disagreement (less sure)": ["diamond-open"], "Set aside: not a disagreement": ["diamond-open"], "Set aside: same as another pair": ["diamond-open"], "Not yet checked": ["circle-dash"], "Set aside": ["diamond-open"]}
                bad = []
                for i in range(pg.locator(".res-status").count()):
                    s = pg.locator(".res-status").nth(i)
                    t = s.inner_text().strip()
                    if t in words and shapes(s) != words[t]:
                        bad.append((t, shapes(s)))
                    if t == "Not yet checked" and shapes(s) != ["circle-dash"]:
                        bad.append((t, shapes(s)))
                rec(not bad, tag + "search: every status word has its own glyph (Likely disagreement = diamond, Set aside = hollow, Not yet checked = dashed circle)", str(bad))
                hits = [x["qid"] for x in unchecked if pg.locator(f".result[data-mark='{x['qid']}']").count()]
                rec(all(shapes(pg.locator(f".result[data-mark='{q}'] .res-status")) == ["circle-dash"] for q in hits),
                    tag + "search: an unaudited result, if one is ever listed, is a dashed circle "
                    f"(by design none are searchable today: {len(hits)} found)")
                # the search map: every disagreement ring/mark follows its status
                bad = []
                for q, r in on_lib.items():
                    m = pg.locator(f".res-map svg.terrain a.mark[data-mark='{q}']")
                    if m.count() and set(shapes(m)) != {SHAPE.get(r["verdict"], "circle-dash")}:
                        bad.append((q, shapes(m)))
                rec(not bad, tag + "search map: marks follow their own status", str(bad[:3]))
                c.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
