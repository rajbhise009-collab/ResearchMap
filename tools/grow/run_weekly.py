"""Weekly growth run (called by .github/workflows/weekly-grow.yml).

  python tools/grow/run_weekly.py

Order: guards → preflight → SELF-RECOVERY (an earlier failed run whose paid
data is on main: regenerate on main, every gate, publish; zero API cost; if
it still fails, no new paid work this run) → Phase 1 collect + follow-on
checks → regenerate site data → Phase 2 submit → a queued library (money
rule, one per run, only after a free dry run of its build passes every
gate) → release fingerprint + changelog → publish gates →
  all pass: commit to main, push (fast-forward), live check after a wait
  any fail: commit to branch grow/<date>, push it, publish nothing to main
→ ONE Issue per run ("Weekly grow — <date>"), opened or updated.

Clean stops (missing secret, lifetime ceiling, model unavailable, OpenAlex
or Gemini errors, an unmerged grow/* branch): nothing reaches main. If the
run had already changed bookkeeping (ledger, batch state), that work goes to
grow/<date> so no recorded spend is ever lost, and later runs refuse to
spend until that branch is merged or deleted.

Pushes to main are retried with backoff on network errors; when main moved
underneath (the owner pushed), the run fetches, re-applies its own data on
the new main, regenerates, reruns every gate and retries (at most 3), never
forcing.

Environment: WEEKLY_BUDGET_INR (default 25), NEXT_PUBLIC_SITE_URL (default:
siteUrl in frontend/site.config.json), GROW_DATE (override, tests),
GROW_LIVE_WAIT_S (default 300), GROW_MOCK=1 (offline test: mocked clients;
refuses any remote that is not a local path), GROW_ISSUE_DIR (tests).
Secrets OPENALEX_API_KEY / GEMINI_API_KEY are read from the environment and
never printed; every message is passed through `redact`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "grow"))

import issues  # noqa: E402

_upsert = issues.upsert


def _upsert_marked(title: str, body: str, labels: list[str]) -> str:
    """Every Issue this run writes also drops a marker, so the workflow's
    failure step knows the run reported for itself (and never overwrites
    that report)."""
    out = _upsert(title, body, labels)
    m = os.environ.get("GROW_ISSUE_MARKER")
    if m:
        Path(m).write_text(title)
    return out


issues.upsert = _upsert_marked

PY = sys.executable
FE = ROOT / "frontend"
DATA = FE / "public" / "data"
sys.path.insert(0, str(ROOT / "tools"))
from site_url import site_url, vercel_host  # noqa: E402   (frontend/site.config.json)

SITE = site_url()
MOCK = os.environ.get("GROW_MOCK") == "1"
INFRA_BROWSER = "infrastructure: could not install test browser"
BROWSER_HOLD = (f"{INFRA_BROWSER} (the runner's Chromium install failed after retries). Batches already paid "
                "for were collected and committed; nothing new was started. The browser gates could not run, "
                "so this run's data waits on a grow/<date> branch and the next run republishes it (self-recovery). "
                "Not a site failure. Without a browser the share images are not regenerated either, so the "
                "consistency checks (production build, full tests, consistency script) report share-image "
                "mismatches; any other failure below is real.")


def browser_ok() -> bool:
    """False when the workflow could not install the test browser
    (GROW_BROWSER_OK, from tools/ci/install_browser.py, is not "true"; empty
    if that step crashed). Unset (local runs, tests): available."""
    return os.environ.get("GROW_BROWSER_OK", "true").lower() == "true"


def infra_only(gate_res: list[dict] | None) -> bool:
    """Every failed gate failed only because the test browser was missing."""
    bad = [g for g in gate_res or [] if not g["ok"]]
    return bool(bad) and all(g.get("infra") for g in bad)
LOG: list[str] = []


def redact(text: str) -> str:
    text = str(text)
    for k in ("OPENALEX_API_KEY", "GEMINI_API_KEY", "RESEARCHMAP_ANTHROPIC_KEY", "RESEARCHMAP_TOKENPASS_KEY",
              "GH_TOKEN", "GITHUB_TOKEN"):
        v = os.environ.get(k)
        if v and len(v) > 4:
            text = text.replace(v, "***")
    return re.sub(r"(?i)\b(api_key|key|token)=[^&\s'\"]+", r"\1=***", text)


def say(msg: str) -> None:
    msg = redact(msg)
    LOG.append(msg)
    print(msg, flush=True)


SECRET_ENV = ("GEMINI_API_KEY", "OPENALEX_API_KEY", "ANTHROPIC_API_KEY", "RESEARCHMAP_ANTHROPIC_KEY",
              "RESEARCHMAP_TOKENPASS_KEY", "SEMANTIC_SCHOLAR_API_KEY",
              "GH_TOKEN", "GITHUB_TOKEN")


def _in_tests() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST"))


def _no_git_writes_in_tests(what: str) -> None:
    """Commits, pushes, checkouts and cleans never run inside a test process:
    there ROOT is the developer's working tree (a test once reached the
    error path and reset it). Tests patch these functions instead."""
    if _in_tests():
        raise RuntimeError(f"run_weekly.{what}: refusing to write to git inside pytest")


def sh(cmd: list[str], *, cwd: Path | None = None, check: bool = True, timeout: int | None = None,
       env: dict | None = None, no_secrets: bool = False) -> subprocess.CompletedProcess:
    """no_secrets: the child gets no credentials and no run controls (tests,
    builds and gates never need them)."""
    full = {**os.environ, **(env or {})}
    if no_secrets:
        for k in (*SECRET_ENV, "GROW_EVENT", "GROW_RUN_BUDGET_INR", "GROW_BUILD_QUEUED", "GROW_GATES_ONLY",
                  "GROW_REPUBLISH"):
            full.pop(k, None)
    r = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True, timeout=timeout, env=full)
    if check and r.returncode != 0:
        raise RuntimeError(redact(f"{' '.join(cmd[:4])} exited {r.returncode}: "
                                  f"{(r.stderr or r.stdout).strip()[-600:]}"))
    return r


def git(*a: str, check: bool = True) -> str:
    return sh(["git", *a], check=check).stdout.strip()


# ---------------------------------------------------------------------------

def guards() -> str | None:
    """Clean checkout and (mock) local remote are required. An unmerged
    grow/* branch (a failed publish gate) does not stop the run: it only
    suppresses NEW spending until the owner merges or deletes it. Returns
    that reason, or None."""
    from backend.app.grow.core import GrowStop
    if git("status", "--porcelain"):
        raise GrowStop("the checkout is not clean", "Re-run the workflow; if it repeats, look at the run log.")
    url = git("remote", "get-url", "origin")
    if MOCK and not (url.startswith("/") or url.startswith("file:")):
        raise GrowStop("mock run against a real remote", "Mock runs may only push to a local test remote.")
    heads = git("ls-remote", "--heads", "origin", "grow/*")
    _REMOTE_GROW[:] = [ln.split()[1].split("refs/heads/", 1)[-1] for ln in heads.splitlines() if ln.strip()]
    resolved = _resolved_branches()
    names = []
    for ln in heads.splitlines():
        sha, ref = ln.split()
        name = ref.split("refs/heads/", 1)[-1]
        merged = sh(["git", "merge-base", "--is-ancestor", sha, "HEAD"], check=False).returncode == 0
        if name in resolved or merged:
            continue
        state, files = branch_data_state(name)
        if state == "recoverable":
            # paid data only on that branch, and main has not touched those
            # files since: bring it to main now (nothing paid is stranded)
            git("checkout", f"origin/{name}", "--", *files)
            publish_bookkeeping(_today(), f"weekly grow: data recovered from {name}", keep_rest=True)
            state = "on_main"
        if state == "on_main":
            # its paid data is on main; its site files are regenerated by
            # this run (and recorded as resolved when this run publishes)
            _ON_MAIN_BRANCHES.append(name)
            continue
        names.append(name)
    if names:
        return (f"an earlier run's branch {', '.join(names)} holds paid data that conflicts with main: "
                "collecting what was already paid for, starting nothing new until the owner resolves it "
                "(see docs/OPERATIONS.md)")
    return None


_ON_MAIN_BRANCHES: list[str] = []
_REMOTE_GROW: list[str] = []          # grow/* branches on origin (guards); run_label avoids them


def _today() -> str:
    return os.environ.get("GROW_DATE") or dt.datetime.now(dt.timezone.utc).date().isoformat()


def branch_data_state(name: str) -> tuple[str, list[str]]:
    """Where a failed run's paid data is. Returns (state, files):
      on_main      every data/ change on the branch is already on main
      recoverable  some is only on the branch, and main has not changed those
                   files since the branch forked: safe to bring over
      stranded     both changed the same files: needs the owner"""
    sh(["git", "fetch", "-q", "origin", f"+refs/heads/{name}:refs/remotes/origin/{name}"], check=False)
    ref = f"origin/{name}"
    base = git("merge-base", "HEAD", ref)
    changed = [f for f in git("diff", "--name-only", base, ref, "--", "data").splitlines() if f]
    if not changed:
        return "on_main", []
    differ = [f for f in git("diff", "--name-only", ref, "HEAD", "--", *changed).splitlines() if f]
    if not differ:
        return "on_main", []
    main_touched = [f for f in git("diff", "--name-only", base, "HEAD", "--", *differ).splitlines() if f]
    return ("recoverable", differ) if not main_touched else ("stranded", differ)


def _record_resolved(names: list[str], reason: str) -> None:
    if not names:
        return
    p = ROOT / "data" / "grow" / "resolved_branches.json"
    reg = json.loads(p.read_text()) if p.exists() else {"resolved": {}}
    for n in names:
        reg.setdefault("resolved", {}).setdefault(n, {"date": _today(), "reason": reason})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(reg, indent=1) + "\n")


def _resolved_branches() -> set[str]:
    """grow/<date> branches the owner (or a later fix) has dealt with without
    merging; listed in data/grow/resolved_branches.json with a reason.
    Branches are never deleted by the workflow."""
    p = ROOT / "data" / "grow" / "resolved_branches.json"
    return set(json.loads(p.read_text()).get("resolved", {})) if p.exists() else set()


def paused() -> bool:
    p = ROOT / "config" / "growth.json"
    return bool(json.loads(p.read_text()).get("paused")) if p.exists() else False


def libs_built() -> list[tuple[str, Path]]:
    m = json.loads((DATA / "libraries.json").read_text())["libraries"]
    return [(l["slug"], DATA if l["snapshot_path"] == "/data" else DATA / l["snapshot_path"].removeprefix("/data/"))
            for l in m]


def items_snapshot() -> dict[str, dict[str, dict]]:
    out = {}
    for slug, d in libs_built():
        items = json.loads((d / "opportunities.json").read_text())["items"]
        out[slug] = {it["slug"]: {"headline": it["consumer"]["headline"], "verdict": it.get("verdict"),
                                  "kind": it["consumer"]["kind_id"]} for it in items}
    return out


def ledger_inr() -> tuple[float, float]:
    from backend.app.extraction.spend_ledger import SpendLedger
    s = SpendLedger.load().snapshot()
    return s["cumulative_inr"], s["cap_inr"]


def anthropic_inr() -> float:
    """Total on the Anthropic ledger (a separate account; Haiku reads new papers)."""
    from backend.app.extraction import anthropic_money as M
    return M.spent_usd() * M.FX_USD_TO_INR


def regenerate() -> None:
    say("regenerate: snapshots, docs numbers, share images")
    sh([PY, "-m", "backend.app.api.multi_library_export"])
    sh([PY, "-m", "backend.app.corpus.doc_numbers"])
    sh([PY, "-m", "backend.app.api.multi_library_export"])       # findings.json picks up the docs
    sh([PY, "-m", "backend.app.provenance.labels", "write"])      # verification labels, from the audits on disk (before the ledger and records read them)
    sh([PY, "-m", "backend.app.effectsize.publish"])              # effect sizes for disagreement pages (nothing until a paid run has extracted some)
    sh([PY, "-m", "backend.app.provenance.ledger"])               # append-only provenance (what changed)
    sh([PY, "-m", "backend.app.api.questions"])                   # question records: ids + dated history
    sh([PY, "-m", "tools.terrain.build_terrain"])                 # terrain maps: fixed positions, contours, marks (no API, no spend)
    sh([PY, "-m", "backend.app.api.highlights"])                  # home highlight cards (rotated per run)
    sh([PY, "-m", "backend.app.api.accuracy"])                    # /accuracy figures, from data only
    sh([PY, "-m", "backend.app.api.datasets"])                    # shared-data counts per library
    sh([PY, "-m", "backend.app.api.explainer"])                   # disagreement explainers (code-made labels)
    sh([PY, "-m", "backend.app.grow.home"])                       # home page: first disagreement, and dates of what really happened
    # Share images only when what they show changed (PNG bytes churn otherwise).
    facts = {l["slug"]: l for l in json.loads((DATA / "site-facts.json").read_text())["libraries"]}
    mp = FE / "public" / "og" / "manifest.json"
    og = json.loads(mp.read_text()) if mp.exists() else {}
    drawn_by = hashlib.sha1((ROOT / "tools" / "og" / "make_og_images.py").read_bytes()).hexdigest()[:16]
    stale = (og.get("drawn_by") != drawn_by      # new wording or layout
             or og.get("total_papers") != sum(l["papers"] for l in facts.values())
             or any((og.get("libraries") or {}).get(s, {}).get(k) != f[k]
                    for s, f in facts.items() for k in ("papers", "claims_read", "built")))
    if stale and not browser_ok():
        say(f"share images: stale but not regenerated ({INFRA_BROWSER}); the browser gates fail this run")
    elif stale:
        sh([PY, "tools/og/make_og_images.py"])
    # one share image per question record; only out-of-date ones are re-rendered
    if browser_ok():
        sh([PY, "tools/og/make_record_images.py"])
    else:
        say(f"record share images: not regenerated ({INFRA_BROWSER}); the browser gates fail this run")


def corrections_step() -> str:
    """Crossref update notices for every paper (free, no key; polite: one
    request at a time). Never blocks the run: a failure is reported and the
    next run tries again. Mock runs use a stub (no network)."""
    from backend.app.corpus import corrections
    try:
        if os.environ.get("GROW_MOCK") == "1":
            class _Stub:
                def notices(self, dois):
                    return []
            client = _Stub()
        else:
            client = corrections.HttpCrossref()
        st = corrections.check(client)
        return (f"corrections check: {st['papers_with_doi']} DOIs, {st['new_events']} new event(s), "
                f"{st['events_total']} on record {st['by_type']}" + (f"; errors: {st['errors'][:3]}" if st["errors"] else ""))
    except Exception as e:  # noqa: BLE001
        return f"corrections check failed ({type(e).__name__}); the next run tries again"


def _serve(fn):
    port = os.environ.get("GROW_GATE_PORT", "8799")    # the build's local gate server; set it to run two runs side by side
    srv = subprocess.Popen([PY, "tools/qa/serve.py", port], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(2)
        return fn(f"http://127.0.0.1:{port}")
    finally:
        srv.terminate()


def _gate_result(name: str, r) -> dict:
    """ok, the failing test/check names, and the last 60 lines of output."""
    if r.returncode == 0:
        return {"gate": name, "ok": True, "tail": "", "failed": []}
    out = redact((r.stdout or "") + (r.stderr or ""))
    failed = [ln.split(" - ")[0].strip() for ln in out.splitlines()
              if ln.startswith(("FAILED ", "ERROR ")) or ln.startswith("[FAIL]")]
    return {"gate": name, "ok": False, "failed": failed[:40],
            "tail": "\n".join(out.strip().splitlines()[-60:])}


def failure_block(gate_res: list[dict]) -> str:
    """One clearly marked block: every failed gate, its failing tests and
    the last 60 lines of its output. Printed last and copied into the Issue."""
    bad = [g for g in gate_res if not g["ok"]]
    if not bad:
        return ""
    L = ["", "=" * 25 + " GATE FAILURES " + "=" * 25]
    for g in bad:
        L += [f"--- {g['gate']} ---", "failing: " + (", ".join(g.get("failed") or []) or "(see output)"),
              "last 60 lines:", g.get("tail") or "(no output)", ""]
    L.append("=" * 65)
    return "\n".join(L)


def preflight_checks() -> list[dict]:
    """Before ANY paid step, on the fresh checkout: typecheck, the
    production build (the rendered-output and safety tests need it) and the
    full test suite. Nothing is spent unless all three pass."""
    if MOCK and os.environ.get("GROW_GATES") == "skip":
        return [{"gate": "(preflight skipped: mock run)", "ok": True, "tail": "", "failed": []}]
    res = []
    for name, cmd, cwd in (("preflight: typecheck", ["npm", "run", "typecheck"], FE),
                           ("preflight: production build", ["npm", "run", "build"], FE),
                           ("preflight: full tests", [PY, "-m", "pytest", "backend/tests", "-q"], ROOT)):
        r = sh(cmd, cwd=cwd, check=False, timeout=3600, no_secrets=True)
        res.append(_gate_result(name, r))
        say(f"{'PASS' if r.returncode == 0 else 'FAIL'}: {name}")
        if r.returncode != 0:
            break
    return res


def gates(*, after_preflight: bool = False) -> list[dict]:
    """after_preflight: typecheck, build and full tests just passed on this
    same tree (gates_only mode, nothing regenerated in between), so they are
    not repeated."""
    if MOCK and os.environ.get("GROW_FAIL_GATE"):            # offline e2e only: a gate that fails
        name = os.environ["GROW_FAIL_GATE"]
        say(f"gate FAIL: {name} (forced: mock run, GROW_FAIL_GATE)")
        return [{"gate": name, "ok": False, "failed": [f"FAILED {name} (forced by the mocked e2e)"],
                 "tail": f"{name}: forced failure for the mocked end-to-end test"}]
    if MOCK and os.environ.get("GROW_GATES") == "skip":      # offline e2e only
        say("gates skipped (mock run, GROW_GATES=skip)")
        return [{"gate": "(skipped: mock run)", "ok": True, "tail": ""}]
    t = "backend/tests/api/"
    # Build first: the rendered-output tests and the browser checks need it.
    steps = [
        ("typecheck", ["npm", "run", "typecheck"], FE),
        ("production build (+ consistency before and after)", ["npm", "run", "build"], FE),
        ("full tests", [PY, "-m", "pytest", "backend/tests", "-q"], ROOT),
        ("docs check", [PY, "-m", "backend.app.corpus.doc_numbers", "--check"], ROOT),
        ("consistency script", ["node", "scripts/consistency.mjs", "--built"], FE),
        ("banned-phrase tests", [PY, "-m", "pytest", "-q", t + "test_rendered_output.py", t + "test_language.py",
                                 t + "test_public_claims.py", t + "test_contradiction_titles.py"], ROOT),
        ("search regression suite", [PY, "-m", "pytest", "-q", t + "test_search.py", t + "test_search_parity.py",
                                     t + "test_search_per_library.py", t + "test_search_typing.py",
                                     t + "test_cross_library_collisions.py"], ROOT),
        ("hardening tests (Part 3)", [PY, "-m", "pytest", "-q", t + "test_hardening.py"], ROOT),
    ]
    res = []
    if after_preflight:
        steps = steps[3:]
        res = [{"gate": n, "ok": True, "tail": "", "failed": [], "note": "passed in preflight"}
               for n in ("typecheck", "production build (+ consistency before and after)", "full tests")]
    for name, cmd, cwd in steps:
        r = sh(cmd, cwd=cwd, check=False, timeout=3600, no_secrets=True)
        res.append(_gate_result(name, r))
        say(f"gate {'PASS' if r.returncode == 0 else 'FAIL'}: {name}")
    built = next(g["ok"] for g in res if g["gate"].startswith("production build"))
    for name, script, extra in (("browser hunt (Part 3)", "tools/qa/hunt.py", []),
                                ("smoke checks on the build", "tools/qa/smoke.py", ["--engines=chromium"])):
        if not built:
            res.append({"gate": name, "ok": False, "tail": "not run: the build failed"})
            continue
        if not browser_ok():
            res.append({"gate": name, "ok": False, "infra": True, "failed": [],
                        "tail": f"not run: {INFRA_BROWSER} (Chromium could not be installed on the runner). "
                                "Not a site failure."})
            say(f"gate FAIL: {name} — {INFRA_BROWSER}")
            continue
        r = _serve(lambda base: sh([PY, script, *extra] + ([base] if "smoke" in script else []),
                                   check=False, timeout=3600, env={"HUNT_BASE": base}, no_secrets=True))
        res.append(_gate_result(name, r))
        say(f"gate {'PASS' if r.returncode == 0 else 'FAIL'}: {name}")
    res.append(claims_gate(built))
    return res


CLAIMS_GATE = "application claims + frozen URLs (built site)"


def claims_gate(built: bool) -> dict:
    """Outside review (until 2027-05-31): the build about to be published
    must keep every claim in config/application-claims.json true and every
    URL of the frozen December 2026 sitemap present. Reads the static export
    (no server, no browser). A
    failure also opens or updates the ONE `application` Issue (never closed
    here: a pass on a build says nothing about the live site; daily health
    closes it)."""
    if not built:
        return {"gate": CLAIMS_GATE, "ok": False, "tail": "not run: the build failed"}
    r = sh([PY, "tools/claims/guard.py", "check-build", str(FE / "out"), "--issue"],
           check=False, timeout=600, no_secrets=True)
    say(f"gate {'PASS' if r.returncode == 0 else 'FAIL'}: {CLAIMS_GATE}")
    return _gate_result(CLAIMS_GATE, r)


def retractions_step() -> str:
    """OpenAlex's is_retracted flag for every paper on the site (free: 50 ids
    per call). Never blocks the run, and never replaces the last complete
    check with a partial one."""
    if os.environ.get("GROW_MOCK") == "1":
        return "retractions check: not run in a mock run"
    from backend.app.corpus import retractions as R
    from backend.app.ingestion.openalex import OpenAlexClient
    try:
        papers, old = R.library_papers(), R.load()
        owners: dict[str, list[str]] = {}
        for slug, wids in papers.items():
            for w in wids:
                owners.setdefault(w, []).append(slug)
        with OpenAlexClient() as c:
            rec = R.check(c, papers)
            if rec["n_found"] < 0.9 * rec["n_checked"]:
                return (f"retractions check incomplete ({rec['n_found']} of {rec['n_checked']} papers answered); "
                        "the last complete check is kept")
            rec["resolved"] = R.resolve_missing(c, rec, owners)
        # an id that could not be looked up today keeps what is known about it
        known = (old.get("resolved") or {}).get("merged") or {}
        rec["resolved"]["merged"] = {**{w: known[w] for w in rec["not_found_in_openalex"] if w in known},
                                     **rec["resolved"]["merged"]}
        R.RECORD.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        return f"retractions check: {rec['n_checked']} papers, {len(rec['retracted'])} flagged by OpenAlex"
    except Exception as e:  # noqa: BLE001
        return f"retractions check failed ({type(e).__name__}); the next run tries again"


def site_papers() -> dict[str, set[str]]:
    """The papers each library shows on the site as it stands."""
    return {slug: {p["wid"] for p in json.loads((d / "papers.json").read_text())["items"]} for slug, d in libs_built()}


def hold_papers(p1: list[dict], published: dict[str, set[str]], ref: dt.date, slugs=None) -> None:
    """Before any rebuild: a paper read but not indexed yet (no money for the
    embedding) waits off the site, and this run's report says so instead of
    counting it as added (core.hold_waiting)."""
    from backend.app.grow import core
    for slug in slugs or core.grow_slugs():
        for e in core.hold_waiting(slug, published=published.get(slug, set()), ref=ref):
            pid = f"openalex:{e['wid']}"
            row = next((r for r in p1 if r["slug"] == slug and pid in r.get("added", [])), None)
            if row is None:
                row = next((r for r in p1 if r["slug"] == slug), None)
                if row is None:
                    p1.append(row := {"slug": slug, "status": "nothing pending", "added": []})
            row["added"] = [x for x in row.get("added", []) if x != pid]
            row["added_titles"] = [t for t in row.get("added_titles", []) if t != e.get("title")]
            row.setdefault("waiting", []).append(e.get("title") or e["wid"])
            say(f"waiting {slug}: {e['wid']} is read but not indexed yet; it is not on the site")


def fingerprint(date: str, gate_res: list[dict] | None, ledger: tuple[float, float],
                diff: dict | None = None) -> Path:
    facts = {l["slug"]: l for l in json.loads((DATA / "site-facts.json").read_text())["libraries"]}
    libs = {}
    for slug, d in libs_built():
        raw = (d / "opportunities.json").read_bytes()
        items = json.loads(raw)["items"]
        libs[slug] = {"papers": facts[slug]["papers"], "results": facts[slug]["results_total"],
                      "set_aside": facts[slug]["set_aside_total"],
                      "flagged_not_checked": sum(1 for i in items if i.get("verdict") == "unaudited"),
                      "opportunities_sha256": hashlib.sha256(raw).hexdigest()}
    p = ROOT / "docs" / "releases" / f"{date}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({
        "date": date, "parent_commit": git("rev-parse", "HEAD"), "libraries": libs,
        "ledger_inr": round(ledger[0], 4), "ledger_cap_inr": ledger[1],
        "gates": [{"gate": g["gate"], "ok": g["ok"]} for g in gate_res] if gate_res else None,
        # the permanent record of every result that left, with its reason
        "results_changed": {slug: {k: d[k] for k in ("shown_before", "shown_after", "removed_shown",
                                                     "removed_not_shown", "verdict_changed")}
                            for slug, d in (diff or {}).items()} or None,
    }, indent=1) + "\n")
    return p


def changelog(date: str, lines: list[str]) -> None:
    p = ROOT / "docs" / "CHANGELOG.md"
    head = "# Changelog\n\nOne entry per weekly growth run (newest first).\n"
    old = p.read_text() if p.exists() else head
    body = old[len(head):] if old.startswith(head) else old
    p.write_text(head + f"\n## {date}\n\n" + "\n".join(f"- {l}" for l in lines) + "\n" + body)


SHOWN = (None, "genuine")       # verdicts a reader sees as a result
UNEXPLAINED = "UNEXPLAINED"


def _fw_addressal(slug: str, fw_id: str) -> dict | None:
    """The recorded verdict that a later paper addresses this future-work
    item (addressed or partial), if any."""
    p = ROOT / "data" / "domains" / slug / "reasoning" / "fw_addressals.jsonl"
    if not p.exists():
        return None
    hit = None
    for ln in p.read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("future_work_id") == fw_id and r.get("label") in ("addressed", "partial"):
                hit = r
    return hit


def _removed_papers(slug: str) -> dict[str, dict]:
    """Papers taken out of a library by an owner decision (prelabelled.json
    "removed"), by wid."""
    p = ROOT / "data" / "domains" / slug / "prelabelled.json"
    if not p.exists():
        return {}
    return {r["wid"]: r for r in json.loads(p.read_text()).get("removed", [])}


_ORPHAN_RULES: dict[str, dict] = {}


def _orphan_rules(slug: str) -> dict:
    """The open-question rule's verdict for every future-work item in the
    library as it is NOW (backend/app/reasoning/scorers.orphan_evaluation)."""
    if slug not in _ORPHAN_RULES:
        try:
            from backend.app.reasoning.library_corpus import load_library_corpus
            from backend.app.reasoning.scorers import orphan_evaluation
            _ORPHAN_RULES[slug] = orphan_evaluation(load_library_corpus(slug))
        except Exception:  # noqa: BLE001  (no corpus: no rule can explain it)
            _ORPHAN_RULES[slug] = {}
    return _ORPHAN_RULES[slug]


def removal_reason(slug: str, item_slug: str) -> str:
    """Why a result left the library, from the recorded data and the rule
    that applies. UNEXPLAINED when no rule accounts for it."""
    for wid, r in _removed_papers(slug).items():
        if f"-{wid.lower()}" in item_slug:
            return (f"its paper {wid} was removed from the library ({r.get('decided_on')}, owner-approved): "
                    f"{r.get('reason')}")
    m = re.search(r"-orphan-(openalex)-(w\d+)-(f\d+)$", item_slug)
    if m:
        fw = f"{m.group(1)}:{m.group(2).upper()}:{m.group(3)}"
        r = _fw_addressal(slug, fw)
        if r:
            return (f"open question answered: the later paper {r['to_paper_id'].split(':')[-1]} was judged to "
                    f"address it ({r['label']}); an open question a later paper addresses is no longer open "
                    "(docs/opportunity-criteria.md)")
        from backend.app.api import retirement
        why = retirement.left_out_reason(slug, fw)
        if why:
            return f"left out of the open questions after reading it: {why}"
        ev = _orphan_rules(slug).get(fw)
        if ev and not ev["shown"] and ev["rule"] == "too few later near papers":
            from backend.app.config import get_settings
            gone = [w for w in _removed_papers(slug)]
            return (f"no longer meets the open-question rule: {ev['near_later']} later topically near papers that "
                    f"do not address it, minimum {get_settings().rel_futurework_min_near_later}"
                    + (f" (papers removed from the library: {', '.join(gone)})" if gone else ""))
        if ev and not ev["shown"] and ev["rule"] == "not open long enough":
            return f"no longer meets the open-question rule: open {ev['age']} years, minimum 2"
        return UNEXPLAINED
    if re.search(r"-hole-w\d+-w\d+$", item_slug):
        from backend.app.reasoning import stable_holes
        left = stable_holes.left_reason(slug, item_slug, domains=ROOT / "data" / "domains")
        if left:
            return f"method-transfer lead: its pair-level evidence no longer holds ({left['reason']})"
        return ("method-transfer candidates are recomputed every run from the library's paper clusters; "
                "with the library's current papers this pair is no longer a candidate")
    from backend.app.api import retirement
    if retirement.limit_no_longer_met(slug, item_slug):
        return retirement.LIMIT_REASON
    return UNEXPLAINED


def diff_items(before, after) -> dict:
    """Per library: what appeared and what left, with a reason for every
    item that left. Counts add up: shown_before + new_results (+ new flagged
    shown later) - removed_shown + promoted - demoted = shown_after."""
    _ORPHAN_RULES.clear()      # the rules are read from the library as it is now
    out = {}
    for slug in after:
        b, a = before.get(slug, {}), after[slug]
        new = [s for s in a if s not in b]
        gone = [s for s in b if s not in a]
        out[slug] = {
            "shown_before": sum(1 for s in b if b[s]["verdict"] in SHOWN),
            "shown_after": sum(1 for s in a if a[s]["verdict"] in SHOWN),
            "new_results": [a[s]["headline"] for s in new if a[s]["verdict"] in SHOWN],
            "new_flagged": [(s, a[s]["headline"]) for s in new if a[s]["verdict"] == "unaudited"],
            "new_set_aside": [a[s]["headline"] for s in new if a[s]["verdict"] not in (*SHOWN, "unaudited")],
            "removed_shown": [{"id": s, "headline": b[s]["headline"], "reason": removal_reason(slug, s)}
                              for s in gone if b[s]["verdict"] in SHOWN],
            "removed_not_shown": [{"id": s, "headline": b[s]["headline"], "was": b[s]["verdict"],
                                   "reason": removal_reason(slug, s)} for s in gone if b[s]["verdict"] not in SHOWN],
            "verdict_changed": [{"id": s, "from": b[s]["verdict"], "to": a[s]["verdict"]}
                                for s in a if s in b and a[s]["verdict"] != b[s]["verdict"]],
        }
        # back-compat key: every removed id (shown or not)
        out[slug]["removed"] = [r["headline"] for r in out[slug]["removed_shown"] + out[slug]["removed_not_shown"]]
    return out


# A result that leaves a library is retired, never removed: its page stays
# live with a dated status line (backend/app/api/retirement.py, CLAUDE.md).
KEPT = "page kept with a status line"


def diff_lines(diff: dict) -> list[str]:
    """Changelog/Issue lines: shown counts before -> after, and every item
    that left with its reason."""
    L = []
    for slug, d in diff.items():
        if slug == "llm-calibration" and not (d["new_results"] or d["removed"]):
            continue
        L.append(f"{slug}: results shown {d['shown_before']} -> {d['shown_after']} "
                 f"(+{len(d['new_results'])} new, -{len(d['removed_shown'])} no longer shown); "
                 f"{len(d['new_flagged'])} flagged disagreements (not yet checked)"
                 + (f"; {len(d['removed_not_shown'])} set aside, {KEPT}"
                    if d["removed_not_shown"] else ""))
        for r in d["removed_shown"]:
            L.append(f"  - no longer shown, {KEPT}: {r['id']} — {r['reason']}")
        for r in d["removed_not_shown"]:
            L.append(f"  - set aside, {KEPT} (was {r['was']}): {r['id']} — {r['reason']}")
    return L


def unexplained(diff: dict) -> list[str]:
    return [r["id"] for d in (diff or {}).values() for r in d.get("removed_shown", []) + d.get("removed_not_shown", [])
            if r["reason"] == UNEXPLAINED]


def issue_body(date, status, *, p1, p2, diff, spent, ledger, budget, gate_res, branch=None,
               stop=None, live=None, money=None, builds=None, note=None, plan_info=None, skipped=None) -> str:
    L = [f"**Status:** {status}", ""]
    if note:
        L += [f"> {note}", ""]
    if stop:
        L += ["## What stopped the run", "", stop[0], "", "## What you need to do", "", stop[1], ""]
    if skipped:
        L += ["## Skipped for lack of money", ""] + [f"- {x}" for x in skipped] + [
              "", "Nothing already paid for was lost, and nothing is paid for twice. The free steps still ran: "
              "corrections and retractions, rebuilding the site, the publish checks.", ""]
    if money:
        L += ["## Money", "",
              f"- remaining: **₹{money['remaining_inr']:.2f}** of the ₹{money['ceiling_inr']:.0f} ceiling "
              f"(config/money.json; ledger ₹{money['ledger_inr']:.2f}"
              + (f", console figure ₹{money['console_spent_inr']} as of {money['console_spent_date']}"
                 if money.get("console_spent_inr") is not None else "") + ")",
              f"- available after batches already submitted: ₹{money.get('available_inr', 0):.2f}; this run's "
              f"budget: ₹{budget.weekly_inr:.2f} (per-run cap ₹{money.get('per_run_cost_cap_inr', 0):.2f}, "
              "config/growth.json; never above the money available)",
              f"- recorded this run: ₹{spent:.2f} (includes earlier runs' batches, collected at the batch rate)",
              f"- new commitments this run (padded projections): ₹{budget.committed:.2f}", ""]
    if plan_info:
        L += _plan_lines(plan_info)
    L += ["## Papers added this run", ""]
    owed = [(r["slug"], r["followon_owed"]) for r in p1 if r.get("followon_owed")]
    for r in p1:
        if r.get("status") in ("collected", "extracted in this run",
                               "finished a stopped sync extraction from the cache (free)"):
            L.append(f"- {r['slug']}: {len(r['added'])} added"
                     + (f", {len(r['failed'])} failed extraction" if r["failed"] else ""))
            L += [f"  - {t}" for t in r.get("added_titles", [])]
        else:
            L.append(f"- {r['slug']}: {r.get('status', 'not reached')}")
    if not p1:
        L.append("- none")
    if owed:
        L += ["", "Follow-on checks carried over to the next run (budget or per-run cap); that library goes "
              "first next run:", ""]
        L += [f"- {slug}: {', '.join(steps)}" for slug, steps in owed]
    excl = [(r["slug"], x) for r in p1 for x in r.get("scope_excluded", [])]
    if excl:
        L += ["", "## Scope exclusions (proposals; nothing deleted)", "",
              "Paid for and collected, but outside the library's core scope (backend/app/grow/scope.py), so "
              "**not published**. Kept on file under `scope_excluded` in the library's prelabelled.json. "
              "To publish one anyway, move its entry back into `entries` and commit.", ""]
        L += [f"- {slug}: {x['wid']} — {x.get('title') or ''} — {x['reason']}" for slug, x in excl]
    if builds:
        L += ["", "## New libraries", ""] + [f"- {b['slug']}: {b.get('status')}" + (
            f" — {b['detail']}" if b.get("detail") else "") for b in builds]
    L += ["", "## Submitted (batch: collected by the next run; sync: added above)", ""]
    for r in p2:
        L.append(f"- {r['slug']}: {r.get('submitted', 0)} papers, {r.get('mode', 'batch')} "
                 f"(projected ₹{r.get('projected_inr', 0):.2f}; "
                 f"{r.get('candidates', 0)} candidates, dropped: {json.dumps(r.get('dropped', {}))})"
                 + (f" — {r['note']}" if r.get("note") else ""))
    if not p2:
        L.append("- nothing")
    L += ["", f"Lifetime ledger: ₹{ledger[0]:.2f} (Gemini), ₹{anthropic_inr():.2f} (Anthropic, billed when a batch "
          "is collected).", ""]
    flagged = [(s_, h, slug) for slug, d in (diff or {}).items() for s_, h in d["new_flagged"]]
    if diff:
        L += ["## New on the site", ""]
        for slug, d in diff.items():
            if d["new_results"] or d["new_set_aside"] or d["removed"]:
                L.append(f"- {slug}: results shown {d['shown_before']} → {d['shown_after']}: "
                         f"{len(d['new_results'])} new, {len(d['removed_shown'])} no longer shown; "
                         f"{len(d['new_set_aside'])} new set aside; "
                         f"{len(d['removed_not_shown'])} set aside, {KEPT}")
                L += [f"  - new: {h}" for h in d["new_results"][:20]]
                L += [f"  - no longer shown, {KEPT}: {r['headline']} (`{r['id']}`) — {r['reason']}"
                      for r in d["removed_shown"]]
                L += [f"  - set aside, {KEPT}: `{r['id']}` — {r['reason']}" for r in d["removed_not_shown"]]
        if unexplained(diff):
            L += ["", "**Results left without a recorded reason (needs your look):** "
                  + ", ".join(f"`{x}`" for x in unexplained(diff))]
        if not any(d["new_results"] or d["new_set_aside"] or d["removed"] for d in diff.values()):
            L.append("- nothing new")
        L.append("")
    L += ["## Flagged disagreements awaiting your audit", ""]
    if flagged:
        L += ["These show on the site as “Flagged by the system, not yet checked” and do not count in any "
              "headline. For each one:", ""]
        for s_, h, slug in flagged:
            L.append(f"- [ ] **{slug}** — [{h}]({SITE}/gap/{s_}/)")
        L += ["", "Audit checklist per pair: open the card; read both abstracts (linked on the card); decide "
              "`genuine` (same question, comparable populations, opposite findings), `artifact` (they measure "
              "different things) or `duplicate`; add the verdict with a one-line reason to "
              "`data/domains/<library>/reasoning/contradiction_audit.json` (see docs/OPERATIONS.md); commit.", ""]
    else:
        L += ["- none this week", ""]
    if gate_res:
        L += ["## Publish gates", ""] + [f"- {'✅' if g['ok'] else '❌'} {g['gate']}" for g in gate_res]
        for g in gate_res:
            if not g["ok"]:
                L += ["", f"**{g['gate']}** failing: " + (", ".join(f"`{x}`" for x in g.get("failed") or []) or
                                                          "(see output)"),
                      "", f"<details><summary>{g['gate']}: last 60 lines</summary>", "", "```",
                      g.get("tail") or "", "```", "</details>"]
        L.append("")
    if branch:
        L += [f"Nothing was published to the site. This run's work is on branch `{branch}`. Until it is merged "
              "into main or deleted, weekly runs collect what was already paid for but start nothing new "
              "(see docs/OPERATIONS.md, “A run failed”).", ""]
    if live is not None:
        L += ["## Live check after publishing", "", "```", live[1][-1500:], "```", ""]
        if not live[0]:
            L += ["**The live site failed its checks.** One-click rollback: Vercel dashboard → the project → "
                  "Deployments → the deployment before this one → ⋯ → **Promote to Production**. Nothing was "
                  "auto-reverted.", ""]
    L += ["<details><summary>Run log</summary>", "", "```", "\n".join(LOG[-80:]), "```", "</details>"]
    return redact("\n".join(L))


def _plan_lines(pi: dict) -> list[str]:
    """The run's plan: target, mode, budget, and per library what the search
    saw, kept and dropped (by reason). Shortfall reasons when the run plans
    fewer papers than its target."""
    L = ["## This run's plan", "",
         f"- target: {pi['target']} papers across {len(pi['shares'])} libraries (fair rotation); mode "
         f"**{pi['mode']}** ({'papers appear in this run, about 2x the cost' if pi['mode'] == 'sync' else 'papers appear when the next run collects them'})",
         f"- planned: **{pi['planned']}** papers, projected ₹{pi['projected_inr']:.2f} at the {pi['mode']} rate "
         f"(padded x1.5: ₹{pi['projected_inr'] * 1.5:.2f}); the same papers in the other mode: "
         f"₹{pi['projected_other_inr']:.2f}",
         f"- OpenAlex filter calls used by the search: {pi['openalex_calls']} (limit {pi['openalex_limit']})"]
    if pi.get("shortfall"):
        L += ["", "**Fewer papers than the target:**", ""] + [f"- {x}" for x in pi["shortfall"]]
    L += ["", "| library | share | search need | candidates seen | kept (in scope, new) | planned | tiers tried | "
              "dropped by reason |", "|:--|--:|--:|--:|--:|--:|:--|:--|"]
    for slug, f in pi["funnels"].items():
        tiers = ", ".join(f"{t['tier']} {t['seen']}/{t['kept']}" for t in f.get("tiers", [])) or "—"
        state = (" (ran out)" if f.get("exhausted") else "") + (f" ({f['stopped']})" if f.get("stopped") else "")
        L.append(f"| {slug} | {pi['shares'].get(slug, 0)} | {f.get('need', 0)} | {f.get('seen', 0)} | "
                 f"{f.get('kept', 0)}{state} | {pi['picked'].get(slug, 0)} | {tiers} | "
                 f"{'; '.join(f'{k}: {v}' for k, v in sorted(f.get('dropped', {}).items())) or '—'} |")
    L += ["", "Tiers: seen/kept per tier (recent citers; forward and backward citation snowball; the library's "
          "own vocabulary by year). The rubric and core scope are never loosened to find more.", ""]
    return L


def queued_start_decision(*, weekly_inr: float, hold: bool, recovery_failed: bool, building: bool,
                          build_queued: bool, started_this_run: int) -> tuple[bool, str]:
    """May this run START a queued library at all? (Whether it is affordable is
    the money rule's call next: money.queued_affordable.) A queued build:
    at most one per run; never while an earlier failed run is unresolved or
    its recovery failed; never on a manual run with build_queued=false; never
    without money this week; never while another library is being built."""
    if started_this_run:
        return False, "one queued library per run"
    if hold:
        return False, "an earlier run's branch is unresolved (no new paid work)"
    if recovery_failed:
        return False, "the earlier failed run could not be republished (no new paid work)"
    if not build_queued:
        return False, "manual run with build_queued=false"
    if weekly_inr <= 0:
        return False, "no money this run"
    if building:
        return False, "a library is already being built"
    return True, "allowed; the money rule decides"


def queued_finish_followon(*, manual: bool, build_queued: bool, no_new_paid: bool) -> tuple[bool, str]:
    """May this run pay for a queued library's follow-on checks (finishing
    it)? Collecting its extraction batch is always allowed: that was paid for
    when it was submitted. docs/OPERATIONS.md: with build_queued=false "no
    queued library is started or finished in this run"."""
    if no_new_paid:
        return False, "no new paid work this run (an earlier failed run is unresolved)"
    if manual and not build_queued:
        return False, "manual run with build_queued=false: collected only; finished by a later run"
    return True, ""


# Installed (untracked) packages the gates need, linked into the dry run's
# worktree: the site build's, and the smoke check's axe-core (on the runner
# AXE_PATH points elsewhere and is inherited; locally it is tools/qa's).
DRY_GATE_LINKS = ("frontend/node_modules", "tools/qa/node_modules")


def dry_gate(slug: str) -> dict:
    """Before any PAID queued build: build that library for free (mocked
    OpenAlex and Gemini) in a throwaway worktree of this checkout and run every
    publish gate there (its scope, search phrases, smoke checks, all tests).
    Nothing is spent and nothing is pushed. Returns {ok, gate_res, detail}."""
    if MOCK and os.environ.get("GROW_FAIL_DRY_GATE") == slug:       # offline e2e only
        say(f"dry run {slug}: FAIL (forced: mock run, GROW_FAIL_DRY_GATE)")
        g = {"gate": f"dry run of {slug}: smoke checks on the build", "ok": False,
             "failed": [f"FAILED {slug} (forced by the mocked e2e)"], "tail": "forced failure"}
        return {"ok": False, "gate_res": [g], "detail": g["gate"]}
    if MOCK and os.environ.get("GROW_GATES") == "skip":
        return {"ok": True, "gate_res": [], "detail": "skipped (mock run, GROW_GATES=skip)"}
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix=f"dry-gate-{slug}-"))
    wt = tmp / "wt"
    say(f"dry run {slug}: free mock build + every gate in a throwaway worktree (nothing spent)")
    sh(["git", "worktree", "add", "-q", "--detach", str(wt), "HEAD"])
    try:
        for rel in DRY_GATE_LINKS:              # installed packages a fresh worktree lacks
            if (ROOT / rel).exists() and not (wt / rel).exists():
                (wt / rel).symlink_to((ROOT / rel).resolve())
        cfg = json.loads((ROOT / "config" / "money.json").read_text())
        cfg["account_total_inr"] = 1e9          # the throwaway's own money rule: mock calls cost nothing real
        (tmp / "money.json").write_text(json.dumps(cfg))
        # the throwaway's mock calls cost nothing real: this run's growth cap
        # (RUN_CAP_LEDGER_INR) must not leak into it and refuse its mock build
        with queued_money(None):
            r = sh([PY, "tools/grow/run_weekly.py", "--dry-gate-build", slug], cwd=wt, check=False, timeout=7200,
                   no_secrets=True, env={"GROW_MOCK": "1", "GROW_MOCK_STATE": str(tmp / "mock"),
                                         "MONEY_CONFIG_PATH": str(tmp / "money.json"),
                                         "GROW_ISSUE_DIR": str(tmp / "issues")})
        out = (r.stdout or "").strip().splitlines()
        res = json.loads(out[-1]) if out and out[-1].startswith("{") else None
        if res is None:
            tail = redact(((r.stdout or "") + (r.stderr or "")).strip())
            res = {"ok": False, "gate_res": [{"gate": f"dry run of {slug}: mock build", "ok": False,
                                               "failed": [], "tail": "\n".join(tail.splitlines()[-60:])}]}
        bad = [g["gate"] for g in res["gate_res"] if not g["ok"]]
        res["detail"] = "every gate passed" if res["ok"] else "failing: " + ", ".join(bad)
        say(f"dry run {slug}: {'PASS' if res['ok'] else 'FAIL'} ({res['detail']})")
        return res
    finally:
        sh(["git", "worktree", "remove", "--force", str(wt)], check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def dry_gate_build(slug: str) -> int:
    """Inside the dry-run worktree only: mock-build `slug`, regenerate and run
    every gate; print one JSON line. Refuses to run without GROW_MOCK=1."""
    if not MOCK:
        print(json.dumps({"ok": False, "gate_res": [{"gate": "dry run", "ok": False,
                                                     "tail": "refused: GROW_MOCK=1 is required"}]}))
        return 2
    from backend.app.api import registry
    from backend.app.grow import queued
    from backend.app.grow.clients import make_clients
    lib = next(l for l in registry.queued() if l["slug"] == slug)
    cl = make_clients()
    rows: list[dict] = []
    try:
        queued.apply_core_scope(lib)
        queued.open_fulltext(lib, cl)
        queued.start(lib, cl)
        for _ in range(5):
            r = queued.finish(lib, cl, mock=True)
            if r.get("status") == "built":
                break
        else:
            raise RuntimeError(f"mock build did not finish: {r.get('status')}")
        regenerate()
        rows = gates()
    except Exception as e:  # noqa: BLE001
        rows.append({"gate": f"dry run of {slug}: mock build", "ok": False, "failed": [],
                     "tail": redact(f"{type(e).__name__}: {e}")})
    rows = [{**g, "gate": f"dry run of {slug}: {g['gate']}"} for g in rows]
    print(json.dumps({"ok": bool(rows) and all(g["ok"] for g in rows), "gate_res": rows}))
    return 0


def recover_on_main(date: str) -> dict:
    """SELF-RECOVERY, before any new paid work: an earlier run failed its
    gates but its paid data is already on main. Regenerate the site on main
    (with every fix since), run every gate, and publish if all pass. Zero API
    cost; the ledger is untouched. Returns {ok, gate_res, branches, sha}."""
    names = list(_ON_MAIN_BRANCHES)
    say(f"SELF-RECOVERY: {', '.join(names)} failed earlier but its paid data is on main — regenerating on main "
        "and running every gate before any new paid work (no API calls)")
    led0 = (ROOT / "data" / "spend_ledger.json").read_bytes()
    before = items_snapshot()
    regenerate()
    diff = diff_items(before, items_snapshot())
    res = gates()
    if (ROOT / "data" / "spend_ledger.json").read_bytes() != led0:
        res.append({"gate": "ledger untouched", "ok": False, "failed": [], "tail": "ledger changed"})
    if not all(g["ok"] for g in res):
        _reset_rest()
        return {"ok": False, "gate_res": res, "branches": names, "diff": diff}
    _record_resolved(names, f"its paid data was on main; republished by the self-recovery step of the run of "
                            f"{date} (every gate passed; branch kept, never deleted)")
    changelog(f"{date} (self-recovery: republished {', '.join(names)})",
              diff_lines(diff) or ["no change to the results"])
    try:
        sha = publish_main(date, f"weekly grow {date}: self-recovery — republished {', '.join(names)}")
    except MainMoved as e:
        _reset_rest()
        return {"ok": False, "gate_res": e.gate_res or [{"gate": "publish to main", "ok": False, "failed": [],
                                                         "tail": str(e)}], "branches": names, "diff": diff}
    _ON_MAIN_BRANCHES.clear()
    return {"ok": True, "gate_res": res, "branches": names, "sha": sha, "diff": diff}


def money_note(cl, why: str | None = None) -> str:
    """The Issue's first line when paid steps were skipped: the provider
    refused (its account is empty), or our own money rule said no."""
    from backend.app.grow import credit
    refused = getattr(getattr(cl, "purse", None), "refused", None) or {}
    if refused:
        who = "; ".join(f"{credit.NAMES[p]}: {w}" for p, w in sorted(refused.items()))
        return (f"Out of credit at the provider ({who}). Paid steps stopped there; the free steps ran and the site "
                "says only what really happened. This is not a site failure. " + " ".join(
                    CREDIT_ACTION[p] for p in sorted(refused)) + " The next run picks up what was skipped.")
    if "Anthropic:" in (why or ""):
        return "Budget exhausted (Claude, Anthropic): " + CREDIT_ACTION["anthropic"]
    return "Budget exhausted: " + BUDGET_EXHAUSTED_ACTION


def skipped_lines(p1: list[dict], p2: list[dict], builds: list[dict], *, searched: bool) -> list[str]:
    """What this run did not do for lack of money, one line each."""
    out = [] if searched else ["new papers: none searched for, none sent for reading (no money this run)"]
    for r in p1:
        fo = r.get("followon") or {}
        if fo.get("money_refused"):
            n = fo.get("disagreement_unchecked_pairs")
            out.append(f"{r['slug']}: paid checks of its papers stopped ({redact(fo['money_refused'])})"
                       + (f"; {n} pairs of claims not compared yet" if n else ""))
        if r.get("waiting"):
            out.append(f"{r['slug']}: {len(r['waiting'])} paper(s) read but not on the site yet (their claims could "
                       "not be indexed): " + "; ".join(r["waiting"]))
    out += [f"{r['slug']}: new papers found but not sent for reading ({r['note']})" for r in p2
            if r.get("no_money")]
    out += [f"new library {b['slug']}: {b['status']}" for b in builds if b.get("no_money")]
    return out


CREDIT_ACTION = {
    "gemini": ("Add credit for the Gemini API in Google AI Studio (Billing), then record the top-up in "
               "config/money.json (tools/money/topup.py --provider gemini)."),
    "anthropic": ("Add credit in the Claude Console (Billing), then record the top-up in config/money.json "
                  "(tools/money/topup.py --provider anthropic)."),
}
BUDGET_EXHAUSTED_ACTION = (
    "No new spending until there is money. The site stays as it is, and batches already submitted are still "
    "collected. To continue, either (a) open the Google Cloud console's billing page, read what has actually "
    "been spent, and enter it in config/money.json as console_spent_inr with today's date as "
    "console_spent_date (the ledger rounds projections up, so this usually frees some money), or (b) add money "
    "to the account and raise account_total_inr in config/money.json. Commit the change; the next weekly run "
    "picks it up.")


# ---------------------------------------------------------------------------

def main() -> int:
    from backend.app.extraction import money
    from backend.app.grow import core, queued
    from backend.app.grow import plan as gplan
    from backend.app.grow.clients import make_clients
    plan_info: dict | None = None
    date = os.environ.get("GROW_DATE") or dt.datetime.now(dt.timezone.utc).date().isoformat()
    ref = dt.date.fromisoformat(date)
    title = f"Weekly grow — {date}"
    p1: list[dict] = []
    p2: list[dict] = []
    builds: list[dict] = []
    diff = None
    l0 = (0.0, 0.0)
    budget = core.Budget(0.0)
    mstat: dict = {}
    note = None
    published: dict[str, set[str]] = {}
    recovery_failed: dict | None = None
    recovered: dict | None = None
    dry_fail: list[dict] = []
    if _in_tests() and any(os.environ.get(k) for k in SECRET_ENV):
        # a live run never starts inside a test process that holds credentials
        # (the suite strips them; this is the last line). Raised BEFORE the
        # try: no error path (bookkeeping commit, reset) may run either.
        raise RuntimeError("run_weekly.main(): refusing a live run inside pytest with credentials present")
    try:
        if (os.environ.get("GROW_GATES_ONLY", "").lower() == "true"
                and os.environ.get("GROW_EVENT", "workflow_dispatch") == "workflow_dispatch"):
            return gates_only(date)      # zero spend; works even while paused; manual runs only
        if (os.environ.get("GROW_REPUBLISH", "").strip()
                and os.environ.get("GROW_EVENT", "workflow_dispatch") == "workflow_dispatch"):
            return republish(os.environ["GROW_REPUBLISH"].strip(), date)   # zero spend; manual only
        hold = guards()
        date = run_label(date)           # several runs a day: each gets its own Issue, branch and record
        title = f"Weekly grow — {date}"
        os.environ.setdefault("GROW_DEADLINE_TS", str(time.time() + float(os.environ.get("GROW_TIME_BUDGET_S")
                                                                          or 5 * 3600)))
        if paused():
            body = issue_body(date, "paused — nothing collected, spent or published", p1=[], p2=[], diff=None,
                              spent=0.0, ledger=ledger_inr(), budget=budget, gate_res=None,
                              note="config/growth.json has paused: true. Set it to false to resume.")
            say(f"issue: {issues.upsert(title, body, ['weekly-grow'])}")
            return 0
        # SELF-RECOVERY first, before preflight and any new paid work (zero
        # API cost). It must come before preflight: a failed run's paid data
        # is already on main but its site was not regenerated, so the full
        # tests can fail on main until it is (output vs data), and a preflight
        # stop would then block every later run. Recovery regenerates and runs
        # every gate (typecheck, build and full tests included).
        if _ON_MAIN_BRANCHES and not hold:
            rec = recover_on_main(date)
            if rec["ok"]:
                recovered = rec
                say(f"self-recovery: republished {', '.join(rec['branches'])} to main ({rec['sha'][:7]})")
            else:
                # No API call at all this run (₹0): collecting would add papers
                # whose claims need (paid) embeddings before the site can be
                # rebuilt for free, so main's data stays exactly as it is and
                # the next run recovers once the gate passes.
                say("self-recovery FAILED: no API calls this run (₹0); batches already paid for wait for "
                    "the next run")
                lr = ledger_inr()
                status = "self-recovery failed — nothing spent, the site was not changed"
                if infra_only(rec["gate_res"]):
                    status += f" ({INFRA_BROWSER}; not a site failure)"
                body = issue_body(date, status, p1=[],
                                  p2=[], diff=None, spent=0.0, ledger=lr, budget=core.Budget(0.0),
                                  gate_res=rec["gate_res"], money=money.status(ref),
                                  note=(f"{', '.join(rec['branches'])} failed its gates earlier; republishing it "
                                        "from main still fails (below). This run made no API calls and spent ₹0; "
                                        "batches already paid for are collected by the first run that recovers. "
                                        "Fix the failing gate on main; the next run recovers by itself (or "
                                        f"republish now: republish_branch {rec['branches'][0]})."))
                say(f"issue: {issues.upsert(title, body, ['weekly-grow', 'needs-action'])}")
                print(failure_block(rec["gate_res"]), flush=True)
                return 1
        # PREFLIGHT: nothing is spent unless the fresh checkout passes
        if recovered:
            # every gate (a superset of preflight) just passed on this tree
            pre = [{"gate": "preflight: covered by the self-recovery gates", "ok": True, "tail": "", "failed": []}]
            say("preflight: covered (self-recovery ran every gate on this tree)")
        else:
            pre = preflight_checks()
        if not all(g["ok"] for g in pre):
            block = failure_block(pre)
            body = issue_body(date, "preflight failed — nothing spent, nothing submitted", p1=[], p2=[],
                              diff=None, spent=0.0, ledger=ledger_inr(), budget=budget, gate_res=pre,
                              note="The full tests or typecheck failed on the fresh checkout BEFORE any paid "
                                   "step, so the run stopped. Fix the failing tests below and run again.")
            say(f"issue: {issues.upsert(title, body, ['weekly-grow', 'needs-action'])}")
            print(block, flush=True)
            return 3
        _reset_rest()          # the preflight build must not leave the tree dirty
        l0 = ledger_inr()
        a0 = anthropic_inr()
        manual, run_budget, build_queued = run_controls()
        mode, target = run_options()
        settings = gplan.load()
        mstat = money.status(ref, manual_cap_inr=run_budget)
        weekly = mstat["run_budget_inr"]             # min(per-run cap, manual cap, money available)
        if os.environ.get("WEEKLY_BUDGET_INR"):        # optional owner override: can only lower it
            weekly = min(weekly, float(os.environ["WEEKLY_BUDGET_INR"]))
        # Every paid call in this process is refused past this ledger total
        # (call time, every path). Collecting batches submitted by an EARLIER
        # run records money that run already committed, so that is added on
        # top: this run's cap is for this run's new spending only.
        pend0 = money.pending_inr()
        os.environ["RUN_CAP_LEDGER_INR"] = str(round(l0[0] + pend0 + weekly, 6))
        say(f"{'manual' if manual else 'scheduled'} run: mode {mode}, target {target} papers, budget "
            f"₹{weekly:.2f} (per-run cap ₹{settings.per_run_cost_cap_inr:.2f}"
            + (f", run_budget_inr ₹{run_budget:.2f}" if run_budget is not None else "")
            + f", available ₹{mstat['available_inr']:.2f}); queued builds "
            f"{'allowed' if build_queued else 'skipped'}")
        exhausted = mstat["remaining_inr"] < 1.0
        # a conflicting branch, or no test browser (this run cannot publish):
        # collect what was paid for, start nothing new
        infra = None if browser_ok() else BROWSER_HOLD
        no_new_paid = bool(hold or infra)
        if no_new_paid or exhausted:
            weekly = 0.0
            note = " ".join(x for x in (hold, infra) if x) or "Budget exhausted: " + BUDGET_EXHAUSTED_ACTION
        budget = core.Budget(weekly)
        say(f"money: remaining ₹{mstat['remaining_inr']:.2f}, available ₹{mstat['available_inr']:.2f}, "
            f"this run's budget ₹{weekly:.2f}")
        cl = make_clients()
        record_run(date)       # clients built (secrets present): pushed with the first checkpoint
        before = items_snapshot()
        published = site_papers()
        # Phase 1a: collect earlier runs' growth batches (already paid for),
        # and finish any sync extraction a stopped run left (free, from the cache)
        collected: dict[str, dict] = {}
        for slug in core.grow_slugs():
            fin = core.finish_inflight(slug, ref=ref)
            if fin:
                say(f"sync {slug}: {fin['status']}: added={len(fin['added'])}")
                p1.append(fin)
            try:
                r = core.collect(slug, cl, ref=ref)
            except Exception as e:  # noqa: BLE001
                why = core.money_error(e)
                if why is None:
                    raise core.GrowStop(f"Gemini or data error while collecting {slug}: {type(e).__name__}: {e}",
                                        "Usually transient (retried with backoff already). Nothing is lost: the "
                                        "saved batch state and the ledger were committed, and next week's run "
                                        "resumes. To retry sooner, run “Weekly grow” from the Actions tab.") from None
                holder = json.loads(core.pending_path(slug).read_text()).get("provider") or "gemini"
                cl.purse.refuse(holder, why)               # it answers nothing without credit: start no paid work there
                note = money_note(cl)
                if holder == "gemini":
                    budget.weekly_inr = 0.0
                r = {"slug": slug, "status": f"its batch waits, already paid for ({why})", "added": []}
            back = core.release_waiting(slug, ref=ref)     # read by an earlier run, not indexed then
            if back:
                r["added"] = r["added"] + [f"openalex:{e['wid']}" for e in back]
                r["added_titles"] = r.get("added_titles", []) + [e["title"] for e in back]
                r["status"] = "collected" if r["status"] == "nothing pending" else r["status"]
                r.setdefault("failed", [])
                say(f"collect {slug}: {len(back)} paper(s) that waited for an earlier run's money are back")
            say(f"collect {slug}: {r['status']} added={len(r['added'])}")
            collected[slug] = r
        # Phase 1b: budget-gated follow-on checks, in the FAIR order (owed work
        # first, then the library served longest ago); skipped steps are owed
        if cl.haiku and mode == "batch":
            from backend.app.grow import haiku
            budget.held = min(haiku.reserve_inr(target), budget.weekly_inr)
        for slug in core.fair_order(list(collected), "followon"):
            r = collected[slug]
            try:
                r["followon"] = core.followon(slug, cl, budget, hold=lambda s_: hold_papers(p1 + [r], published, ref, [s_]))
            except Exception as e:  # noqa: BLE001
                raise core.GrowStop(f"Gemini or data error in the follow-on checks for {slug}: "
                                    f"{type(e).__name__}: {e}",
                                    "Usually transient. Nothing is lost: saved batch states and the ledger were "
                                    "committed, and next week's run resumes.") from None
            say(f"follow-on {slug}: {json.dumps(r['followon'], default=str)[:400]}")
            owed = core.followon_owed(r["followon"])
            core.record_fairness(slug, "followon", served=not owed, ref=ref, owed=owed)
            if owed:
                r["followon_owed"] = owed
            if r["followon"].get("money_refused"):
                note = money_note(cl, r["followon"]["money_refused"])
                budget.weekly_inr = 0.0            # nothing new for the rest of this run
        budget.held = 0.0
        p1.extend(collected[s_] for s_ in collected)
        hold_papers(p1, published, ref)
        checkpoint(date, "collected and checked")
        # Libraries being built by the workflow: finish them (already paid for)
        for lib in queued.building():
            fo_ok, fo_why = queued_finish_followon(manual=manual, build_queued=build_queued, no_new_paid=no_new_paid)
            broke = bool(cl.purse and "gemini" in cl.purse.refused)
            if broke:
                fo_ok, fo_why = False, "the provider is out of credit"
            try:
                with queued_money(run_budget):
                    r = queued.finish(lib, cl, mock=cl.mock, paid_followon=fo_ok, why_not=fo_why)
            except Exception as e:  # noqa: BLE001
                if core.money_error(e):
                    broke = True
                    note = money_note(cl, core.money_error(e))
                    budget.weekly_inr = 0.0
                    r = {"status": "waiting for money (stays 'building'; resumes when money is available)"}
                else:
                    raise core.GrowStop(f"error while finishing the {lib['slug']} library: {type(e).__name__}: {e}",
                                        "Usually transient. The batch state was saved; next week's run resumes.") from None
            say(f"build {lib['slug']}: {r.get('status')}")
            builds.append({"slug": lib["slug"], "status": r.get("status"), "no_money": broke,
                           "detail": "new library published" if r.get("status") == "built" else None})
        if builds:
            checkpoint(date, "queued library steps")
        say(corrections_step())
        say(retractions_step())
        regenerate()
        # Phase 2: new candidates for every growing library: the run's target
        # split by fair rotation, a widening search per library, then the
        # budget shared round-robin (a library that ran out frees its share)
        prepared, errs = {}, []
        if cl.purse and "gemini" in cl.purse.refused:
            # new papers could be read (Claude) but not indexed (Gemini): none is bought
            budget.weekly_inr = 0.0
            note = note or money_note(cl)
        if budget.weekly_inr > 0:
            plan_info = plan_phase2(cl, budget, ref=ref, target=target, mode=mode, settings=settings,
                                    available=mstat["available_inr"], errs=errs)
            prepared, order, picked = plan_info.pop("_prepared"), plan_info.pop("_order"), plan_info.pop("_picked")
            if errs and not any(pr["funnel"]["seen"] for pr in prepared.values()):
                raise core.GrowStop("OpenAlex errors (after retries): " + "; ".join(errs[:5]),
                                    "Check that the OPENALEX_API_KEY secret is valid and that api.openalex.org is "
                                    "up. Nothing is lost; the next run tries again.")
            if not any(": OpenAlex" in x for x in errs):
                record_searched(date, ref)
            if errs:
                note = ((note or "") + " OpenAlex notes (search continued): " + "; ".join(errs[:5])).strip()
            broke = None                  # set once the provider refuses: no other library is tried
            for slug in order:
                pr = prepared[slug]
                try:
                    if broke:
                        r = {"slug": slug, "submitted": 0, "note": broke, "no_money": bool(picked[slug])}
                    elif mode == "sync":
                        r = core.extract_sync(slug, cl, budget, picked[slug], ref=ref,
                                              checkpoint=lambda what: checkpoint(date, what))
                        if r.get("added") or r.get("failed"):
                            p1.append({"slug": slug, **{k: r[k] for k in ("status", "added", "added_titles",
                                                                          "failed", "scope_excluded") if k in r}})
                        if r.get("money_refused"):
                            broke = "stopped: no money for paid steps"
                            note = money_note(cl, r["money_refused"])
                            r.update(note=broke, no_money=True)
                    else:
                        r = core.submit(slug, cl, budget, picked[slug], ref=ref)
                except Exception as e:  # noqa: BLE001
                    why = core.money_error(e)
                    if why:
                        note = money_note(cl, why)
                        refused = bool(cl.purse and cl.purse.refused)
                        r = {"slug": slug, "submitted": 0, "no_money": True,
                             "note": "refused by the provider: out of credit" if refused else "refused by the money rule"}
                        broke = "not tried: the provider is out of credit" if refused else None
                    else:
                        raise core.GrowStop(f"Gemini error while submitting {slug}: {type(e).__name__}: {e}",
                                            "Usually transient; next week's run tries again.") from None
                r.setdefault("mode", mode)
                r.update(candidates=pr["candidates"], dropped=pr["dropped"], note=r.get("note") or pr.get("note"))
                # served: it got papers, or it had nothing to submit (not starved)
                core.record_fairness(slug, "extraction", ref=ref,
                                     served=bool(r.get("submitted")) or not pr["items"])
                say(f"submit {slug}: {r.get('submitted', 0)} papers ({mode}), projected "
                    f"₹{r.get('projected_inr', 0):.2f}")
                p2.append(r)
            checkpoint(date, "submitted" if mode == "batch" else "extracted (sync)")
            if mode == "sync" and any(r.get("added") for r in p2):
                # the new papers' follow-on checks, in this run (budget-gated, bounded per run)
                for slug in [r["slug"] for r in p2 if r.get("added")]:
                    row = next(r for r in reversed(p1) if r["slug"] == slug)
                    fo = core.followon(slug, cl, budget, hold=lambda s_: hold_papers(p1, published, ref, [s_]))
                    row["followon"] = fo
                    if fo.get("money_refused"):
                        note = money_note(cl, fo["money_refused"])
                        budget.weekly_inr = 0.0
                    say(f"follow-on {slug} (sync papers): {json.dumps(fo, default=str)[:300]}")
                hold_papers(p1, published, ref)
                checkpoint(date, "follow-on checks for the sync papers")
                regenerate()
        # A queued library: at most one per run, only if allowed at all
        # (queued_start_decision), affordable under the money rule, and only
        # after a FREE dry run of its build passes every gate.
        started = 0
        allowed, why = queued_start_decision(weekly_inr=budget.weekly_inr, hold=bool(hold),
                                             recovery_failed=bool(recovery_failed),
                                             building=bool(queued.building()), build_queued=build_queued,
                                             started_this_run=started)
        if cl.purse and "gemini" in cl.purse.refused:
            allowed, why = False, "the provider is out of credit"
        if infra:
            allowed, why = False, f"{INFRA_BROWSER} (no new paid work)"
        q = registry_queued()
        if not allowed and q:
            say(f"queued libraries: none started ({why})")
            builds.append({"slug": q[0]["slug"], "status": "not started this run", "detail": why,
                           "no_money": why in ("no money this run", "the provider is out of credit")})
        if allowed:
            rem = money.status(ref)["remaining_inr"] - budget.committed
            for lib in q:
                queued.apply_core_scope(lib)          # free; only in-scope papers are built
                queued.open_fulltext(lib, cl)         # free; full text changes the projection (about 3x)
                proj = queued.projection_inr(lib)
                if not gplan.queued_affordable(proj, rem, budget.weekly_inr, settings):
                    builds.append({"slug": lib["slug"], "status": "waiting for money",
                                   "detail": f"needs ₹{proj * 1.5 + settings.queued_reserve_runs * budget.weekly_inr:.2f} "
                                             f"(projection x1.5 + {settings.queued_reserve_runs} runs of growth), "
                                             f"₹{rem:.2f} remains"})
                    break
                # pace (config/growth.json): at most N starts a month, and never
                # into the minimum weekly growth reserve
                st_now = money.status(ref)
                pace = queued.pace_check(proj_inr=proj, available_inr=st_now["available_inr"],
                                         growth_committed_inr=budget.committed,
                                         runs_after=settings.queued_reserve_runs, ref=ref)
                say(f"queued {lib['slug']}: projected ₹{proj:.2f}; pace: {pace['reason']} "
                    f"(₹{pace['left_after_inr']:.2f} left after it, growth per run after "
                    f"₹{pace['growth_per_run_after_inr']})")
                if not pace["ok"]:
                    builds.append({"slug": lib["slug"], "status": "waiting (pace)", "detail": pace["reason"]})
                    if pace["blocked_by"] == "month":
                        break                         # no queued build this month at all
                    continue                          # a cheaper queued library may still fit
                dg = dry_gate(lib["slug"])
                if not dg["ok"]:
                    dry_fail.append({"slug": lib["slug"], **dg})
                    builds.append({"slug": lib["slug"], "status": "skipped this week: its free dry run failed "
                                   "(₹0 spent)", "detail": dg["detail"]})
                    continue                          # the next queued library may still go (one per run)
                try:
                    with queued_money(run_budget):
                        r = queued.start(lib, cl)
                except Exception as e:  # noqa: BLE001
                    if not core.money_error(e):
                        raise
                    refused = bool(cl.purse and cl.purse.refused)
                    if refused:
                        note = money_note(cl)
                    builds.append({"slug": lib["slug"], "status": "waiting for money", "no_money": True,
                                   "detail": "the provider is out of credit" if refused else "refused by the money rule"})
                    break
                started += 1
                queued.record_start(lib["slug"], date, f"weekly run of {date}: projected ₹{proj:.2f}")
                say(f"queued {lib['slug']}: dry run passed; submitted {r.get('submitted')} papers, "
                    f"projected ₹{proj:.2f}")
                checkpoint(date, f"queued {lib['slug']} submitted")
                builds.append({"slug": lib["slug"], "status": "building (extraction submitted)",
                               "detail": f"free dry run: {dg['detail']}; projected ₹{proj:.2f}; finishes next week"})
                break
        sh([PY, "-m", "backend.app.grow.home"])         # the search date is known only now
        diff = diff_items(before, items_snapshot())
    except Exception as exc:  # noqa: BLE001  (GrowStop or anything unexpected)
        stop = exc if isinstance(exc, core.GrowStop) else core.GrowStop(
            f"unexpected error: {type(exc).__name__}: {exc}",
            "Open this run's log in the Actions tab. The site was not changed; anything already paid for "
            "was committed as bookkeeping and the next run resumes.")
        say(f"STOP: {stop.what}")
        l1 = ledger_inr() if l0[1] else l0
        try:
            mstat = money.status(ref, manual_cap_inr=run_controls()[1])   # after this run's spending
        except Exception:  # noqa: BLE001
            pass
        if published:
            try:                    # the data left on main must stay buildable for free
                hold_papers(p1, published, ref)
            except Exception as e:  # noqa: BLE001
                say(f"could not set the unindexed papers aside: {type(e).__name__}")
        kept = publish_bookkeeping(date, f"weekly grow {date}: bookkeeping only ({stop.what[:50]})")
        body = issue_body(date, "stopped cleanly — the site was not changed", p1=p1, p2=p2, diff=diff,
                          spent=l1[0] - l0[0], ledger=l1, budget=budget, gate_res=None,
                          stop=(redact(stop.what), stop.action), money=mstat or None, builds=builds,
                          plan_info=plan_info,
                          note=(f"Paid work committed to main as bookkeeping ({kept})." if kept else None))
        say(f"issue: {issues.upsert(title, body, ['weekly-grow', 'needs-action'])}")
        return 2

    l1 = ledger_inr()
    mstat = money.status(ref, manual_cap_inr=run_controls()[1])
    added: dict[str, int] = {}
    for r in p1:
        added[r["slug"]] = added.get(r["slug"], 0) + len(r.get("added", []))
    changelog(date, [f"{s_}: {n} papers added" for s_, n in added.items()]
              + [f"new library {b['slug']}: {b['status']}" for b in builds]
              + diff_lines(diff)
              + [f"spend recorded ₹{l1[0] - l0[0]:.2f} (Gemini), ₹{anthropic_inr() - a0:.2f} (Anthropic); Gemini remaining ₹{mstat['remaining_inr']:.2f}"])
    fingerprint(date, None, l1, diff)
    gate_res = gates()
    fingerprint(date, gate_res, l1, diff)
    ok = all(g["ok"] for g in gate_res)
    live = None
    sha = None
    if ok:
        _record_resolved(_ON_MAIN_BRANCHES, f"its paid data was already on main; the site was republished by "
                                            f"the weekly run of {date} (branch kept, never deleted)")
        try:
            sha = publish_main(date)
        except MainMoved as e:
            ok = False
            gate_res = gate_res + (e.gate_res or [{"gate": "publish to main (main moved underneath)", "ok": False,
                                                   "failed": [], "tail": str(e)}])
    if ok:
        status = f"published to main ({sha[:7]})"
        wait = int(os.environ.get("GROW_LIVE_WAIT_S", "300"))
        say(f"waiting {wait}s for the deployment")
        time.sleep(wait)
        r = sh([PY, "tools/live-check.py", SITE, "--vercel-host", vercel_host()], check=False, timeout=600)
        live = (r.returncode == 0, redact(r.stdout + r.stderr))
        if not live[0]:
            status += " — LIVE CHECK FAILED"
        branch = None
    else:
        publish_bookkeeping(date, f"weekly grow {date}: bookkeeping only (publish gates failed)", keep_rest=True)
        branch = publish_branch(date, f"weekly grow {date}: publish gates failed")
        status = "publish gates failed — the site was not changed"
        if infra_only(gate_res):
            status += f" ({INFRA_BROWSER}; not a site failure — the next run republishes it)"
        elif infra:
            status += (f" ({INFRA_BROWSER}: the browser gates could not run and the share images were not "
                       "regenerated; the next run republishes it)")
    if note and note.startswith("Budget exhausted"):
        status += " — BUDGET EXHAUSTED"
    elif note and note.startswith("Out of credit"):
        status += " — OUT OF CREDIT, paid steps skipped"
    if recovered:
        note = (f"Self-recovery: {', '.join(recovered['branches'])} republished to main "
                f"({recovered['sha'][:7]}) before any new paid work; every gate passed; ₹0. "
                + (note or "")).strip()
    for d in dry_fail:
        note = ((note or "") + f" Queued library {d['slug']} skipped this week: its free dry run failed "
                f"({d['detail']}); ₹0 spent on it. Details below.").strip()
        gate_res = gate_res + [g for g in d.get("gate_res", []) if not g["ok"]]
    body = issue_body(date, status, p1=p1, p2=p2, diff=diff, spent=l1[0] - l0[0], ledger=l1,
                      budget=budget, gate_res=gate_res, branch=branch, live=live, money=mstat,
                      builds=builds, note=note, plan_info=plan_info, skipped=skipped_lines(
                          p1, p2, builds, searched=no_new_paid or plan_info is not None))
    needs = not ok or (live is not None and not live[0]) or bool(note) or bool(unexplained(diff))
    labels = ["weekly-grow"] + (["needs-action"] if needs else [])
    say(f"issue: {issues.upsert(title, body, labels)}")
    block = failure_block(gate_res)
    if block:
        print(block, flush=True)       # last thing in the log
    return 0 if ok and (live is None or live[0]) else 1


def gates_only_rows(pre: list[dict], res: list[dict] | None) -> list[dict]:
    """The one list of rows a gates_only run reports AND is judged by:
    the preflight checks, then every later gate (rows that only restate a
    preflight pass are dropped, so each check appears once)."""
    return list(pre) + [g for g in (res or []) if not g.get("note")]


def gates_only_summary(date: str, rows: list[dict]) -> str:
    bad = sum(not g["ok"] for g in rows)
    return "\n".join([f"## Weekly grow — gates only ({date}): "
                      + ("all passed" if not bad else f"{bad} FAILED"), "",
                      "| gate | result |", "|:--|:--|",
                      *[f"| {g['gate']} | {'PASS' if g['ok'] else 'FAIL (infrastructure)' if g.get('infra') else 'FAIL'} |"
                        for g in rows], ""])


def gates_only(date: str) -> int:
    """Zero-spend proof run: no API call, no batch submit or collect, no
    publish, ledger untouched, no Issue. Preflight on the fresh checkout,
    then regenerate (free) and EVERY gate, on the runner. The job summary is
    written once, as one table of every row, and the exit code is non-zero
    if ANY row in that table failed."""
    say(f"GATES ONLY {date}: no API calls, nothing submitted, collected or published")
    led0 = (ROOT / "data" / "spend_ledger.json").read_bytes()
    pre = preflight_checks()
    res = None
    if all(g["ok"] for g in pre):
        # exactly what a run's gates face: the site regenerated from the
        # current data first (free), then EVERY gate (after a failed run the
        # data on main is ahead of the site until it is republished)
        _reset_rest()
        regenerate()
        res = gates()
    rows = gates_only_rows(pre, res)
    if (ROOT / "data" / "spend_ledger.json").read_bytes() != led0:   # must never happen
        rows.append({"gate": "ledger untouched", "ok": False, "failed": [],
                     "tail": "data/spend_ledger.json changed during a gates_only run"})
    summary = gates_only_summary(date, rows)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary + "\n")
    print(summary, flush=True)
    block = failure_block(rows)
    if block:
        print(block, flush=True)
    _reset_rest()
    return 0 if rows and all(g["ok"] for g in rows) else 1


def republish(branch: str, date: str) -> int:
    """Zero-spend republish of a failed run (manual only, no API keys, the
    ledger untouched). The branch's paid data must already be on main (or be
    brought over without conflict); the site is regenerated on current main
    (with any fixes since), every gate runs, and main is fast-forwarded only
    if all pass. The branch is recorded as resolved, never deleted."""
    title = f"Weekly grow — {branch.split('/', 1)[-1]}"
    say(f"REPUBLISH {branch}: no API calls, nothing submitted or collected")
    if not re.fullmatch(r"grow/\d{4}-\d{2}-\d{2}(?:-\d{1,3})?", branch):
        say(f"refused: {branch!r} is not a grow/<date> branch")
        return 2
    if git("status", "--porcelain"):
        say("refused: the checkout is not clean")
        return 2
    if not git("ls-remote", "--heads", "origin", branch):
        say(f"refused: no branch {branch} on origin")
        return 2
    led0 = (ROOT / "data" / "spend_ledger.json").read_bytes()
    state, files = branch_data_state(branch)
    say(f"{branch}: paid data {state}" + (f" ({len(files)} files)" if files else ""))
    if state == "stranded":
        body = (f"**Status:** republish of `{branch}` refused — nothing changed\n\nThe branch and main both "
                f"changed these data files since the branch was made, so they cannot be combined "
                f"automatically:\n\n" + "\n".join(f"- `{f}`" for f in files))
        say(f"issue: {issues.upsert(title, body, ['weekly-grow', 'needs-action'])}")
        return 2
    if state == "recoverable":
        git("checkout", f"origin/{branch}", "--", *files)
    before = items_snapshot()
    regenerate()
    diff = diff_items(before, items_snapshot())
    rec = f"docs/releases/{branch.split('/', 1)[-1]}.json"
    if not (ROOT / rec).exists():                    # the failed run's own record
        shown = sh(["git", "show", f"origin/{branch}:{rec}"], check=False)
        if shown.returncode == 0:
            (ROOT / rec).write_text(shown.stdout)
    changelog(f"{date} (republished {branch})", diff_lines(diff) or ["no change to the results"])
    gate_res = gates()
    led_ok = (ROOT / "data" / "spend_ledger.json").read_bytes() == led0
    if not led_ok:
        gate_res.append({"gate": "ledger untouched", "ok": False, "failed": [], "tail": "ledger changed"})
    ok = all(g["ok"] for g in gate_res)
    lines = [f"- {'✅' if g['ok'] else '❌'} {g['gate']}" for g in gate_res]
    if ok:
        _record_resolved([branch], f"republished to main on {date} by the zero-spend republish mode "
                                   "(every gate passed; branch kept, never deleted)")
        fingerprint(date, gate_res, ledger_inr(), diff)
        sha = publish_main(date)
        body = "\n".join([f"**Status:** republished from `{branch}` to main ({sha[:7]}); nothing spent", "",
                          "## Results", "", *[f"- {x}" for x in diff_lines(diff)], "", "## Gates", "", *lines])
        say(f"issue: {issues.upsert(title, body, ['weekly-grow'])}")
        issues.close(title, f"Republished to main in {sha[:7]}; every gate passed.")
        return 0
    block = failure_block(gate_res)
    body = "\n".join([f"**Status:** republish of `{branch}` failed a gate — main and the site unchanged; "
                      "nothing spent", "", *lines, "", "```", block[-6000:], "```"])
    say(f"issue: {issues.upsert(title, body, ['weekly-grow', 'needs-action'])}")
    print(block, flush=True)
    _reset_rest()
    return 1


def run_controls() -> tuple[bool, float | None, bool]:
    """(manual?, run budget or None, build queued libraries?). Manual runs
    (workflow_dispatch) use the inputs; scheduled runs keep the money rule
    and may build a queued library when it is affordable."""
    manual = os.environ.get("GROW_EVENT") == "workflow_dispatch"
    if not manual:
        return False, None, True
    raw = (os.environ.get("GROW_RUN_BUDGET_INR") or "").strip()     # empty: the per-run cap (config/growth.json)
    return (True, max(0.0, float(raw)) if raw else None,
            os.environ.get("GROW_BUILD_QUEUED", "false").lower() == "true")


class queued_money:
    """Queued (new) libraries have their own approval rule (affordability
    with queued_reserve_runs, the monthly limit, the growth reserve, the free
    dry run), so the per-run GROWTH cap (per_run_cost_cap_inr) does not apply
    to their start and finish: inside this block only the money rule's
    ceiling is enforced at call time. A manual run's explicit run_budget_inr
    still caps everything, queued steps included."""

    def __init__(self, manual_cap: float | None):
        self.manual_cap, self.saved = manual_cap, None

    def __enter__(self):
        if self.manual_cap is None:
            self.saved = os.environ.pop("RUN_CAP_LEDGER_INR", None)
        return self

    def __exit__(self, *exc):
        if self.saved is not None:
            os.environ["RUN_CAP_LEDGER_INR"] = self.saved
        return False


def run_options() -> tuple[str, int]:
    """(mode, target papers). Scheduled runs: config/growth.json. Manual runs
    may choose the mode (batch|sync) and the target (target_papers); an
    invalid value stops the run before anything is spent."""
    from backend.app.grow import plan as gplan
    from backend.app.grow.core import GrowStop
    st = gplan.load()
    mode, target = st.mode, st.target_papers_per_run
    if os.environ.get("GROW_EVENT") == "workflow_dispatch":
        m = (os.environ.get("GROW_MODE") or "").strip().lower()
        t = (os.environ.get("GROW_TARGET_PAPERS") or "").strip()
        if m:
            if m not in gplan.MODES:
                raise GrowStop(f"invalid mode {m!r}", "Use mode batch or sync (nothing was spent).")
            mode = m
        if t:
            if not t.isdigit() or not 0 <= int(t) <= 500:
                raise GrowStop(f"invalid target_papers {t!r}", "Use a whole number from 0 to 500 (nothing was spent).")
            target = int(t)
    if mode == "sync" and (os.environ.get("EXTRACTION_PROVIDER") or "").strip().lower() == "anthropic":
        raise GrowStop("mode sync is not available with the anthropic provider",
                       "Use mode batch, or provider gemini (nothing was spent).")
    return mode, target


def run_label(date: str) -> str:
    """The run's label: its date, or date-2, date-3... when an earlier run
    that day already has a grow/ branch or a row in data/grow/runs.json (every
    run records itself there, pushed with its first checkpoint; manual runs
    can start any time). Labels the Issue, the grow/<label> branch and
    docs/releases/<label>.json, so a later run never overwrites an earlier
    run's report or record."""
    taken = set(_REMOTE_GROW)
    rp = ROOT / "data" / "grow" / "runs.json"
    if rp.exists():
        taken |= {r["label"] for r in json.loads(rp.read_text()).get("runs", [])}
    taken = {t.removeprefix("grow/") for t in taken}
    if date not in taken:
        return date
    n = 2
    while f"{date}-{n}" in taken:
        n += 1
    return f"{date}-{n}"


def record_run(label: str) -> None:
    """data/grow/runs.json: one row per growth run (committed with the run's
    first checkpoint or bookkeeping push): its label, start time and event."""
    rp = ROOT / "data" / "grow" / "runs.json"
    d = json.loads(rp.read_text()) if rp.exists() else {"runs": []}
    d["runs"].append({"label": label, "started_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                      "event": os.environ.get("GROW_EVENT", "workflow_dispatch"),
                      "mode": (os.environ.get("GROW_MODE") or "").strip() or None})
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(d, indent=1) + "\n")


def record_searched(label: str, ref: dt.date) -> None:
    """This run's search for new papers finished in every library (home.json)."""
    rp = ROOT / "data" / "grow" / "runs.json"
    d = json.loads(rp.read_text())
    next(r for r in reversed(d["runs"]) if r["label"] == label)["searched_on"] = ref.isoformat()
    rp.write_text(json.dumps(d, indent=1) + "\n")


def plan_phase2(cl, budget, *, ref: dt.date, target: int, mode: str, settings, available: float,
                errs: list[str]) -> dict:
    """Free planning of Phase 2 (no paid call): the fair order, each
    library's share of the target, the widening search per library (one
    OpenAlex call budget for the whole run), and the round-robin allocation
    within the run's budget. Used by the run and by the dry run. Returns the
    plan_info shown in the Issue (plus _prepared/_order/_picked)."""
    from backend.app.grow import core
    from backend.app.grow import plan as gplan
    slugs = list(core.grow_slugs())
    papers = {s_: len(json.loads((ROOT / "data/domains" / s_ / "prelabelled.json").read_text())["entries"])
              for s_ in slugs}
    order0 = core.fair_order(slugs, "extraction", papers=papers)
    shares = gplan.split_target(target, order0, settings.library_weights)
    oa = core.CallBudget(cl.openalex, settings.openalex_max_calls_per_run)
    prepared = {s_: core.prepare(s_, cl, ref=ref, errors=errs, need=gplan.candidate_need(shares[s_], settings), oa=oa)
                for s_ in order0}
    order = core.fair_order(list(prepared), "extraction", papers=papers,
                            candidates={s_: len(prepared[s_]["items"]) for s_ in prepared})
    say("allocation order (fair): " + ", ".join(order))
    picked = core.allocate(prepared, budget, papers, order, target=target, mode=mode,
                           weights=settings.library_weights)
    key, other = ("inr_sync", "inr") if mode == "sync" else ("inr", "inr_sync")
    planned = sum(len(v) for v in picked.values())
    proj = sum(it[key] for v in picked.values() for it in v)
    proj_other = sum(it[other] for v in picked.values() for it in v)
    over = sum(pr["dropped"].get("over this run's budget", 0) for pr in prepared.values())
    exhausted = {s_: pr["funnel"]["short"] for s_, pr in prepared.items() if pr["funnel"].get("exhausted")}
    info = {"target": target, "mode": mode, "shares": shares, "planned": planned, "projected_inr": proj,
            "projected_other_inr": proj_other, "openalex_calls": oa.calls,
            "openalex_limit": settings.openalex_max_calls_per_run,
            "funnels": {s_: prepared[s_]["funnel"] for s_ in order}, "picked": {s_: len(picked[s_]) for s_ in order},
            "shortfall": gplan.shortfall_reasons(target=target, planned=planned, budget_inr=budget.weekly_inr,
                                                 cap_inr=settings.per_run_cost_cap_inr, available_inr=available,
                                                 exhausted=exhausted, over_budget=over),
            "_prepared": prepared, "_order": order, "_picked": picked}
    for x in info["shortfall"]:
        say(f"shortfall: {x}")
    return info


# Run-time model for the dry run (minutes). FIXED_MIN: the median of the last
# four scheduled runs on GitHub (27.3-29.7 min, 19 Oct - 9 Nov 2026: install,
# preflight, collect, follow-on checks, regenerate, every gate, publish and the
# 5-minute live-check wait), which added 3-7 papers each. The rest scales with
# the run: one OpenAlex call ~0.7 s, one open-full-text fetch ~3 s, one sync
# extraction ~30 s (abstract) or ~60 s (full text) one after another under
# the RPM/TPM limiter, and the follow-on batches' waits ~10 min + 0.3 min per
# new paper. An estimate, not a measurement; the job timeout is 330 min.
FIXED_MIN = 28.0


def estimate_minutes(*, mode: str, papers: int, fulltext: int, calls: int, kept: int) -> float:
    m = FIXED_MIN + calls * 0.7 / 60 + kept * 3 / 60 + 10 + 0.3 * papers
    if mode == "sync":
        m += ((papers - fulltext) * 30 + fulltext * 60) / 60
    return round(m, 1)


def followon_ratio(runs: int = 5) -> float:
    """Follow-on spend (disagreement checks, future-work matcher, method-
    transfer confirmation, embeddings) per rupee of growth extraction, over
    the ledger's last `runs` growth-run days: days with growth extraction
    (grow_extract_*) and no library build (extract_<library>_batch), so a
    new library's one-off classification is not counted as growth's. Used
    only to ESTIMATE follow-on cost for new papers in the dry run; a run's
    real follow-on checks are budget-gated. 0.5 if there is no history."""
    from collections import defaultdict
    from backend.app.extraction.money import IST
    led = json.loads((ROOT / "data" / "spend_ledger.json").read_text())
    by_day: dict[str, dict[str, float]] = defaultdict(lambda: {"ext": 0.0, "fo": 0.0, "build": 0.0})
    for e in led.get("entries", []):
        day = dt.datetime.fromtimestamp(float(e.get("ts", 0)), IST).date().isoformat()
        stage, cost = e.get("stage") or "", float(e.get("cost_inr", 0))
        if stage.startswith("grow_extract"):
            by_day[day]["ext"] += cost
        elif stage.startswith("extract_"):
            by_day[day]["build"] += cost
        elif stage.startswith(("grow_contradiction", "fw_match", "hole_confirm", "grow_embed", "embed_fw")):
            by_day[day]["fo"] += cost
    days = [d for d in sorted(by_day) if by_day[d]["ext"] > 0 and by_day[d]["build"] == 0][-runs:]
    ext = sum(by_day[d]["ext"] for d in days)
    fo = sum(by_day[d]["fo"] for d in days)
    return round(fo / ext, 3) if ext > 0 else 0.5


def dry_run() -> int:
    """What ONE run would do now, without spending anything: the widening
    search per library (free OpenAlex filter calls; mocked with GROW_MOCK=1),
    candidates seen / kept / dropped by reason, the plan within this run's
    budget, the projected cost of the full target in batch and in sync mode,
    the run time, and whether the money allows it. No Gemini call, no
    commit, no Issue. GROW_TARGET_PAPERS / GROW_MODE / GROW_RUN_BUDGET_INR
    override the config like a manual run's inputs."""
    import copy

    from backend.app.corpus import multi_domain_reason as R
    from backend.app.extraction import money
    from backend.app.grow import core
    from backend.app.grow import plan as gplan
    from backend.app.grow.core import Clients
    from backend.app.reasoning import run_library_scorers as S
    os.environ.setdefault("GROW_EVENT", "workflow_dispatch")
    date = os.environ.get("GROW_DATE") or dt.datetime.now(dt.timezone.utc).date().isoformat()
    ref = dt.date.fromisoformat(date)
    _manual, run_budget, _build_queued = run_controls()
    mode, target = run_options()
    settings = gplan.load()
    st = money.status(ref, manual_cap_inr=run_budget)

    class _NoPaid:
        def __getattr__(self, name):
            raise RuntimeError("dry run: no paid call")

    if MOCK:
        from backend.app.grow.mocks import mock_clients
        m = mock_clients()
        cl = Clients(openalex=m.openalex, batch=_NoPaid(), embed=_NoPaid(), llm=_NoPaid(), fulltext=m.fulltext)
    else:
        import httpx
        from backend.app.config import get_settings
        from backend.app.corpus.multi_domain import retrieve_fulltext_one
        from backend.app.refresh.weekly_candidates import LiveOpenAlexClient
        k = get_settings().openalex_api_key
        http = httpx.Client(timeout=25.0, follow_redirects=True, headers={"User-Agent": "ResearchMap/0.3 dry-run"})
        cl = Clients(openalex=LiveOpenAlexClient(k.get_secret_value() if hasattr(k, "get_secret_value") else k),
                     batch=_NoPaid(), embed=_NoPaid(), llm=_NoPaid(),
                     fulltext=lambda e, r: retrieve_fulltext_one(e, r, client=http))
    print(f"DRY RUN {date} — nothing is spent (OpenAlex filter calls only; no Gemini call)")
    print(f"money: ceiling ₹{st['ceiling_inr']:.2f}, ledger ₹{st['ledger_inr']:.2f}, remaining "
          f"₹{st['remaining_inr']:.2f}, pending (submitted, not yet billed) ₹{st['pending_inr']:.2f}, "
          f"available ₹{st['available_inr']:.2f}")
    print(f"settings: target {target} papers, mode {mode}, per-run cap ₹{settings.per_run_cost_cap_inr:.2f}"
          + (f", run_budget_inr ₹{run_budget:.2f}" if run_budget is not None else "")
          + f" -> this run's budget ₹{st['run_budget_inr']:.2f}")
    for c in money.pending_commitments():
        print(f"  pending: {c['file']} — {c['papers']} papers, ₹{c['projected_inr']:.2f} (collected and billed "
              "once by the next live run; its library gets no new search until then)")
    backlog = 0.0
    for slug in core.grow_slugs():
        exts = R.load_extractions(slug)
        pairs = R.compute_shortlist(exts, use_real_embeddings=True, slug=slug, embed_client=_NoPaid())
        done = R.load_classified_keys(slug)
        unseen = sum(1 for p in pairs if (p.from_claim_id, p.to_claim_id) not in done)
        backlog += min(unseen, settings.max_disagreement_pairs_per_run) * R.projected_inr_per_pair()
        backlog += S.fwmatch(slug, dry_run=True, max_items=settings.max_fw_pairs_per_run).get("projected_inr", 0.0)
        backlog += S.confirm(slug, dry_run=True, max_items=settings.max_confirm_leads_per_run).get("projected_inr", 0.0)
    errs: list[str] = []
    info = plan_phase2(cl, core.Budget(st["run_budget_inr"]), ref=ref, target=target, mode=mode,
                       settings=settings, available=st["available_inr"], errs=errs)
    prepared, order = info.pop("_prepared"), info.pop("_order")
    info.pop("_picked")
    papers = {s_: len(json.loads((ROOT / "data/domains" / s_ / "prelabelled.json").read_text())["entries"])
              for s_ in prepared}

    def full(m: str) -> list[dict]:
        prep = copy.deepcopy(prepared)
        picked = core.allocate(prep, core.Budget(1e9), papers, order, target=target, mode=m,
                               weights=settings.library_weights)
        return [it for v in picked.values() for it in v]

    ratio = followon_ratio()
    print("\n| library | share | search need | candidates seen | kept (in scope, new) | planned this run | "
          "tiers (seen/kept) | dropped by reason |")
    print("|:--|--:|--:|--:|--:|--:|:--|:--|")
    for slug in order:
        f = info["funnels"][slug]
        tiers = ", ".join(f"{t['tier']} {t['seen']}/{t['kept']}" for t in f["tiers"]) or "—"
        state = (" (ran out)" if f["exhausted"] else "") + (f" ({f['stopped']})" if f["stopped"] else "")
        print(f"| {slug} | {info['shares'][slug]} | {f['need']} | {f['seen']} | {f['kept']}{state} | "
              f"{info['picked'][slug]} | {tiers} | "
              + ("; ".join(f"{k}: {v}" for k, v in sorted(f["dropped"].items())) or "—") + " |")
    print(f"\nOpenAlex filter calls used: {info['openalex_calls']} (limit {settings.openalex_max_calls_per_run})")
    kept = sum(info["funnels"][s_]["kept"] for s_ in order)
    print(f"\nthis run as configured ({mode}, budget ₹{st['run_budget_inr']:.2f}): {info['planned']} papers, "
          f"projected ₹{info['projected_inr']:.2f} (padded ₹{info['projected_inr'] * 1.5:.2f})")
    for x in info["shortfall"]:
        print(f"  shortfall: {x}")
    print(f"\nthe full target ({target} papers) if money were no limit — {kept} in-scope candidates found:")
    print("| mode | papers | of them full text | extraction ₹ | padded ×1.5 ₹ | follow-on ₹ (est.) | "
          "total padded ₹ | run time (est.) | money allows it? | most papers the money available buys |")
    print("|:--|--:|--:|--:|--:|--:|--:|--:|:--|--:|")
    for m in ("batch", "sync"):
        its = full(m)
        x = sum(it["inr_sync" if m == "sync" else "inr"] for it in its)
        nft = sum(1 for it in its if it["src"] == "fulltext")
        fo = backlog + ratio * sum(it["inr"] for it in its)
        tot = x * 1.5 + fo * 2.0
        cap_ok = tot <= settings.per_run_cost_cap_inr + 1e-9
        money_ok = tot <= st["available_inr"] + 1e-9
        verdict = ("yes" if money_ok and cap_ok else
                   f"money yes, but over the per-run cap ₹{settings.per_run_cost_cap_inr:.2f}" if money_ok else
                   f"NO: needs ₹{tot:.2f}, ₹{st['available_inr']:.2f} available")
        mins = estimate_minutes(mode=m, papers=len(its), fulltext=nft, calls=info["openalex_calls"], kept=kept)
        # the most papers that fit ALL the money available, follow-on included:
        # each rupee of extraction costs 1.5 (padded) + 2 x ratio (follow-on, padded)
        prep = copy.deepcopy(prepared)
        eff = max(0.0, st["available_inr"] - backlog * 2.0) * 1.5 / (1.5 + 2.0 * ratio * (0.5 if m == "sync" else 1.0))
        most = sum(len(v) for v in core.allocate(prep, core.Budget(eff), papers, order, target=target,
                                                  mode=m, weights=settings.library_weights).values())
        print(f"| {m} | {len(its)} | {nft} | {x:.2f} | {x * 1.5:.2f} | {fo:.2f} | {tot:.2f} | ~{mins:.0f} min | "
              f"{verdict} | {most} |")
    print(f"\nfollow-on estimate: the current backlog within the per-run caps (₹{backlog:.2f}) + {ratio:.2f} x "
          "extraction (the ledger's follow-on/extraction ratio over the last 5 growth runs without a library build); "
          "padded x2 in the totals")
    print("note: a live run fetches open full text again; a paper whose PDF was unreachable here but reachable "
          "then costs about 3x more (abstract ~₹0.9, full text ~₹2.7 at the batch rate).")
    if errs:
        print("OpenAlex notes:", "; ".join(errs[:8]))
    return 0


def registry_queued() -> list[dict]:
    from backend.app.api import registry
    return registry.queued()


BOT_NAME, BOT_EMAIL = "researchmap-bot", "researchmap-bot@users.noreply.github.com"


def _identity() -> list[str]:
    """Author of the run's commits. GROW_GIT_NAME / GROW_GIT_EMAIL (repo
    variables) override the bot: once the repository is private, Vercel's
    Hobby plan deploys only commits whose author email is verified on the
    Vercel account owner's GitHub account (docs/OPERATIONS.md, "Private
    repository"), so set GROW_GIT_EMAIL to the owner's GitHub noreply address."""
    name = (os.environ.get("GROW_GIT_NAME") or "").strip() or BOT_NAME
    email = (os.environ.get("GROW_GIT_EMAIL") or "").strip() or BOT_EMAIL
    return ["-c", f"user.name={name}", "-c", f"user.email={email}"]


class MainMoved(RuntimeError):
    """main moved underneath this run and the run's work could not be put on
    the new main (its data conflicts, or the gates fail there). `gate_res`
    holds the gate rows when the gates were the reason."""
    def __init__(self, what: str, gate_res: list[dict] | None = None):
        super().__init__(what)
        self.gate_res = gate_res or []


PUSH_ATTEMPTS = 3        # tries when main moved underneath (each one re-applies, regenerates, re-gates)
NET_TRIES = 4            # tries per push on network errors (backoff GROW_RETRY_BASE_S, default 20 s)


def _push(refspec: str) -> tuple[bool, bool, str]:
    """Push with backoff on network errors. Returns (ok, rejected_because_
    the_remote_moved, stderr). Never forces."""
    base = float(os.environ.get("GROW_RETRY_BASE_S", "20"))
    err = ""
    for k in range(NET_TRIES):
        r = sh(["git", "push", "origin", refspec], check=False)
        if r.returncode == 0:
            return True, False, ""
        err = redact((r.stderr or r.stdout or "").strip())
        if re.search(r"rejected|non-fast-forward|fetch first|stale info", err):
            return False, True, err
        if k < NET_TRIES - 1:
            say(f"push {refspec} failed (attempt {k + 1}/{NET_TRIES}, retrying): {err[-200:]}")
            time.sleep(base * (2 ** k))
    return False, False, err


_MOVED: set[str] = set()


def _mock_move_main(at: str) -> None:
    """Offline e2e only (GROW_MOCK=1, a local stand-in remote): the owner
    pushes a cosmetic site edit to main just before this run's own push
    (GROW_MOCK_MOVE_MAIN=checkpoint|publish), once per run."""
    if not MOCK or os.environ.get("GROW_MOCK_MOVE_MAIN") != at or at in _MOVED:
        return
    _MOVED.add(at)
    import shutil
    import tempfile
    side = Path(tempfile.mkdtemp(prefix="owner-")) / "c"
    url = git("remote", "get-url", "origin")
    sh(["git", "clone", "-q", "-b", "main", url, str(side)])
    css = side / "frontend" / "app" / "globals.css"
    css.write_text(css.read_text() + f"\n/* owner's cosmetic edit during a run ({at}) */\n")
    sh(["git", "-C", str(side), "add", "frontend/app/globals.css"])
    sh(["git", "-C", str(side), "-c", "user.name=owner", "-c", "user.email=owner@example.invalid", "commit",
        "-q", "-m", f"owner: cosmetic edit during a run ({at})"])
    sh(["git", "-C", str(side), "push", "-q", "origin", "HEAD:main"])
    shutil.rmtree(side.parent, ignore_errors=True)       # a full copy of the project: three of them nearly filled the disk
    say(f"(mock) the owner pushed a cosmetic edit to main during this run ({at})")


