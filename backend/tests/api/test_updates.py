"""Email updates: the draft tool, and what the page and privacy text promise."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("draft_email", ROOT / "tools" / "updates" / "draft_email.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def _item(qid, library, **kw):
    return {"qid": qid, "library": library, "kind": "disagreement", "status": "listed", "verdict": "genuine",
            "first_seen": "2026-12-22", **kw}


def test_only_new_listed_genuine_disagreements(tmp_path):
    (tmp_path / "questions").mkdir()
    items = [_item("QA", "x"), _item("QB", "x", first_seen="2026-12-01"), _item("QC", "x", status="retired"),
             _item("QD", "x", verdict="duplicate"), _item("QE", "x", kind="open question")]
    (tmp_path / "questions" / "index.json").write_text(json.dumps({"items": items}))
    assert [i["qid"] for i in D.new_disagreements("2026-12-20", tmp_path)] == ["QA"]


def test_no_single_library_fills_the_email():
    items = [_item(f"QA{i}", "a") for i in range(5)] + [_item("QB1", "b")]
    assert {i["library"] for i in D.pick(items, 2)} == {"a", "b"}


def test_draft_from_the_real_snapshot_says_how_it_was_checked():
    found = D.new_disagreements("2026-01-01")
    text = D.draft(D.pick(found, 4), len(found))
    assert text.count("https://www.research-map.com/q/") == 4
    assert "Checked by AI, not by an expert" in text


def test_form_address_is_https_or_empty_and_privacy_covers_it():
    cfg = json.loads((ROOT / "frontend" / "site.config.json").read_text())
    action = cfg.get("updatesFormAction", "")
    assert action == "" or action.startswith("https://")
    if action:
        assert cfg.get("updatesProvider") and cfg.get("updatesFormField")
    privacy = (ROOT / "frontend" / "app" / "privacy" / "page.tsx").read_text()
    assert "only if you ask for updates" in privacy and "/updates/" in privacy
