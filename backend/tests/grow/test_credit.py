"""The provider refuses for lack of credit (or our money rule says stop) in the
middle of a weekly run: paid steps stop cleanly, nothing paid for is lost, the
free steps and the publish go on, and the site and the Issue say what happened."""
import datetime as dt
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS

import httpx
import pytest

from backend.app.extraction.llm_client import DailyQuotaError
from backend.app.extraction.spend_gate import SpendGateRefused
from backend.app.extraction.spend_ledger import SpendCapExceededError
from backend.app.grow import core, credit, home

REPO = Path(__file__).resolve().parents[3]
REF = dt.date(2026, 12, 28)
SLUG = "ego-depletion"


def _http(code: int, message: str, status: str = "RESOURCE_EXHAUSTED") -> httpx.HTTPStatusError:
    req = httpx.Request("POST", "https://example.test/v1:embed", params={"key": "SECRET-KEY"})
    resp = httpx.Response(code, request=req, json={"error": {"code": code, "message": message, "status": status}})
    return httpx.HTTPStatusError(f"Client error '{code}' for url '{req.url}'", request=req, response=resp)


class _SDKError(Exception):
    """Shaped like anthropic.APIStatusError: status_code, response and body."""
    def __init__(self, code, etype, message):
        super().__init__(f"Error code: {code}")
        self.status_code, self.body = code, {"type": "error", "error": {"type": etype, "message": message}}
        self.response = httpx.Response(code, request=httpx.Request("POST", "https://example.test"), json=self.body)


NO_CREDIT = [
    _http(429, "Your prepayment credits are depleted. Please go to AI Studio to manage your project and billing."),
    _http(402, "Your prepayment credits are depleted."),
    _http(429, "Your project has exceeded its monthly spending cap. Please go to AI Studio."),
    _http(400, "Gemini API free tier is not available in your country. Please enable billing on your project.",
          "FAILED_PRECONDITION"),
    _SDKError(400, "invalid_request_error", "Your credit balance is too low to access the Anthropic API. Please go to "
              "Plans & Billing to upgrade or purchase credits."),
    _SDKError(400, "invalid_request_error", "You have reached your specified API usage limits. You will regain access "
              "on 2027-01-01 at 00:00 UTC."),
    _SDKError(402, "billing_error", "There's an issue with your billing or payment information."),
    DailyQuotaError("PerDay quota"),
]
ORDINARY = [
    _http(429, "You exceeded your current quota, please check your plan and billing details. "
               "Quota exceeded for metric: generate_content_requests_per_minute, limit: 1000. Please retry in 12s."),
    _http(503, "The model is overloaded. Please try again later.", "UNAVAILABLE"),
    _http(400, "Request payload size exceeds the limit.", "INVALID_ARGUMENT"),
    _http(403, "Permission denied.", "PERMISSION_DENIED"),
    _SDKError(429, "rate_limit_error", "This request would exceed your organization's rate limit of 50 requests per minute"),
    _SDKError(529, "overloaded_error", "Overloaded"),
    httpx.ReadTimeout("slow"), RuntimeError("credits are depleted (not an answer from a provider)"),
]


@pytest.mark.parametrize("e", NO_CREDIT, ids=lambda e: str(e)[:40])
def test_an_empty_account_is_recognised(e):
    why = credit.refusal(e)
    assert why and "SECRET-KEY" not in why and "http" not in why


@pytest.mark.parametrize("e", ORDINARY, ids=lambda e: str(e)[:40])
def test_a_rate_limit_or_an_outage_is_not_an_empty_account(e):
    assert credit.refusal(e) is None and core.money_error(e) is None


class _Paid:
    def __init__(self, fail=None):
        self.fail, self.calls, self.BATCH = fail, [], 7

    def _go(self, name):
        self.calls.append(name)
        if self.fail:
            raise self.fail
        return name

    def submit(self, *a, **k): return self._go("submit")
    def embed(self, *a): return self._go("embed")
    def generate(self, *a, **k): return self._go("generate")
    def poll(self, *a): return "polled"


