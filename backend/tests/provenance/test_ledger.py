"""Provenance ledger: append-only, one record per displayed claim and result,
"unknown" where nothing was recorded, corrections as new versions."""
from __future__ import annotations

import json
import shutil

from backend.app.provenance import ledger as P


def _world(tmp_path):
    pub = tmp_path / "pub"
    (pub / "paper").mkdir(parents=True)
    (pub / "opportunity").mkdir()
    (pub / "libraries.json").write_text(json.dumps({"libraries": [{"slug": "lib", "snapshot_path": "/data"}]}))
    (pub / "paper" / "W1.json").write_text(json.dumps({
        "wid": "W1", "doi": "https://doi.org/10.1/x", "input_source": "abstract",
        "claims": [{"id": "openalex:W1:c1", "paper_id": "openalex:W1", "text": "A finding."}]}))
    (pub / "opportunity" / "opp-x.json").write_text(json.dumps({
        "slug": "opp-x", "gap_type": "disagreement", "scorer": "contradictions",
        "a_paper_id": "openalex:W1", "b_paper_id": "openalex:W2",
        "consumer": {"headline": "Two studies disagree", "verdict": "genuine"},
        "evidence_trail": [{"kind": "claim", "id": "openalex:W1:c1", "paper_id": "openalex:W1"}]}))
    (pub / "opportunity" / "opp-gone.json").write_text(json.dumps({"slug": "opp-gone", "status_change": {"date": "2026-12-08", "status": "set aside"}}))
    cache = tmp_path / "cache" / "openalex_W1"
    cache.mkdir(parents=True)
    (cache / "gemini_gemini-3.6-flash__abstract__abc123.json").write_text(json.dumps({
        "extractor": "gemini:gemini-3.6-flash", "extracted_at": "2026-10-01T00:00:00Z",
        "evidence": [{"claim_id": "openalex:W1:c1", "description": "The model's note."}]}))
    return pub, tmp_path / "cache", tmp_path / "ledger.jsonl"


def test_backfill_records_provenance_and_says_unknown_where_nothing_was_recorded(tmp_path):
    pub, cache, led = _world(tmp_path)
    assert P.sync(led, pub, cache, now="2026-12-08T00:00:00+00:00") == 2
    r = P.latest(P.load(led))
    c = r["claim:openalex:W1:c1"]
    assert (c["doi"], c["input_source"], c["model"], c["prompt_version"], c["extracted_at"], c["audit"]) == (
        "https://doi.org/10.1/x", "abstract", "gemini:gemini-3.6-flash", "abc123", "2026-10-01T00:00:00Z", "machine")
    assert c["source_sentence"] == "unknown" and c["evidence_note"] == "The model's note."
    res = r["result:lib/opp-x"]
    assert res["audit"] == "human-audited" and res["audit_verdict"] == "genuine"
    assert res["model"].startswith("none") and res["paper_ids"] == ["openalex:W1", "openalex:W2"]
    assert "result:lib/opp-gone" not in r                     # a retired page keeps its last version only


def test_no_change_appends_nothing_and_a_correction_is_a_new_version_never_an_overwrite(tmp_path):
    pub, cache, led = _world(tmp_path)
    P.sync(led, pub, cache, now="t1")
    first = led.read_text()
    assert P.sync(led, pub, cache, now="t2") == 0 and led.read_text() == first
    p = json.loads((pub / "paper" / "W1.json").read_text())
    p["claims"][0]["text"] = "A corrected finding."
    (pub / "paper" / "W1.json").write_text(json.dumps(p))
    assert P.sync(led, pub, cache, now="t3") == 1
    assert led.read_text().startswith(first)                  # earlier lines untouched
    h = P.history("claim:openalex:W1:c1", led)
    assert [v["version"] for v in h] == [1, 2] and h[1]["supersedes"] == 1
    assert h[0]["text"] == "A finding." and h[1]["text"] == "A corrected finding."
    assert "text" in h[1]["change"] and h[1]["recorded_at"] == "t3"


def test_missing_cache_and_doi_say_unknown(tmp_path):
    pub, cache, led = _world(tmp_path)
    shutil.rmtree(cache)
    p = json.loads((pub / "paper" / "W1.json").read_text())
    p.pop("doi")
    (pub / "paper" / "W1.json").write_text(json.dumps(p))
    P.sync(led, pub, cache, now="t")
    c = P.latest(P.load(led))["claim:openalex:W1:c1"]
    assert c["doi"] == c["model"] == c["prompt_version"] == c["extracted_at"] == c["evidence_note"] == "unknown"


def test_the_committed_ledger_is_current_and_well_formed():
    recs = P.load()
    assert recs, "data/provenance/ledger.jsonl is committed"
    assert P.pending(P.current(), recs) == [], "run python -m backend.app.provenance.ledger"
    seen: dict[str, int] = {}
    for r in recs:                                             # versions 1, 2, ... in file order
        assert r["version"] == seen.get(r["id"], 0) + 1, r["id"]
        assert r["supersedes"] == (r["version"] - 1 or None)
        assert r["recorded_at"]
        seen[r["id"]] = r["version"]
