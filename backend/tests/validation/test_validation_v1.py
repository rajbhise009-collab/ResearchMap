"""Protocol v1 (docs/findings/validation-protocol-v1.md): the run is
leak-free, deterministic from its caches, and its thresholds are the
2026-10-09 amendment's. Free: uses data/validation/v1/ caches only."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from backend.app.validation import v1

RESULT = v1.DIR / "result.json"
pytestmark = pytest.mark.skipif(not RESULT.exists(), reason="protocol v1 has not been run")


def test_no_citing_paper_dated_at_or_before_the_freeze():
    files = list((v1.DIR / "openalex").glob("citing_*.json"))
    assert files
    for f in files:
        Y = int(f.stem.rsplit("_", 1)[1])
        for c in json.loads(f.read_text()):
            assert c["date"] and int(c["date"][:4]) > Y, (f.name, c["id"], c["date"])
            assert int(c["date"][:4]) <= Y + v1.PROTOCOL["window_years"], (f.name, c["id"])


def test_parameters_are_the_pre_registered_ones():
    p = v1.PROTOCOL
    assert p["commit"] == "1bcdb4b"
    assert (p["tau_draws"], p["tau_percentile"], p["seed"]) == (20, 95, 20261009)   # amendment 2026-10-09
    assert (p["perm_draws"], p["boot"], p["ks"], p["caliper"]) == (10_000, 2_000, (5, 10, 20), 0.5)
    assert (p["abstract_chars"], p["cap_options"], p["budget_inr"], p["pad"]) == (600, (20, 15, 10, 8, 5), 20.0, 1.5)
    assert json.loads(RESULT.read_text())["protocol"]["commit"] == "1bcdb4b"


def test_tau_follows_the_amendment():
    """Recompute one library's tau straight from the amendment's text: for
    each open question with m usable citing abstracts, 20 seeded draws of m
    abstracts from the library's papers OLDER than its source paper, max
    cosine per draw, 95th percentile over all draws."""
    r = json.loads(RESULT.read_text())
    items, corpora = v1.pool()
    cache = v1._emb_cache()
    rng = np.random.default_rng(v1.PROTOCOL["seed"])
    for s in v1.LIBS:                       # same order as the run (shared RNG stream)
        abs_ = v1._library_abstracts(s)
        rc = corpora[s]
        fwv = {f: rc.fw_vectors[i] / np.linalg.norm(rc.fw_vectors[i]) for i, f in enumerate(rc.fw_ids)}
        draws = []
        for it in [x for x in items if x["library"] == s]:
            m = len(v1.usable_citing(it["source_wid"], it["freeze_year"], r["cap_used"]))
            older = [t for (y, t) in abs_.values() if y < it["source_year"]]
            if m == 0 or not older:
                continue
            ov = np.stack([v1._vec(cache, t) for t in older])
            for _ in range(20):
                pick = rng.choice(len(older), size=m, replace=len(older) < m)
                draws.append(float((ov[pick] @ fwv[it["fw_id"]]).max()))
        want = round(float(np.percentile(draws, 95)), 4) if draws else None
        assert r["tau"][s] == want, (s, r["tau"][s], want)


def test_rerun_from_caches_is_identical_and_free(tmp_path):
    before = json.loads(RESULT.read_text())
    from backend.app.extraction.spend_ledger import SpendLedger
    spent0 = SpendLedger.load().snapshot()["cumulative_inr"]
    again = v1.run()          # every fetch and embedding is cached: no API call
    assert SpendLedger.load().snapshot()["cumulative_inr"] == spent0
    for k in ("tau", "N", "addressed", "results", "verdict", "cap_used"):
        assert json.loads(json.dumps(again[k], default=str)) == before[k], k


def test_site_never_claims_validated_unless_supported():
    """Unless the pre-registered verdict is 'supported', every 'validated' a
    reader can see is negated ('not validated', 'not yet validated', ...)."""
    import re
    verdict = json.loads(RESULT.read_text())["verdict"]
    out = Path(__file__).resolve().parents[3] / "frontend" / "out"
    if verdict == "supported" or not out.exists():
        pytest.skip("supported, or no build")
    # Question-record titles quote the papers (e.g. "validated measures"):
    # exactly those strings are removed before scanning; everything else on
    # the page is still checked.
    qi = out.parent / "public" / "data" / "questions" / "index.json"
    titles = sorted({i["title"] for i in json.loads(qi.read_text())["items"]} if qi.exists() else set(),
                    key=len, reverse=True)
    # A record's next step in the paper's words (its title until titles became questions, 2026-12): the questions list
    # carries it for rows not drawn yet, so it is removed as the exact string, like the titles.
    words = sorted({w for p in (qi.parent).glob("Q*.json") if (w := json.loads(p.read_text()).get("paper_words")) and "validated" in w.lower()},
                   key=len, reverse=True)
    bad = []
    for f in out.rglob("*.html"):
        rel = f.relative_to(out).as_posix()
        if rel.startswith(("gap/", "paper/")):
            continue        # researchers' own words (e.g. "validated measures"), not claims about this tool
        # text marked as coming from a paper (data-from-paper: study-design values and
        # their quoted sentences) is the paper's wording, not a claim about this tool
        # Next.js splits the page's data into pieces anywhere, even inside a word: read them joined, so a claim cut in two is
        # found and a "not" in the piece before is seen
        raw = f.read_text().replace('"])</script><script>self.__next_f.push([1,"', "")
        quoted_from_papers = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", q)).strip(" “”")
                              for _tag, q in re.findall(r'<(span|blockquote)(?: class="src")? data-from-paper="">(.*?)</\1>',
                                                        raw, flags=re.S)]
        # the same mark on a <p> or <q> (the evidence trail); there the matched words are highlighted, so the page's
        # data holds the sentence in pieces: each piece shown inside the marked element is the paper's wording too
        for _tag, q in re.findall(r'<(p|q)\b[^>]*\bdata-from-paper=""[^>]*>(.*?)</\1>', raw, flags=re.S):
            quoted_from_papers += [re.sub(r"\s+", " ", x).strip() for x in (re.sub(r"<[^>]+>", "", q), re.sub(r"<[^>]+>", " ", q),
                                                                           *re.findall(r">([^<]+)<", q))]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))
        for q in sorted({q for q in quoted_from_papers if len(q) > 12}, key=len, reverse=True):
            for form in (q, q.replace("&", "&amp;"), json.dumps(q)[1:-1]):   # as shown, and in the page's data
                text = text.replace(form, " ")
        for w in words:
            for form in (w, w.replace("&", "&amp;").replace("'", "&#x27;").replace('"', "&quot;"), json.dumps(w)[1:-1], json.dumps(json.dumps(w))[3:-3]):
                text = text.replace(re.sub(r"\s+", " ", form), " ")
        for t in titles:
            i = t.lower().find("validated")
            if i >= 0:              # the title up to its "validated", full or clipped, in any of its forms
                head = re.sub(r"\s+", " ", t[:i + len("validated")])
                for form in (head, head.replace("&", "&amp;"), head.replace("'", "&#x27;")):
                    text = text.replace(form, " ")
        for m in re.finditer(r"(?i)\bvalidated\b", text):
            before = text[max(0, m.start() - 40):m.start()].lower()
            negated = re.search(r"\b(not|n't|never|no)\b[\w\s-]{0,25}$", before)
            conditional = re.search(r"\b(until|unless|if|can be|to be|must be|could be)\b[\w\s-]{0,15}$", before)
            quoted = re.search(r"(&quot;|\\\"|\"|“)$", before)
            if not (negated or conditional or quoted):
                bad.append((f.relative_to(out).as_posix(), text[max(0, m.start() - 60):m.end() + 20]))
    assert not bad, bad[:5]


def test_weekly_growth_never_changes_the_registered_inputs(tmp_path, monkeypatch):
    """Weekly growth publishes new paper pages (older ones too, since the
    backward snowball of 2026-11-21; weekly grow 2026-12-07 failed here).
    The rerun reads only the frozen paper sets, so an added page is ignored."""
    import shutil
    frozen = json.loads(v1.FROZEN.read_text())["libraries"]
    assert set(frozen) == set(v1.LIBS)
    for s in v1.LIBS:
        assert set(v1._library_abstracts(s)) <= set(frozen[s]["published_papers"])
        assert set(v1._corpus(s).papers) <= set(frozen[s]["corpus_papers"])
    pub = tmp_path / "data"
    shutil.copytree(v1.PUB / "library" / "diet-and-mortality" / "paper", pub / "library" / "diet-and-mortality" / "paper")
    (pub / "library" / "diet-and-mortality" / "paper" / "W1.json").write_text(
        json.dumps({"abstract": "An older paper added by a later weekly run.", "year": 1990}))
    monkeypatch.setattr(v1, "PUB", pub)
    assert "W1" not in v1._library_abstracts("diet-and-mortality")
    monkeypatch.setattr(v1, "FROZEN", tmp_path / "absent.json")       # before the freeze: everything is read
    assert "W1" in v1._library_abstracts("diet-and-mortality")