def _fetch_main() -> None:
    base = float(os.environ.get("GROW_RETRY_BASE_S", "20"))
    for k in range(NET_TRIES):
        if sh(["git", "fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main"], check=False).returncode == 0:
            return
        time.sleep(base * (2 ** k))
    raise RuntimeError("could not fetch origin/main (network) after retries")


def _onto_new_main(paths: tuple[str, ...], msg: str, *, regenerate_and_gate: bool) -> None:
    """main moved: rebuild this run's commit on the new main. Its own changes
    under `paths` (data/ and the run's records) are re-applied with a 3-way
    merge; everything generated is regenerated on the new main and every gate
    runs again. The run's commit is only ever local, so nothing published is
    rewritten. Raises MainMoved when that cannot be done cleanly."""
    _no_git_writes_in_tests("_onto_new_main")
    ours = git("rev-parse", "HEAD")
    _fetch_main()
    base = git("merge-base", ours, "origin/main")
    patch = sh(["git", "diff", "--binary", base, ours, "--", *paths]).stdout
    git("reset", "-q", "--hard", "origin/main")          # local: the run's own unpushed commit only
    if patch.strip():
        r = subprocess.run(["git", "apply", "--3way", "--index", "-"], cwd=ROOT, input=patch,
                           capture_output=True, text=True)
        if r.returncode != 0:
            git("reset", "-q", "--hard", ours)            # back to the run's own commit (for a branch)
            raise MainMoved("this run's data conflicts with what was pushed to main meanwhile: "
                            + redact((r.stderr or r.stdout).strip()[-400:]))
    if regenerate_and_gate:
        regenerate()
        res = gates()
        if not all(g["ok"] for g in res):
            raise MainMoved("the publish gates fail on the new main", res)
    git("add", "-A")
    if git("diff", "--cached", "--name-only"):
        git(*_identity(), "commit", "-q", "-m", msg)