def test_after_a_refusal_that_provider_is_not_called_again_but_paid_batches_still_answer():
    g, h = _Paid(NO_CREDIT[0]), _Paid()
    cl = credit.wrap(core.Clients(openalex=None, batch=g, embed=_Paid(), llm=_Paid(), fulltext=None, haiku=h))
    with pytest.raises(SpendCapExceededError) as e:
        cl.batch.submit({}, display_name="x")
    assert "SECRET-KEY" not in str(e.value) and e.value.__cause__ is None
    for call in (lambda: cl.batch.submit({}), lambda: cl.embed.embed([]), lambda: cl.llm.generate("p")):
        with pytest.raises(credit.ProviderRefused):
            call()
    assert g.calls == ["submit"]                                  # one refused call, then none
    assert cl.batch.poll("b") == "polled" and cl.embed.BATCH == 7
    assert cl.haiku.submit({}) == "submit" and list(cl.purse.refused) == ["gemini"]     # the other account is separate


def test_a_refusal_while_waiting_for_a_paid_batch_names_the_provider():
    class B(_Paid):
        def poll(self, *a):
            return self._go("poll")
    g = B(NO_CREDIT[0])
    cl = credit.wrap(core.Clients(openalex=None, batch=g, embed=None, llm=None, fulltext=None))
    for _ in range(2):
        with pytest.raises(credit.ProviderRefused):
            cl.batch.poll("b")
    assert g.calls == ["poll", "poll"] and list(cl.purse.refused) == ["gemini"]     # still asked: it was paid for
    with pytest.raises(credit.ProviderRefused):
        cl.batch.submit({})
    assert g.calls == ["poll", "poll"]


def test_the_mock_provider_refuses_the_way_the_end_to_end_test_needs(monkeypatch, tmp_path):
    from backend.app.grow.mocks import MockBatch, MockLLM
    bid = MockBatch(tmp_path).submit({"k": "p"}, display_name="researchmap-grow-x")
    cl = credit.wrap(core.Clients(openalex=None, batch=MockBatch(tmp_path), embed=None, llm=MockLLM(), fulltext=None))
    monkeypatch.setenv("GROW_MOCK_FAIL", "credit")
    for call in (lambda: cl.llm.generate("p"), lambda: cl.batch.submit({"k": "p"}, display_name="x")):
        with pytest.raises(credit.ProviderRefused):
            call()
    assert cl.batch.poll(bid).succeeded and len(list(tmp_path.glob("*.json"))) == 1


def test_an_ordinary_error_passes_through_the_guard_unchanged():
    cl = credit.wrap(core.Clients(openalex=None, batch=None, embed=_Paid(ORDINARY[0]), llm=None, fulltext=None))
    with pytest.raises(httpx.HTTPStatusError):
        cl.embed.embed([])
    assert cl.purse.refused == {}


def test_a_refusal_is_not_retried():
    n = []

    def refuse():
        n.append(1)
        raise NO_CREDIT[0]
    with pytest.raises(httpx.HTTPStatusError):
        core.with_retry(refuse, base_s=0)
    assert n == [1]


# ---- papers that are read but cannot be indexed wait off the site -----------

@pytest.fixture
def library(tmp_path, monkeypatch):
    """Two papers on the site, one new paper indexed, one new paper not indexed."""
    from backend.app.corpus import multi_domain_reason as R
    d = tmp_path / SLUG
    (d / "grow").mkdir(parents=True)
    entries = [{"wid": w, "title": f"Paper {w}", "added_on": "2026-12-21"} for w in ("W1", "W2", "W3", "W4")]
    (d / "prelabelled.json").write_text(json.dumps({"entries": entries, "n_kept": 4}))
    exts = {w: NS(paper_id=f"openalex:{w}", claims=[NS(id=f"{w}:c1", text="t")]) for w in ("W1", "W2", "W3", "W4")}
    vectors = d / "vectors.json"
    vectors.write_text(json.dumps({R._claim_seed(f"{w}:c1", "t"): [0.1] for w in ("W2", "W3")}))     # W1, W4: none
    monkeypatch.setattr(core, "domains_dir", lambda: tmp_path)
    monkeypatch.setattr(R, "_embedding_cache_path", lambda slug: vectors)
    monkeypatch.setattr(R, "load_extractions", lambda slug: [
        exts[e["wid"]] for e in json.loads((d / "prelabelled.json").read_text())["entries"]])
    return d


def _wids(d):
    return [e["wid"] for e in json.loads((d / "prelabelled.json").read_text())["entries"]]


