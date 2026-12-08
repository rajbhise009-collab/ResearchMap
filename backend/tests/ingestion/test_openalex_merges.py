"""OpenAlex merge redirects we refuse (owner decision 2026-12-08): for
W2963808661 and W4308902180 OpenAlex now redirects to a different work. Our
original metadata is kept and the redirect is never followed."""
from __future__ import annotations

import json

import httpx
import respx

from backend.app.config import REPO_ROOT
from backend.app.corpus import retractions as rx
from backend.app.ingestion import openalex_merges as M
from backend.app.ingestion.openalex import OPENALEX_BASE, OpenAlexClient

BAD = {"W2963808661": "W2773523653", "W4308902180": "W3215698779"}


def test_the_two_bad_merges_are_on_the_list():
    rej = M.rejected()
    assert {w: r["redirects_to"] for w, r in rej.items()} == BAD
    for w in BAD:
        assert M.is_rejected(w) and M.is_rejected(f"openalex:{w}") and M.is_rejected(f"https://openalex.org/{w}")


def test_follow_refuses_only_a_redirect_away_from_a_rejected_id():
    assert not M.follow("W2963808661", "https://openalex.org/W2773523653")
    assert M.follow("W2963808661", "https://openalex.org/W2963808661")     # not a redirect
    assert M.follow("W1819662813", "https://openalex.org/W3123374861")     # a good merge is followed


def test_resolve_missing_never_follows_or_calls_for_a_rejected_id():
    calls = []

    class C:
        def _request(self, *, path, params, endpoint_label):
            w = path.rsplit("/", 1)[-1]
            calls.append(w)
            return {"body": {"id": f"https://openalex.org/{BAD.get(w, 'N' + w)}", "title": "other work",
                             "is_retracted": True}}
    rec = {"not_found_in_openalex": ["W2963808661", "W4308902180", "W1"], "retracted": {}}
    r = rx.resolve_missing(C(), rec, {"W2963808661": ["ml-fairness"], "W1": ["a"]})
    assert calls == ["W1"]
    assert set(r["merge_rejected"]) == set(BAD) and set(r["merged"]) == {"W1"}
    assert r["merge_rejected"]["W2963808661"]["libraries"] == ["ml-fairness"]
    # even a stale record claiming a retracted merge target never flags a rejected id
    rec["resolved"] = {"merged": {w: {"into": t, "is_retracted": True} for w, t in BAD.items()}}
    assert all(rx.flag_for(w, rec) is None for w in BAD)


@respx.mock
def test_get_by_id_keeps_ours_when_openalex_redirects_a_rejected_id(monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "TEST-KEY")
    from backend.app import config as cfg
    cfg.get_settings.cache_clear()

    def work(wid, title):
        return {"id": f"https://openalex.org/{wid}", "title": title, "publication_year": 2020,
                "authorships": [], "referenced_works": [], "open_access": {"is_oa": False}}
    respx.get(f"{OPENALEX_BASE}/works/W2963808661").mock(
        return_value=httpx.Response(200, json=work("W2773523653", "Fairness in Machine Learning")))
    respx.get(f"{OPENALEX_BASE}/works/W1819662813").mock(
        return_value=httpx.Response(200, json=work("W3123374861", "Big Data's Disparate Impact")))
    with OpenAlexClient() as c:
        assert c.get_by_id("openalex:W2963808661") is None          # refused: a different work
        assert c.get_by_id("W1819662813").id == "openalex:W3123374861"   # a good merge still followed


def test_our_original_metadata_is_what_the_library_and_site_show():
    rej = M.rejected()
    pre = {e["wid"]: e for e in json.loads((REPO_ROOT / "data/domains/ml-fairness/prelabelled.json")
                                           .read_text())["entries"]}
    pub = REPO_ROOT / "frontend/public/data/library/ml-fairness/paper"
    for w, r in rej.items():
        assert pre[w]["title"] == r["ours"], w
        assert json.loads((pub / f"{w}.json").read_text())["title"] == r["ours"], w
    rec = rx.load()["resolved"]
    assert set(rec["merge_rejected"]) == set(rej) and not set(rec["merged"]) & set(rej)
