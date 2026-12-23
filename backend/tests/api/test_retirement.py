"""Retire, never remove (backend/app/api/retirement.py): a result or paper
that leaves a library keeps its page with a dated status line, leaves the
lists and counts, and stays in the sitemap and the "Changed since" list."""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

import pytest

from backend.app.api import retirement as rt

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"
PUB = REPO / "frontend" / "public" / "data"


def _domain(root: Path, slug: str, *, removed=(), merged=None, addressals=()):
    d = root / "data" / "domains" / slug
    (d / "reasoning").mkdir(parents=True)
    entries = [{"wid": "W1", "merged_from": [{"wid": w} for w in (merged or [])]}]
    (d / "prelabelled.json").write_text(json.dumps({"entries": entries, "removed": list(removed)}))
    (d / "reasoning" / "fw_addressals.jsonl").write_text(
        "".join(json.dumps(a) + "\n" for a in addressals))
    return d


def _card(slug, headline):
    return {"slug": slug, "consumer": {"headline": headline, "kind": "An unfollowed question"}}


def test_a_result_that_leaves_keeps_its_page_with_a_dated_status(tmp_path, monkeypatch):
    monkeypatch.setenv("RETIRE_DATE", "2026-12-07")
    lib = "lib-x"
    _domain(tmp_path, lib, addressals=[
        {"future_work_id": "openalex:W11:f1", "to_paper_id": "openalex:W22", "label": "addressed"},
        {"future_work_id": "openalex:W33:f2", "to_paper_id": "openalex:W44", "label": "partial"}])
    opp = tmp_path / "opp"
    opp.mkdir()
    gone = {"opp-lib-x-orphan-openalex-w11-f1": "Q1", "opp-lib-x-orphan-openalex-w33-f2": "Q2",
            "opp-lib-x-hole-w55555-w66666": "H", "opp-lib-x-orphan-openalex-w77-f1": "Q3"}
    for s, h in {**gone, "opp-lib-x-keep": "K"}.items():
        (opp / f"{s}.json").write_text(json.dumps(_card(s, h)))
    reg = rt.load(lib, tmp_path)
    monkeypatch.setattr(rt, "_orphan_rule", lambda slug, fw: None)
    retired = rt.retire_dir(lib, opp, {"opp-lib-x-keep.json"}, "result", reg=reg, root=tmp_path)
    assert retired == sorted(gone)
    by = {s: json.loads((opp / f"{s}.json").read_text()) for s in gone}
    assert all(c["status_change"]["date"] == "2026-12-07" for c in by.values())       # file kept
    assert by["opp-lib-x-orphan-openalex-w11-f1"]["status_change"]["status"] == "now addressed"
    assert by["opp-lib-x-orphan-openalex-w11-f1"]["status_change"]["cause_paper_ids"] == ["W22", "W11"]
    assert by["opp-lib-x-orphan-openalex-w33-f2"]["status_change"]["status"] == "partly addressed"
    assert by["opp-lib-x-hole-w55555-w66666"]["status_change"]["status"] == "set aside"
    assert by["opp-lib-x-orphan-openalex-w77-f1"]["status_change"]["status"] == "no longer listed"
    assert by["opp-lib-x-hole-w55555-w66666"]["consumer"]["headline"] == "H"         # last record kept
    assert "status_change" not in json.loads((opp / "opp-lib-x-keep.json").read_text())
    ch = rt.changes(lib, reg)
    assert {c["slug"] for c in ch["items"]} == set(gone) and ch["since"] == "2026-12-07"

    # a later export: same date (recorded once), and a fresh directory gets the pages back
    monkeypatch.setenv("RETIRE_DATE", "2027-01-04")
    rt.save(lib, reg, tmp_path)
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    rt.retire_dir(lib, fresh, set(), "result", reg=rt.load(lib, tmp_path), root=tmp_path)
    for s in gone:
        assert json.loads((fresh / f"{s}.json").read_text())["status_change"]["date"] == "2026-12-07"

    # a result that comes back is a result again
    reg2 = rt.load(lib, tmp_path)
    (fresh / "opp-lib-x-hole-w55555-w66666.json").write_text(json.dumps(_card("opp-lib-x-hole-w55555-w66666", "H")))
    rt.retire_dir(lib, fresh, {"opp-lib-x-hole-w55555-w66666.json"}, "result", reg=reg2, root=tmp_path)
    assert "opp-lib-x-hole-w55555-w66666" not in reg2["results"]