def test_unindexed_new_papers_wait_and_come_back(library):
    moved = core.hold_waiting(SLUG, published={"W1", "W2"}, ref=REF)
    assert [e["wid"] for e in moved] == ["W4"]                     # W1 is on the site: never moved
    assert _wids(library) == ["W1", "W2", "W3"] and [e["wid"] for e in core.waiting(SLUG)] == ["W4"]
    assert core.hold_waiting(SLUG, published={"W1", "W2"}, ref=REF) == []
    back = core.release_waiting(SLUG, ref=REF + dt.timedelta(weeks=1))
    assert [e["added_on"] for e in back] == ["2027-01-04"]         # the day it really joins
    assert _wids(library) == ["W1", "W2", "W3", "W4"] and core.waiting(SLUG) == []
    assert core.release_waiting(SLUG, ref=REF) == []


def test_what_is_held_is_exactly_what_the_free_rebuild_refuses(library):
    """claim_vectors() raises on a claim with no saved vector: with the unindexed paper set aside it must pass."""
    from backend.app.corpus import multi_domain_reason as R
    from backend.app.reasoning import library_corpus as L
    vec = library / "vectors.json"
    vec.write_text(json.dumps({**json.loads(vec.read_text()), R._claim_seed("W1:c1", "t"): [0.1]}))

    def corpus():
        return NS(extractions={e.paper_id: e for e in R.load_extractions(SLUG)})
    with pytest.raises(RuntimeError, match="no cached embedding"):
        L.claim_vectors(SLUG, corpus())
    core.hold_waiting(SLUG, published={"W1", "W2"}, ref=REF)
    assert len(L.claim_vectors(SLUG, corpus())[0]) == 3


def test_a_waiting_paper_is_never_added_or_bought_twice(library, monkeypatch):
    core.hold_waiting(SLUG, published={"W1", "W2"}, ref=REF)
    monkeypatch.setattr("backend.app.corpus.records.append", lambda slug, recs: None)
    monkeypatch.setattr("backend.app.grow.scope.core_scope", lambda *a: (True, ""))
    assert core.add_to_library(SLUG, [({"wid": "W4", "title": "Paper W4"}, {})], ref=REF) == []
    assert core.add_to_library(SLUG, [({"wid": "W5", "title": "x", "added_on": "2026-12-21"}, {})], ref=REF) == ["W5"]
    assert json.loads((library / "prelabelled.json").read_text())["entries"][-1]["added_on"] == REF.isoformat()
    src = (REPO / "backend/app/grow/core.py").read_text()
    sel = src[src.index("def select("):src.index("def _prompt_for(")]
    assert 'known_wids |= {e["wid"] for e in waiting(slug)}' in sel


# ---- the follow-on checks ----------------------------------------------------

def _stub_followon(monkeypatch, tmp_path, *, embed=None, halted=None, calls=0, fw_state=False):
    from backend.app.corpus import multi_domain_reason as R
    from backend.app.corpus import multi_domain_reason_incremental as RI
    from backend.app.reasoning import library_corpus as L
    from backend.app.reasoning import run_library_scorers as S
    monkeypatch.setattr(core, "domains_dir", lambda: tmp_path)
    ran = []

    def embed_claims(slug, **k):
        if embed:
            raise embed
    monkeypatch.setattr(L, "embed_claims", embed_claims)
    monkeypatch.setattr(R, "load_extractions", lambda s: [])
    monkeypatch.setattr(R, "compute_shortlist", lambda *a, **k: [NS(from_claim_id=str(i), to_claim_id="b") for i in range(5)])
    monkeypatch.setattr(R, "load_classified_keys", lambda s: set())
    monkeypatch.setattr(R, "classify_pairs", lambda s, e, todo, llm: ran.append("classify") or {
        "stats": {"calls": calls if halted else len(todo)}, "halted": halted})
    monkeypatch.setattr(RI, "write_coverage", lambda *a, **k: ran.append("coverage"))
    monkeypatch.setattr(L, "embed_future_work", lambda s, dry_run, client=None: ran.append(f"fw_embed dry={dry_run}") or
                        {"to_embed": 3, "projected_inr": 0.01})
    for stage in ("fw_match", "hole_confirm"):
        (tmp_path / f"{stage}.json").unlink(missing_ok=True)
    if fw_state:
        (tmp_path / "fw_match.json").write_text(json.dumps({"batch_id": "batches/paid-1"}))
    monkeypatch.setattr(S, "_state", lambda s, stage: tmp_path / f"{stage}.json")
    monkeypatch.setattr(S, "fwmatch", lambda s, dry_run, **k: ran.append(f"fw dry={dry_run}") or
                        {"to_classify": 2, "left_unchecked": 0, "projected_inr": 0.01})
    monkeypatch.setattr(S, "confirm", lambda s, dry_run, **k: ran.append(f"confirm dry={dry_run}") or
                        {"to_confirm": 1, "projected_inr": 0.01})
    return ran


