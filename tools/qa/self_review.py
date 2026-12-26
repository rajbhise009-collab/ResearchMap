"""Launch self-review on the built site (frontend/out), in place of a human
review. PASS/FAIL lines plus a list of hits to read; exit 1 on any FAIL.

  .venv/bin/python tools/qa/self_review.py

1. No advice wording in our own text (medical, dietary, parenting); health
   notes on every page of a health library's records and briefs; the
   distress message (checked in a browser by launch_journeys.py).
2. Numbers are computed from data: the home trust strip and /accuracy are
   compared with the data files; no user, customer or accuracy-rate claims;
   "Research preview" on every page; "Not yet validated" on home, /about
   and /accuracy.
3. The home example question and both sample briefs: every claim links to its
   paper; the question record shows each claim with the closest abstract
   sentence where one exists.
4. /accuracy states its limits.
Text marked data-from-paper (papers' own words) and quoted research titles
are excluded from the wording checks: they are the papers', not ours.
"""
from __future__ import annotations

import html as H
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "out"
DATA = ROOT / "frontend" / "public" / "data"
FAILS: list[str] = []


def rec(ok: bool, label: str, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(label)


def our_text(raw: str) -> str:
    """Visible text we wrote: scripts, styles and text from papers removed."""
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    s = re.sub(r'<(span|blockquote|q)(?: class="[^"]*")? data-from-paper="">.*?</\1>', " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", H.unescape(s))


def pages() -> list[Path]:
    return sorted(OUT.rglob("index.html"))


# advice addressed to the reader, in our own words
ADVICE = [r"\byou should\b", r"\bwe recommend\b", r"\bwe advise\b", r"\byou (?:can|may) safely\b",
          r"\b(?:eat|avoid|limit|reduce|cut down on|stop|start) (?:eating|drinking|red meat|alcohol|screen)",
          r"\bparents should\b", r"\bgive your child\b", r"\bis (?:safe|healthy|good for you)\b",
          r"\btake (?:this|a dose)\b", r"\btreat(?:s|ment for) (?:your|you)\b"]
CLAIMS = [r"\b\d[\d,]* (?:users|researchers use|customers|subscribers)\b", r"\btrusted by\b", r"\bused by\b(?! more than one paper)",
          r"\b\d{2,3} ?% accura", r"\baccuracy of \d", r"\bhighly accurate\b", r"\bvalidated tool\b"]


def main() -> int:
    libs = json.loads((DATA / "libraries.json").read_text())["libraries"]
    notes = {l["slug"]: l["not_advice_note"] for l in libs if l.get("not_advice_note")}
    # titles of question records (papers' words) are excluded from the advice scan
    recs = json.loads((DATA / "questions" / "index.json").read_text())["items"]
    titles = sorted({r["title"] for r in recs}, key=len, reverse=True)
    advice_hits, claim_hits = [], []
    for f in pages():
        rel = f.relative_to(OUT).as_posix()
        if rel.startswith(("gap/", "paper/", "findings/")):
            continue            # client-rendered from data, or research quotes / our own method reports
        t = our_text(f.read_text(errors="ignore"))
        for ti in titles:
            t = t.replace(ti, " ")
        for p in ADVICE:
            for m in re.finditer(p, t, re.I):
                advice_hits.append((rel, t[max(0, m.start() - 60):m.end() + 40]))
        for p in CLAIMS:
            for m in re.finditer(p, t, re.I):
                claim_hits.append((rel, t[max(0, m.start() - 60):m.end() + 40]))
        rec("Research preview" in t or rel.startswith("404"), f"'Research preview' label on {rel}")
    rec(not advice_hits, "1 no advice wording in our own text", str(advice_hits[:5]))
    rec(not claim_hits, "2 no user, customer or accuracy-rate claims", str(claim_hits[:5]))

    # health notes on records and briefs of health libraries
    missing = []
    for r in recs:
        if r["library"] in notes:
            t = our_text((OUT / "q" / r["qid"] / "index.html").read_text())
            if notes[r["library"]][:60] not in t:
                missing.append(r["qid"])
    briefs = json.loads((DATA / "briefs" / "index.json").read_text())["items"]
    for b in briefs:
        bj = json.loads((DATA / "briefs" / f"{b['slug']}.json").read_text())
        if bj.get("not_advice_note") and bj["not_advice_note"][:60] not in our_text(
                (OUT / "briefs" / b["slug"] / "index.html").read_text()):
            missing.append(b["slug"])
    rec(not missing, "1 health note on every record and brief of a health library", str(missing[:5]))

    # numbers from data
    home = our_text((OUT / "index.html").read_text())
    facts = json.loads((DATA / "site-facts.json").read_text())["libraries"]
    want = [f"{len(libs)} libraries", f"{sum(f['papers'] for f in facts):,} papers read", f"{len(recs)} questions tracked"]
    rec(all(w in home for w in want), "2 home trust strip numbers equal the data files", str(want))
    acc = json.loads((DATA / "accuracy.json").read_text())
    at = our_text((OUT / "accuracy" / "index.html").read_text())
    au = acc["disagreement_audit"]
    checks = [f"Of {au['audited']} disagreements", f"{au['by_verdict'].get('genuine', 0)} were likely disagreements",
              f"{acc['validation_v1']['n']} open questions were tested", acc["benchmark"]["registration_commit"][:12],
              f"{acc['coverage']['total']['papers']}"]
    rec(all(c in at for c in checks), "2 /accuracy figures equal accuracy.json", str([c for c in checks if c not in at]))
    rec("Not yet validated" in home and "Not yet validated" in at and "It is not validated." in
        our_text((OUT / "about" / "index.html").read_text()), "2 'Not yet validated' on home, /accuracy and /about")

    # example question and briefs: every claim links to its paper
    ex = re.search(r'href="/q/(Q[A-Z0-9]+)/"', (OUT / "index.html").read_text())
    rec(bool(ex), "3 home shows an example question record")
    if ex:
        raw = (OUT / "q" / ex.group(1) / "index.html").read_text()
        ev = raw.split('id="evidence"')[1].split("</section>")[0] if 'id="evidence"' in raw else ""
        items = ev.count("<li")
        linked = len(re.findall(r'href="/paper/W\d+/"', ev))
        rec(items >= 2 and linked >= items, f"3 example question {ex.group(1)}: each claim links to its paper",
            f"{items} claims, {linked} paper links")
        rec("Closest sentence in the abstract" in ev, "3 example question shows a source sentence for its claims")
    for b in briefs:
        raw = (OUT / "briefs" / b["slug"] / "index.html").read_text()
        bj = json.loads((DATA / "briefs" / f"{b['slug']}.json").read_text())
        no_paper = [r["slug"] for r in bj["results"] if r["papers"] and not all(f'/paper/{w}/' in raw for w in r["papers"])]
        rec(not no_paper, f"3 brief {b['slug']}: every result links to its papers", str(no_paper[:3]))
        rec("the claims and sentences behind it" in raw, f"3 brief {b['slug']}: results link to their claims and sentences")

    # /accuracy states limits plainly
    rec(all(x in at for x in ("Not yet measured", "Known limitations", "not expert review", "inconclusive")),
        "4 /accuracy states its limits (not measured, limitations, not expert review, inconclusive)")
    print(f"\n{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