def publish_main(date: str, msg: str | None = None) -> str:
    """Commit everything and push to main (fast-forward only). If main moved
    underneath, the work is rebuilt on the new main (re-applied, regenerated,
    every gate rerun) and pushed again, at most PUSH_ATTEMPTS times."""
    _no_git_writes_in_tests("publish_main")
    msg = msg or (f"weekly grow {date}\n\nAutomated by .github/workflows/weekly-grow.yml; "
                  f"see docs/releases/{date}.json and docs/CHANGELOG.md.")
    git("add", "-A")
    git(*_identity(), "commit", "-q", "-m", msg)
    _mock_move_main("publish")
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        ok, moved, err = _push("HEAD:main")
        local = git("rev-parse", "HEAD")
        remote = git("ls-remote", "origin", "refs/heads/main").split()[0:1]
        if ok and remote == [local]:
            say(f"pushed main {local[:7]} (ls-remote agrees)")
            return local
        if not moved or attempt == PUSH_ATTEMPTS:
            raise RuntimeError(f"push to main failed (attempt {attempt}): {err[-300:]}; remote main is {remote}")
        say(f"main moved underneath this run (push rejected, attempt {attempt}/{PUSH_ATTEMPTS}): rebuilding "
            "on the new main — re-apply this run's data, regenerate, rerun every gate")
        _onto_new_main(("data", "docs/releases", "docs/CHANGELOG.md"), msg, regenerate_and_gate=True)
    raise RuntimeError("unreachable")