CL = NS(embed=None, llm=object(), batch=None)


@pytest.mark.parametrize("err", [credit.ProviderRefused("gemini", "no credit left (429)"),
                                 SpendGateRefused("stage x: exceeds remaining")], ids=["provider", "money rule"])
def test_refused_at_the_embedding_new_papers_are_held_and_no_paid_step_starts(monkeypatch, tmp_path, err):
    ran, held, b = _stub_followon(monkeypatch, tmp_path, embed=err), [], core.Budget(25.0)
    out = core.followon(SLUG, CL, b, hold=held.append)
    assert held == [SLUG] and str(err) in out["money_refused"]
    assert "classify" not in ran and not [x for x in ran if x.endswith("dry=False")] and b.committed == 0
    assert out["disagreement_unchecked_pairs"] == 5 and "coverage" in ran
    assert core.followon_owed(out)                                # owed, so it goes first next week


def test_a_batch_already_paid_for_is_collected_even_after_a_refusal(monkeypatch, tmp_path):
    ran = _stub_followon(monkeypatch, tmp_path, embed=credit.ProviderRefused("gemini", "x"), fw_state=True)
    core.followon(SLUG, CL, core.Budget(25.0), hold=lambda s: None)
    assert "fw dry=False" in ran and "confirm dry=False" not in ran


def test_refused_halfway_through_the_checks_keeps_what_was_checked(monkeypatch, tmp_path):
    _stub_followon(monkeypatch, tmp_path, halted="spend cap: Gemini (Google) refused: no credit left (429)", calls=2)
    b = core.Budget(25.0)
    out = core.followon(SLUG, CL, b)
    assert out["disagreement"]["classified"] == 2 and out["disagreement_unchecked_pairs"] == 3
    assert out["money_refused"] and out["fw_match"].startswith("skipped") and out["confirm"].startswith("skipped")
    assert len(b.lines) == 1 and b.committed > 0                  # the two checks that were made


def test_a_dead_follow_on_batch_is_retired_not_retried_forever(monkeypatch, tmp_path):
    from backend.app.reasoning import run_library_scorers as S
    ran = _stub_followon(monkeypatch, tmp_path, fw_state=True)

    def fw(s, dry_run, **k):
        if not dry_run:
            raise RuntimeError("batch batches/paid-1 ended BATCH_STATE_EXPIRED")
        return {"to_classify": 2, "left_unchecked": 0, "projected_inr": 0.01}
    monkeypatch.setattr(S, "fwmatch", fw)
    out = core.followon(SLUG, CL, core.Budget(25.0))
    assert "EXPIRED" in out["fw_match"] and not (tmp_path / "fw_match.json").exists() and "confirm dry=False" in ran
    assert (tmp_path / SLUG / "grow" / "history" / "fw_match-paid-1.json").exists()


def test_other_errors_in_the_checks_still_stop_the_run(monkeypatch, tmp_path):
    _stub_followon(monkeypatch, tmp_path, embed=RuntimeError("disk full"))
    with pytest.raises(RuntimeError, match="disk full"):
        core.followon(SLUG, CL, core.Budget(25.0))


def test_sync_reading_stops_at_the_refusal_and_keeps_what_was_read(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "domains_dir", lambda: tmp_path)
    monkeypatch.setattr("backend.app.extraction.spend_gate.preflight", lambda **k: None)
    monkeypatch.setattr(core, "add_to_library", lambda slug, pairs, **k: [e["wid"] for e, _r in pairs])
    seen = []

    def one(it, cl, **k):
        seen.append(it["entry"]["wid"])
        if len(seen) == 3:
            raise credit.ProviderRefused("gemini", "no credit left (429)")
        return "ok"
    monkeypatch.setattr(core, "_sync_one", one)
    items = [{"entry": {"wid": f"W{i}", "title": f"T{i}"}, "record": {}, "src": "abstract", "inr": 0.1} for i in range(5)]
    r = core.extract_sync(SLUG, None, core.Budget(25.0), items, ref=REF)
    assert r["added"] == ["openalex:W0", "openalex:W1"] and r["submitted"] == 2 and "no credit left" in r["money_refused"]
    assert len(seen) == 3 and not core.inflight_path(SLUG).exists()