def test_a_retired_page_drops_a_cause_that_was_withdrawn(tmp_path, monkeypatch):
    lib, slug, fw = "lib-x", "opp-lib-x-orphan-openalex-w11-f1", "openalex:W11:f1"
    rows = [{"future_work_id": fw, "to_paper_id": "openalex:W22", "label": "partial"}]
    d = _domain(tmp_path, lib, addressals=rows)
    opp = tmp_path / "opp"
    opp.mkdir()
    (opp / f"{slug}.json").write_text(json.dumps(_card(slug, "Q")))
    reg = rt.load(lib, tmp_path)
    rt.retire_dir(lib, opp, set(), "result", reg=reg, root=tmp_path)
    assert reg["results"][slug]["cause_paper_ids"][0] == "W22"
    # read again: W22 does not take it up, W33 does
    rows = [{**rows[0], "label": "not_addressed"}, {**rows[0], "to_paper_id": "openalex:W33"}]
    (d / "reasoning" / "fw_addressals.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    rt.retire_dir(lib, opp, set(), "result", reg=reg, root=tmp_path)
    assert reg["results"][slug]["cause_paper_ids"][0] == "W33"
    # and when nothing takes it up but it was left out after reading
    (d / "reasoning" / "fw_addressals.jsonl").write_text(json.dumps({**rows[1], "label": "not_addressed"}) + "\n")
    (d / "reasoning" / "fw_unclear.json").write_text(json.dumps({"items": {fw: "It does not say what to study."}}))
    rt.retire_dir(lib, opp, set(), "result", reg=reg, root=tmp_path)
    assert reg["results"][slug]["status"] == rt.SET_ASIDE
    assert "does not say what to study" in json.loads((opp / f"{slug}.json").read_text())["status_change"]["reason"]


def test_papers_removed_or_merged_keep_their_pages(tmp_path, monkeypatch):
    monkeypatch.setenv("RETIRE_DATE", "2026-12-07")
    lib = "lib-y"
    _domain(tmp_path, lib, merged=["W9"],
            removed=[{"wid": "W8", "decided_on": "2026-12-01", "reason": "outside the core scope"}])
    pdir = tmp_path / "paper"
    pdir.mkdir()
    for w in ("W1", "W8", "W9"):
        (pdir / f"{w}.json").write_text(json.dumps({"wid": w, "title": f"Paper {w}"}))
    reg = rt.load(lib, tmp_path)
    rt.retire_dir(lib, pdir, {"W1.json"}, "paper", reg=reg, root=tmp_path)
    w8 = json.loads((pdir / "W8.json").read_text())["status_change"]
    w9 = json.loads((pdir / "W9.json").read_text())["status_change"]
    assert w8["status"] == "set aside" and "outside the core scope" in w8["reason"]
    assert w9["status"] == "merged" and w9["cause_paper_ids"] == ["W1"]
    assert [c["wid"] for c in rt.changes(lib, reg)["items"]] == ["W9", "W8"]


def test_the_exporter_retires_instead_of_deleting():
    src = (REPO / "backend" / "app" / "api" / "multi_library_export.py").read_text()
    assert "retirement.retire_dir(slug, paper_dir" in src and "retirement.retire_dir(slug, opp_dir" in src
    assert ".unlink()" not in src.split("def write_multi_domain_snapshot")[1].split("relationships.json")[0]


# ---- the built site: every retired page is live, dated, uncounted, mapped ----

def _retired_on_disk() -> list[tuple[str, str, Path, dict]]:
    out = []
    for ch in sorted(PUB.glob("library/*/changes.json")):
        lib = ch.parent
        for it in json.loads(ch.read_text())["items"]:
            f = lib / ("opportunity" if it["kind"] == "result" else "paper") / f"{it.get('slug') or it.get('wid')}.json"
            out.append((lib.name, it["kind"], f, it))
    return out


def test_retired_items_leave_the_lists_and_counts():
    for lib, kind, f, it in _retired_on_disk():
        assert f.is_file(), f
        rec = json.loads(f.read_text())
        assert rec["status_change"]["status"] in rt.STATUSES and rec["status_change"]["date"] == it["date"]
        if kind == "result":
            listed = {o["slug"] for o in json.loads((f.parent.parent / "opportunities.json").read_text())["items"]}
            assert it["slug"] not in listed, (lib, it["slug"])
        else:
            listed = {p["wid"] for p in json.loads((f.parent.parent / "papers.json").read_text())["items"]}
            assert it["wid"] not in listed, (lib, it["wid"])
    # the library's published total counts listed results only
    facts = {l["slug"]: l for l in json.loads((PUB / "site-facts.json").read_text())["libraries"]}
    for lib, kind, f, it in _retired_on_disk():
        listed = json.loads((f.parent.parent / "opportunities.json").read_text())["items"]
        assert facts[lib]["results_total"] <= len(listed)


@pytest.mark.skipif(not OUT.exists(), reason="needs a built static export (npm run build)")
def test_retired_pages_are_built_with_their_status_line_and_stay_in_the_sitemap():
    sm = (OUT / "sitemap.xml").read_text()
    mapped = {urllib.parse.urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", sm)}
    for lib, kind, f, it in _retired_on_disk():
        path = f"/gap/{it['slug']}/" if kind == "result" else f"/paper/{it['wid']}/"
        page = OUT / path.strip("/") / "index.html"
        assert page.is_file(), path
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page.read_text()))
        y, m, d = it["date"].split("-")
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                  "October", "November", "December"]
        assert f"Status changed on {int(d)} {months[int(m) - 1]} {y}: {it['status']}" in text, path
        assert path in mapped, path