BOOKKEEPING = ("data",)        # everything paid for or recorded; never the public site or docs


def checkpoint(date: str, what: str) -> None:
    """Right after a paid step: push data/ (ledger, batch states, pending
    files) to main BEFORE any long step (gates can take an hour). If the job
    is cancelled or times out afterwards, nothing paid for is lost and the
    next run collects it instead of paying again. The site is not touched."""
    publish_bookkeeping(date, f"weekly grow {date}: checkpoint ({what})", keep_rest=True)


def publish_bookkeeping(date: str, msg: str, *, keep_rest: bool = False) -> str | None:
    """Commit ONLY data/ (ledger, projections, batch states, extraction cache,
    verdict logs, corpus files) to main and push, so paid work is never lost
    and the next run resumes. The public site (frontend/, docs/) is not
    touched. Unless keep_rest, the rest of the working tree is then reset.
    If main moved underneath, the data commit is rebased onto the new main
    (keeping the rest of the working tree) and pushed again, at most
    PUSH_ATTEMPTS times; a conflict leaves it for the run's branch."""
    _no_git_writes_in_tests("publish_bookkeeping")
    git("add", "--", *BOOKKEEPING)
    if not git("diff", "--cached", "--name-only"):
        if not keep_rest:
            _reset_rest()
        return None
    git(*_identity(), "commit", "-q", "-m", msg)
    _mock_move_main("checkpoint")
    ok = False
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        pushed, moved, err = _push("HEAD:main")
        local = git("rev-parse", "HEAD")
        remote = git("ls-remote", "origin", "refs/heads/main").split()[0:1]
        ok = pushed and remote == [local]
        if ok or not moved or attempt == PUSH_ATTEMPTS:
            break
        say(f"main moved underneath this run (bookkeeping push rejected, attempt {attempt}/{PUSH_ATTEMPTS}): "
            "rebasing the data commit onto the new main")
        _fetch_main()
        r = sh(["git", "-c", "rebase.autoStash=true", *_identity(), "rebase", "-q", "origin/main"], check=False)
        if r.returncode != 0:
            sh(["git", "rebase", "--abort"], check=False)
            say("bookkeeping conflicts with the new main; it stays in this run's commit for its branch")
            break
    local = git("rev-parse", "HEAD")
    say(f"bookkeeping {'pushed' if ok else 'PUSH FAILED'} {local[:7]}")
    if not keep_rest:
        _reset_rest()
    return local[:7] if ok else None


def _reset_rest() -> None:
    _no_git_writes_in_tests("_reset_rest")
    git("checkout", "--", ".")
    sh(["git", "clean", "-fdq", "--", "frontend/public", "docs"], check=False)


def publish_branch(date: str, msg: str) -> str:
    _no_git_writes_in_tests("publish_branch")
    branch = f"grow/{date}"
    git("checkout", "-q", "-B", branch)
    git("add", "-A")
    if git("diff", "--cached", "--name-only"):
        git(*_identity(), "commit", "-q", "-m", msg)
    pushed, _moved, err = _push(f"{branch}:{branch}")
    local = git("rev-parse", "HEAD")
    remote = git("ls-remote", "origin", f"refs/heads/{branch}").split()[0:1]
    if not pushed or remote != [local]:
        say(f"WARNING: push of {branch} failed ({err[-200:]}); work exists only in this runner")
    else:
        say(f"pushed {branch} {local[:7]} (ls-remote agrees)")
    return branch


if __name__ == "__main__":
    if "--dry-gate-build" in sys.argv:
        raise SystemExit(dry_gate_build(sys.argv[sys.argv.index("--dry-gate-build") + 1]))
    raise SystemExit(dry_run() if "--dry-run" in sys.argv else main())