# ---- the dates the site may give ----------------------------------------------

def _site_root(tmp_path):
    d = tmp_path / "data" / "domains" / "a" / "grow" / "history"
    d.mkdir(parents=True)
    (tmp_path / "data/grow").mkdir()
    (tmp_path / "config").mkdir()
    (tmp_path / "data/domains/a/prelabelled.json").write_text(json.dumps({"entries": [
        {"wid": "W1"}, {"wid": "W2", "added_on": "2026-12-07"}]}))
    (d / "x.json").write_text(json.dumps({"outcome": {"collected_on": "2026-12-14", "added": ["openalex:W2"]}}))
    # collected later, but its paper is waiting: it is not in the library
    (d / "y.json").write_text(json.dumps({"outcome": {"collected_on": "2026-12-28", "added": ["openalex:W9"]}}))
    (tmp_path / "data/grow/runs.json").write_text(json.dumps({"runs": [
        {"label": "2026-12-21", "searched_on": "2026-12-21"}, {"label": "2026-12-28"}]}))
    (tmp_path / "config/flagship.json").write_text(json.dumps({"home": ["QAAAAAAA"]}))
    return tmp_path


def test_home_dates_come_from_what_happened_not_from_a_run_having_started(tmp_path):
    out = home.build(_site_root(tmp_path), ["a"])
    assert out["papers_added_on"] == "2026-12-14" and out["searched_on"] == "2026-12-21"
    assert out["corrections_checked_on"] is None and out["flagship"] == ["QAAAAAAA"]


def test_a_corrections_check_with_errors_gives_no_date(tmp_path):
    root = _site_root(tmp_path)
    (root / "data/corrections").mkdir()
    p = root / "data/corrections/state.json"
    p.write_text(json.dumps({"checked_on": "2026-12-28", "errors": 2}))
    assert home.build(root, ["a"])["corrections_checked_on"] is None
    p.write_text(json.dumps({"checked_on": "2026-12-28", "errors": 0}))
    assert home.build(root, ["a"])["corrections_checked_on"] == "2026-12-28"


# ---- the whole run -------------------------------------------------------------