def test_an_empty_registry_is_never_written(tmp_path):
    reg = {"results": {}, "papers": {}}
    assert rt.save("lib-z", reg, tmp_path) is False and not rt.registry_path("lib-z", tmp_path).exists()
    reg["results"]["x"] = {"date": "2026-12-07", "status": "set aside", "reason": "r", "record": {}}
    assert rt.save("lib-z", reg, tmp_path) is True
    assert rt.save("lib-z", reg, tmp_path) is False                     # unchanged: not rewritten


def test_site_facts_count_retired_results_for_the_claims_guard():
    """results_including_retired = listed results + retired ones (whose pages
    stay live): the total a 'N+ results' claim is checked against."""
    facts = json.loads((PUB / "site-facts.json").read_text())["libraries"]
    libs = {l["slug"]: l for l in json.loads((PUB / "libraries.json").read_text())["libraries"]}
    for f in facts:
        lib = libs[f["slug"]]
        d = PUB if lib["snapshot_path"] == "/data" else PUB / lib["snapshot_path"].removeprefix("/data/")
        ch = d / "changes.json"
        retired = sum(1 for c in json.loads(ch.read_text())["items"] if c["kind"] == "result") if ch.exists() else 0
        assert f["results_including_retired"] == f["results_total"] + retired, f["slug"]


def test_a_recurring_limit_that_drops_below_three_papers_says_so():
    # these two names were compared again on 2026-12-23 and no longer count together with others
    left = rt.result_status("ultra-processed-foods-health",
                            "opp-ultra-processed-foods-health-persist-exposure-misclassification")
    assert left["status"] == rt.SET_ASIDE and "three-paper rule" in left["reason"]
    # one that still meets the rule is never explained away
    assert not rt.limit_no_longer_met("ultra-processed-foods-health",
                                      "opp-ultra-processed-foods-health-persist-cross-sectional-design")


def test_a_next_step_left_out_after_reading_keeps_its_page_and_says_why(tmp_path):
    lib, slug = "lib-u", "opp-lib-u-orphan-openalex-w77777-f1"
    rdir = tmp_path / "data" / "domains" / lib / "reasoning"
    rdir.mkdir(parents=True)
    opp = tmp_path / "opp"
    opp.mkdir()
    (opp / f"{slug}.json").write_text(json.dumps({"id": "x", "scorer": "orphaned_future_work"}))
    reg = rt.load(lib, tmp_path)
    rt.retire_dir(lib, opp, set(), "result", reg=reg, root=tmp_path)
    assert reg["results"][slug]["status"] == rt.NO_LONGER_LISTED      # no rule recorded yet
    (rdir / "fw_unclear.json").write_text(json.dumps({"items": {"openalex:W77777:f1": "It does not say what to study."}}))
    rt.retire_dir(lib, opp, set(), "result", reg=reg, root=tmp_path)
    page = json.loads((opp / f"{slug}.json").read_text())
    assert page["status_change"]["status"] == rt.SET_ASIDE
    assert "It does not say what to study." in page["status_change"]["reason"]