def _rw():
    spec = importlib.util.spec_from_file_location("run_weekly_credit", REPO / "tools" / "grow" / "run_weekly.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def run(monkeypatch, tmp_path):
    """run_weekly.main() with every slow or outside step replaced by a recorder."""
    rw, did, posted = _rw(), [], {}
    from backend.app.extraction import money
    from backend.app.grow import clients, queued
    cl = NS(purse=credit.Purse(), haiku=None, mock=True, openalex=None)
    monkeypatch.setenv("GROW_DATE", REF.isoformat())
    monkeypatch.setenv("GROW_EVENT", "schedule")
    monkeypatch.setenv("GROW_LIVE_WAIT_S", "0")
    monkeypatch.setenv("GROW_DEADLINE_TS", "0")
    monkeypatch.setattr(rw, "_ON_MAIN_BRANCHES", [])
    monkeypatch.setattr(rw, "ROOT", tmp_path)
    for name, val in {
            "guards": lambda: None, "paused": lambda: False, "run_label": lambda d: d, "record_run": lambda d: None,
            "preflight_checks": lambda: [{"gate": "preflight", "ok": True, "tail": "", "failed": []}],
            "_reset_rest": lambda: None, "browser_ok": lambda: True, "items_snapshot": lambda: {},
            "site_papers": lambda: {SLUG: {"W1"}}, "ledger_inr": lambda: (10.0, 100.0), "anthropic_inr": lambda: 0.0,
            "checkpoint": lambda d, w: did.append("checkpoint"), "corrections_step": lambda: did.append("corrections") or "c",
            "retractions_step": lambda: did.append("retractions") or "r", "regenerate": lambda: did.append("regenerate"),
            "changelog": lambda d, lines: did.append(("changelog", lines)), "fingerprint": lambda *a: None,
            "gates": lambda **k: [{"gate": "all", "ok": True, "tail": "", "failed": []}],
            "publish_main": lambda d: did.append("publish") or "a" * 40, "registry_queued": lambda: [{"slug": "next-lib"}],
            "publish_bookkeeping": lambda *a, **k: did.append("bookkeeping"), "_record_resolved": lambda *a: None,
            "sh": lambda *a, **k: NS(returncode=0, stdout="", stderr=""), "record_searched": lambda *a: did.append("searched"),
            "plan_phase2": lambda *a, **k: did.append("plan") or {
                "target": 2, "mode": "batch", "shares": {}, "planned": 2, "projected_inr": 1.0, "projected_other_inr": 2.0,
                "openalex_calls": 1, "openalex_limit": 9, "funnels": {}, "picked": {},
                "_order": ["lib-a", "lib-b"], "_picked": {"lib-a": [1], "lib-b": [1]},
                "_prepared": {s: {"items": [1], "candidates": 1, "dropped": {}, "funnel": {"seen": 1}}
                              for s in ("lib-a", "lib-b")}}}.items():
        monkeypatch.setattr(rw, name, val)
    monkeypatch.setattr(rw.issues, "upsert", lambda t, body, labels: posted.update(title=t, body=body, labels=labels))
    monkeypatch.setattr(money, "status", lambda *a, **k: {"run_budget_inr": 25.0, "remaining_inr": 90.0, "ceiling_inr": 100,
                                                          "available_inr": 90.0, "ledger_inr": 10.0})
    monkeypatch.setattr(money, "pending_inr", lambda: 0.0)
    monkeypatch.setattr(clients, "make_clients", lambda: cl)
    monkeypatch.setattr(queued, "building", lambda: [])
    monkeypatch.setattr(core, "grow_slugs", lambda: (SLUG,))
    monkeypatch.setattr(core, "finish_inflight", lambda s, ref: None)
    monkeypatch.setattr(core, "release_waiting", lambda s, ref: [])
    monkeypatch.setattr(core, "fair_order", lambda slugs, kind, **k: list(slugs))
    monkeypatch.setattr(core, "record_fairness", lambda *a, **k: None)
    monkeypatch.setattr(core, "collect", lambda s, c, ref: {
        "slug": s, "status": "collected", "added": ["openalex:W8", "openalex:W9"], "added_titles": ["Eight", "Nine"],
        "failed": []})
    monkeypatch.setattr(core, "hold_waiting", lambda s, published, ref: [])
    monkeypatch.setattr(core, "followon", lambda s, c, b, hold=None: {"slug": s})
    return NS(rw=rw, cl=cl, did=did, posted=posted, mp=monkeypatch)


def test_refused_in_the_follow_on_checks_the_run_still_publishes_and_says_so(run):
    held = [[{"wid": "W9", "title": "Nine"}]]

    def followon(slug, cl, b, hold=None):
        run.mp.setattr(core, "hold_waiting", lambda s, published, ref: held.pop() if held else [])
        hold(slug)
        raise_ = cl.purse.refuse("gemini", "no credit left (429)")
        return {"slug": slug, "money_refused": str(raise_), "disagreement_unchecked_pairs": 4}
    run.mp.setattr(core, "followon", followon)
    assert run.rw.main() == 0
    body = run.posted["body"]
    first = body.splitlines()[0]
    assert first.startswith("**Status:** published") and "OUT OF CREDIT" in first and "needs-action" in run.posted["labels"]
    sec = body[body.index("## Skipped for lack of money"):body.index("## Money")]
    assert "1 paper(s) read but not on the site yet" in sec and "Nine" in sec and "4 pairs of claims" in sec
    assert "none searched for" in sec and "next-lib" in sec and "Google AI Studio" in body and "not a site failure" in body
    assert f"- {SLUG}: 1 added" in body
    assert any(x[0] == "changelog" and f"{SLUG}: 1 papers added" in x[1] for x in run.did if isinstance(x, tuple))
    order = [x for x in run.did if isinstance(x, str)]
    assert "plan" not in order and "searched" not in order       # no new search claimed, nothing new bought
    assert order.index("corrections") < order.index("retractions") < order.index("regenerate") < order.index("publish")


def test_refused_while_submitting_no_other_library_is_tried(run):
    tried = []

    def submit(slug, cl, b, items, ref):
        tried.append(slug)
        raise cl.purse.refuse("anthropic", "no credit left (400)")
    run.mp.setattr(core, "submit", submit)
    run.mp.setattr(run.rw, "registry_queued", lambda: [])
    assert run.rw.main() == 0
    body = run.posted["body"]
    assert tried == ["lib-a"] and "OUT OF CREDIT" in body.splitlines()[0]
    assert "Claude Console" in body and "Google AI Studio" not in body
    assert "lib-a: new papers found but not sent" in body and "lib-b: new papers found but not sent" in body
    assert f"- {SLUG}: 2 added" in body and "publish" in run.did


def test_our_own_money_rule_keeps_its_name_and_its_advice(run):
    run.mp.setattr(core, "followon", lambda s, c, b, hold=None: {"slug": s, "money_refused": "stage x: exceeds remaining"})
    assert run.rw.main() == 0
    body = run.posted["body"]
    assert "BUDGET EXHAUSTED" in body.splitlines()[0] and "console_spent_inr" in body and "OUT OF CREDIT" not in body
    assert "## Skipped for lack of money" in body


def test_refused_while_collecting_the_paid_batch_waits(run, tmp_path):
    p = tmp_path / "pending.json"
    p.write_text(json.dumps({"provider": "gemini"}))
    run.mp.setattr(core, "pending_path", lambda s: p)
    run.mp.setattr(core, "collect", lambda *a, **k: (_ for _ in ()).throw(NO_CREDIT[0]))
    assert run.rw.main() == 0
    assert "its batch waits, already paid for" in run.posted["body"] and "SECRET-KEY" not in run.posted["body"]
    assert p.exists() and "publish" in run.did and "plan" not in run.did


def test_an_account_found_empty_at_the_start_buys_no_new_papers(run):
    run.cl.purse.refuse("gemini", "no credit left (429)")
    assert run.rw.main() == 0
    assert "plan" not in run.did and "OUT OF CREDIT" in run.posted["body"].splitlines()[0] and "publish" in run.did


def test_a_normal_run_has_no_money_section_and_records_its_search(run):
    run.mp.setattr(core, "submit", lambda s, c, b, items, ref: {"slug": s, "submitted": 1, "projected_inr": 0.5})
    run.mp.setattr(run.rw, "registry_queued", lambda: [])
    assert run.rw.main() == 0
    assert "Skipped for lack of money" not in run.posted["body"] and "searched" in run.did
    assert "needs-action" not in run.posted["labels"]


def test_an_incomplete_retraction_check_never_replaces_the_last_complete_one(monkeypatch, tmp_path):
    from backend.app.corpus import retractions as R
    from backend.app.ingestion import openalex
    monkeypatch.delenv("GROW_MOCK", raising=False)       # the check itself is under test, also inside a mock run
    rw, rec = _rw(), tmp_path / "retractions.json"
    rec.write_text(json.dumps({"retracted": {"W1": {}}, "checked_on": "2026-12-08",
                               "resolved": {"merged": {"W2": {"into": "W3", "is_retracted": True}}}}))
    monkeypatch.setattr(R, "RECORD", rec)
    monkeypatch.setattr(R, "library_papers", lambda: {"a": [f"W{i}" for i in range(1, 21)]})
    answer = {"n": 5}

    class OA:
        def __enter__(self): return self
        def __exit__(self, *a): return None
        def _request(self, *, path, params, endpoint_label):
            if path != "/works":
                raise RuntimeError("down")
            return {"body": {"results": [{"id": f"https://openalex.org/W{i}", "is_retracted": i == 1, "title": "t"}
                                         for i in range(1, 21) if i != 2][:answer["n"]]}}
    monkeypatch.setattr(openalex, "OpenAlexClient", OA)
    before = rec.read_text()
    assert "incomplete" in rw.retractions_step() and rec.read_text() == before
    answer["n"] = 20
    assert "20 papers, 1 flagged" in rw.retractions_step()
    new = json.loads(rec.read_text())
    assert new["checked_on"] != "2026-12-08" and new["resolved"]["merged"]["W2"]["is_retracted"]   # known flag kept
    assert R.flag_for("W2", new)
