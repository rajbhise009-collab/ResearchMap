"""End-to-end test of both workflows' logic, offline, with no paid calls.

  .venv/bin/python tools/grow/e2e_mock.py [--quick]

A throwaway clone of the committed HEAD whose `origin` is a local bare
repository (stands in for GitHub); tools/grow/run_weekly.py with mocked
OpenAlex and Gemini (GROW_MOCK=1); the clone's own copy of the ledger and a
temporary money config (MONEY_CONFIG_PATH: ₹600 remaining); Issues written to
files (GROW_ISSUE_DIR); the live check against a local server of the clone's
build. Scenarios:

  1  week 1: submit across every growing library (round-robin budget) and
     start building the first affordable queued library
  2  week 2: collect papers, finish the queued library (a new library on a
     five-plus-library site), every publish gate, publish
  3  missing secret: clean stop, nothing pushed, Issue names the secret
  4  OpenAlex down after collecting: bookkeeping-only commit to main (paid
     work kept, site files untouched), no blocking branch
  5  next week: runs normally (not blocked)
  6  budget exhausted mid-run: collecting uses up the money; submission is
     refused; Issue says what to do (console_spent_inr / account_total_inr)
  7  a failing test: PREFLIGHT stops the run before any spend (exit 3), the
     Issue names the test, one marked failure block ends the log
  8  a failed run's branch whose data is on main does not hold the next run
     (recorded resolved on publish); one whose data conflicts with main holds
     new spending until the owner records it resolved (branches never deleted)
  9  pause (config/growth.json) then resume
 10  daily health: site down -> Issue opened (and the application-claims
     Issue); site up -> both closed. No test
     browser (infrastructure) with the site up: the live check runs, no
     Issue, a retry marker; on the retry: ONE infrastructure Issue, never
     the site Issue; site down without a browser is still a site failure
 11  rotation week: a library never served (and owed its follow-on checks)
     goes first in both phases and gets papers
 12  scope exclusion: a paid-for paper outside the core scope is collected,
     kept on file, not published, listed in the Issue; the run is not blocked
 13  a publish gate fails after regeneration: site unchanged, paid work on
     main, grow/<date> branch, one marked failure block, Issue names the gate
 14  zero-spend REPUBLISH of that branch (manual, no keys): regenerated on
     main, gates pass, main fast-forwarded, ledger untouched, branch kept and
     recorded as resolved, the run's Issue closed
 15  SELF-RECOVERY: a gate fails; the NEXT scheduled run republishes that
     branch from main (regenerate, every gate) BEFORE any new paid work, then
     grows as usual. If the recovery itself fails: no API call at all (₹0,
     nothing collected), main untouched, the Issue says so; the run after
     recovers by itself
 16  a queued library whose FREE dry run (mock build + every gate in a
     throwaway worktree) fails is skipped that week: ₹0 spent on it, it stays
     queued, the Issue says why (inside scenario 2's run)
 17  main moves underneath a run (the owner pushes a cosmetic edit during it):
     at the final publish and at a checkpoint the push is rejected, the run
     re-applies its work on the new main, regenerates, reruns the gates and
     pushes; never forced; the owner's commit stays in main's history
 19  RUN ANY TIME (manual runs): with batches pending, right after another
     run the same day (each run its own label and Issue), mid-week, with
     main moved, with a failed branch waiting; then the next scheduled run.
     No batch is billed twice, none is stranded, nothing blocks the next run
 20  supply and mode: the widening search (vocabulary tier) reaches a target
     the recent tier cannot; mode sync adds the papers in the same run (each
     billed once at the interactive rate, no batch); mode batch submits the
     same target for the next run
 21  dry run: candidates and kept per library, batch and sync cost, run time
     and the money verdict, with nothing spent or changed
 22  the provider refuses mid-run for lack of credit: batches already paid for
     are collected and billed once, the papers that could not be indexed wait
     off the site, nothing new is submitted, the site is still published with
     no new "papers added" date, and the Issue says what was skipped and why;
     the next run adds the waiting papers without paying for them again
 18  the test browser could not be installed (infrastructure): the run
     collects what was already paid for and starts nothing new; the browser
     gates fail as infrastructure (site unchanged, grow/<date> branch, the
     Issue says "not a site failure"); the next run, with a browser,
     recovers by itself
 (budget exhausted mid-run is scenario 6)

--quick skips the publish gates except in scenario 7 (honoured only with
GROW_MOCK=1). Every run takes the SCHEDULED path (event=schedule, empty
inputs). Writes <E2E_DIR>/grow-e2e.json and, on a full pass,
docs/releases/growth-e2e-passed.json.

The marker is bound to the TREE that was tested, not a commit: tested_tree
is the git tree of the commit the run cloned, with the marker file itself
left out (a file cannot hold the hash of a tree that contains it). A squash
or rebase that keeps the content keeps the tree; any other change breaks it.
Check a commit (e.g. a PR head) against it with:

  python tools/grow/e2e_mock.py --verify-marker <rev>

which exits 1 unless <rev>'s tree, marker left out, is the tested tree.
(It is a check for a PR, not a standing test: main moves every week.)
"""
from __future__ import annotations

import json
import re
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
QUICK = "--quick" in sys.argv
OUT = Path(os.environ.get("E2E_DIR") or (Path("/private/tmp") / f"grow-e2e-{int(time.time())}"))
WORK, REMOTE, ISSUES, MOCKST = OUT / "work", OUT / "remote.git", OUT / "issues", OUT / "mockstate"
MONEY = OUT / "money.json"
PORT = os.environ.get("E2E_PORT", "8797")        # the site the e2e serves; set E2E_PORT to run two e2es side by side
SITE = f"http://127.0.0.1:{PORT}"
FAKE_SECRET = "oa-FAKE-SECRET-value-123456"
MARKER_REL = "docs/releases/growth-e2e-passed.json"
R: list[dict] = []
SKIPPED: list[str] = []


def check(scn, ok, label, detail=""):
    R.append({"scenario": scn, "ok": bool(ok), "label": label, "detail": str(detail)[:400]})
    print(f"[{'PASS' if ok else 'FAIL'}] {scn}: {label}" + (f" — {detail}" if detail and not ok else ""), flush=True)


def sh(cmd, cwd=WORK, env=None, check_=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    if check_ and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {r.stderr[-800:]}")
    return r


def git(*a, cwd=WORK):
    return sh(["git", *a], cwd=cwd).stdout.strip()


def remote_head(ref="main"):
    out = git("ls-remote", str(REMOTE), f"refs/heads/{ref}")
    return out.split()[0] if out else None


def env(date, **extra):
    e = {k: v for k, v in os.environ.items()
         if k not in ("OPENALEX_API_KEY", "GEMINI_API_KEY", "GH_TOKEN", "GITHUB_TOKEN", "WEEKLY_BUDGET_INR")}
    # the SCHEDULED path, as the workflow runs it: event=schedule and empty inputs
    e.update(GROW_EVENT="schedule", GROW_RUN_BUDGET_INR="", GROW_BUILD_QUEUED="", GROW_GATES_ONLY="")
    e.update(GROW_MOCK="1", GROW_MOCK_STATE=str(MOCKST), GROW_ISSUE_DIR=str(ISSUES), GROW_DATE=date,
             GROW_LIVE_WAIT_S="0", NEXT_PUBLIC_SITE_URL=SITE, MONEY_CONFIG_PATH=str(MONEY),
             GROW_VERCEL_HOST="", GROW_RETRY_BASE_S="0", PYTHONHASHSEED="0")
    if QUICK:
        e["GROW_GATES"] = "skip"
    e.update(extra)
    return {k: v for k, v in e.items() if v is not None}


def run_weekly(date, **extra):
    r = subprocess.run([PY, "tools/grow/run_weekly.py"], cwd=WORK, capture_output=True, text=True,
                       env=env(date, **extra), timeout=7200)
    log = OUT / f"run-{date}.log"
    n = 2
    while log.exists():                    # several runs a day: one log each
        log = OUT / f"run-{date}-{n}.log"
        n += 1
    log.write_text(r.stdout + "\n--- stderr ---\n" + r.stderr)
    return r


def issue(date):
    """The run's Issue by its label (the date, or date-2... for a later run that day)."""
    p = ISSUES / f"Weekly-grow---{date}.json"
    return json.loads(p.read_text()) if p.exists() else {"body": "", "labels": [], "state": "missing"}


def ledger_inr():
    return round(json.loads((WORK / "data" / "spend_ledger.json").read_text())["cumulative_inr"], 4)


def papers(slug):
    return len(json.loads((WORK / "data" / "domains" / slug / "prelabelled.json").read_text())["entries"])


def registry():
    return {l["slug"]: l for l in json.loads((WORK / "data" / "library_registry.json").read_text())["libraries"]}


def site_libs():
    return [l["slug"] for l in json.loads((WORK / "frontend/public/data/libraries.json").read_text())["libraries"]]


def public_tree_sha(ref):
    return git("rev-parse", f"{ref}:frontend/public", cwd=REMOTE)


def setup():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    sh(["git", "clone", "-q", "--bare", str(ROOT), str(REMOTE)], cwd=OUT)
    sh(["git", "clone", "-q", str(REMOTE), str(WORK)], cwd=OUT)
    for rel in ("frontend/node_modules", "tools/qa/node_modules"):
        (WORK / rel).symlink_to(ROOT / rel)
    with open(WORK / ".git" / "info" / "exclude", "a") as f:
        f.write("frontend/node_modules\ntools/qa/node_modules\n")
    # The clone carries the REAL pending batches (submitted by a live run and
    # billed when a live run collects them). The mocked Gemini cannot know
    # those batch ids, so the mock world starts with none. Only this scratch
    # clone and its stand-in remote change; the real files are untouched.
    real_pending = sorted(str(p.relative_to(WORK)) for p in (WORK / "data" / "domains").glob("*/grow/pending.json"))
    if real_pending:
        git("rm", "-q", *real_pending)
        git("-c", "user.name=e2e", "-c", "user.email=e2e@example.invalid", "commit", "-q", "-m",
            "e2e: start the mock world with no real pending batches")
        git("push", "-q", "origin", "HEAD:main")
    # Nor does it inherit the REAL run history (data/grow/runs.json): a real
    # run's label (e.g. 2026-12-07) would otherwise turn a mock run on that
    # date into "<date>-2" (labels are unique), and the scenarios address
    # their Issues by date. Scenario 19 builds its own same-day labels.
    rp = WORK / "data" / "grow" / "runs.json"
    if rp.exists() and json.loads(rp.read_text()).get("runs"):
        rp.write_text(json.dumps({**json.loads(rp.read_text()), "runs": []}, indent=1) + "\n")
        commit_push("e2e: start the mock world with no real run history", ["data/grow/runs.json"])
    # The mock world builds several queued libraries in one month; the real
    # pace limit (1 a month, ₹15 weekly reserve) is pinned by
    # backend/tests/grow/test_queued_pace.py.
    g = json.loads((WORK / "config" / "growth.json").read_text())
    g["max_queued_builds_per_month"] = 3
    # and a per-run cap that fits scenario 20's sync target (12 papers at the
    # interactive rate, padded); the committed cap is pinned by the unit tests
    g["per_run_cost_cap_inr"] = 60
    (WORK / "config" / "growth.json").write_text(json.dumps(g, indent=2) + "\n")
    commit_push("e2e: allow 3 queued builds a month and a ₹60 per-run cap in the mock world",
                ["config/growth.json"])
    _set_money(650)


def _set_money(headroom):
    led = json.loads((WORK / "data" / "spend_ledger.json").read_text())["cumulative_inr"]
    MONEY.write_text(json.dumps({"account_total_inr": round(led + headroom, 2), "safety_buffer_inr": 50,
                                 "console_spent_inr": None, "console_spent_date": None}))


def commit_push(msg, files):
    git("add", *files)
    git("-c", "user.name=e2e", "-c", "user.email=e2e@example.invalid", "commit", "-q", "-m", msg)
    git("push", "-q", "origin", "HEAD:main")


def sync_main():
    git("checkout", "-q", "main")
    git("fetch", "-q", "origin")
    git("reset", "-q", "--hard", "origin/main")


def tree_without_marker(rev: str = "HEAD", repo: Path = ROOT) -> str:
    """The git tree of <rev> with the marker file left out (in a temporary
    index; the repository's own index and working tree are not touched)."""
    with tempfile.TemporaryDirectory() as td:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(td) / "index")}
        for cmd in (["read-tree", rev], ["rm", "-q", "--cached", "--ignore-unmatch", MARKER_REL]):
            subprocess.run(["git", *cmd], cwd=repo, env=env, check=True, capture_output=True, text=True)
        return subprocess.run(["git", "write-tree"], cwd=repo, env=env, check=True, capture_output=True,
                              text=True).stdout.strip()


def verify_marker(rev: str = "HEAD", repo: Path = ROOT) -> tuple[bool, str]:
    """Does <rev> carry a full-pass marker whose tested tree is <rev>'s own
    tree (marker left out)?"""
    r = subprocess.run(["git", "show", f"{rev}:{MARKER_REL}"], cwd=repo, capture_output=True, text=True)
    if r.returncode:
        return False, f"{rev} has no {MARKER_REL}"
    m = json.loads(r.stdout)
    tree = tree_without_marker(rev, repo)
    if not (m.get("full") and m.get("failed") == 0):
        return False, f"the marker is not a full pass: full={m.get('full')} failed={m.get('failed')}"
    if m.get("tested_tree") != tree:
        return False, (f"{rev}'s tree (marker left out) is {tree}, the marker's tested tree is "
                       f"{m.get('tested_tree')}: this content was not the content tested")
    return True, f"{rev}'s tree (marker left out) {tree} is the tested tree ({m['passed']} checks passed)"


def write_marker(results, tested_commit: str):
    m = ROOT / MARKER_REL
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text(json.dumps({
        "what": "tools/grow/e2e_mock.py full run (every publish gate in scenarios 1, 2 and 7), mocked OpenAlex "
                "and Gemini, temporary ledger and money config, local stand-in for GitHub",
        "date": time.strftime("%Y-%m-%d"), "tested_commit": tested_commit,
        "tested_tree": tree_without_marker(tested_commit),
        "tested_tree_note": "git tree of tested_commit with this file left out; check a commit with "
                            "python tools/grow/e2e_mock.py --verify-marker <rev>",
        "full": True,
        "passed": sum(r["ok"] for r in results), "failed": sum(not r["ok"] for r in results),
        "scenarios": sorted({str(r["scenario"]) for r in results}),
        "skipped": SKIPPED,
    }, indent=1) + "\n")


def port_free(port: int) -> bool:
    """True if nothing listens on 127.0.0.1:port. A server left over from an
    earlier run would otherwise answer the live checks with an old build."""
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def main() -> int:
    if not port_free(int(PORT)):
        print(f"port {PORT} is already in use (a server left over from an earlier run?); "
              f"the live checks would test that server, not this run's build. Stop it first: "
              f"lsof -nP -iTCP:{PORT} -sTCP:LISTEN")
        return 2
    tested = git("rev-parse", "HEAD", cwd=ROOT)      # what setup() clones; fixed before anything runs
    setup()
    # compressed, as the live site is: scenario 10 times a search on a slow phone (see tools/qa/prod_clicks.py)
    srv = subprocess.Popen([PY, "tools/qa/serve.py", PORT], cwd=WORK, env={**os.environ, "RM_GZIP": "1"},
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    real_ledger_before = (ROOT / "data" / "spend_ledger.json").read_bytes()
    reg0 = registry()
    growing = [s for s, l in reg0.items() if l["status"] == "built" and not l["frozen"]]
    queued0 = [s for s, l in reg0.items() if l["status"] == "queued"]
    full = {"GROW_GATES": None}
    try:
        if QUICK:   # the live check needs a built site to look at
            sh(["npm", "run", "build"], cwd=WORK / "frontend", env={**os.environ, "NEXT_PUBLIC_SITE_URL": SITE})
        # 1 ---------------------------------------------------------------
        d = "2026-10-12"
        m0 = remote_head()
        r = run_weekly(d, **({} if QUICK else full))
        it = issue(d)
        pend = {s: (WORK / "data/domains" / s / "grow/pending.json").exists() for s in growing}
        check(1, r.returncode == 0, "week 1 exits 0", r.stdout[-600:])
        check(1, remote_head() != m0 and remote_head() == git("rev-parse", "HEAD"), "main advanced (ls-remote == HEAD)")
        check(1, sum(pend.values()) >= 2, "batches pending across the growing libraries (round-robin)", pend)
        building = [s for s, l in registry().items() if l["status"] == "building"]
        check(1, building == queued0[:1], "the first queued library started building", building)
        check(1, it["body"].startswith("**Status:** published to main") and "## Money" in it["body"]
              and "this run's budget" in it["body"], "one Issue: published, with money and this run's budget")
        check(1, "## This run's plan" in it["body"] and "Fewer papers than the target" in it["body"]
              and "every search tier tried" in it["body"]
              and "vocabulary 0/0" in it["body"].split("## This run's plan")[1],
              "the default target (55) is more than the mock world holds: the Issue says each library ran out, "
              "per tier, without loosening the rubric", it["body"][:300])
        fp = json.loads((WORK / "docs/releases" / f"{d}.json").read_text())
        check(1, fp["gates"] and all(g["ok"] for g in fp["gates"]), "every publish gate passed",
              [g for g in fp["gates"] or [] if not g["ok"]])
        if r.returncode != 0:
            raise SystemExit("week 1 failed; see " + str(OUT / f"run-{d}.log"))
        # 2 ---------------------------------------------------------------
        d = "2026-10-19"
        before = {s: papers(s) for s in growing}
        submitted = {s: (len(json.loads((WORK / "data/domains" / s / "grow/pending.json").read_text())["entries"])
                         if pend[s] else 0) for s in growing}
        l_before = ledger_inr()
        nxt = queued0[1] if len(queued0) > 1 else None
        r = run_weekly(d, **({} if QUICK else full), **({"GROW_FAIL_DRY_GATE": nxt} if nxt else {}))
        it = issue(d)
        after = {s: papers(s) for s in growing}
        new_lib = queued0[0] if queued0 else None       # none queued: no build to check (recorded in the marker)
        if nxt:
            led = json.loads((WORK / "data" / "spend_ledger.json").read_text())["entries"]
            key = registry()[nxt].get("domain_key") or nxt
            check(16, registry()[nxt]["status"] == "queued", f"{nxt}: its dry run failed, so it stays queued",
                  registry()[nxt]["status"])
            check(16, not any(key in (e.get("stage") or "") or nxt in (e.get("stage") or "") for e in led),
                  f"₹0 spent on {nxt} (no ledger entry for it)")
            check(16, "dry run" in r.stdout and nxt in it["body"] and "free dry run failed" in it["body"],
                  "the run log and the Issue say why it was skipped", it["body"][:300])
            check(16, r.returncode == 0, "a failed dry run does not fail the week's run", r.stdout[-300:])
        check(2, r.returncode == 0, "week 2 exits 0", r.stdout[-800:])
        check(2, all(after[s] - before[s] == submitted[s] for s in growing),
              "every submitted paper that extracted cleanly was added", (before, after, submitted))
        check(2, ledger_inr() > l_before, "last week's batches billed to the ledger")
        if new_lib:
            check(2, registry()[new_lib]["status"] == "built" and new_lib in site_libs(),
                  f"queued library {new_lib} built and on the site", site_libs())
        else:
            SKIPPED.append("queued-library build (scenarios 1, 2 and 16): no library is queued in the registry")
            print(f"[SKIP] {SKIPPED[-1]}", flush=True)
            check(2, set(site_libs()) >= set(growing), "every growing library is still on the site", site_libs())
        check(2, len(site_libs()) >= 5, f"a {len(site_libs())}-library site built" + ("" if QUICK else
              " and passed every gate"), site_libs())
        if not QUICK:
            fp = json.loads((WORK / "docs/releases" / f"{d}.json").read_text())
            check(2, fp["gates"] and all(g["ok"] for g in fp["gates"]), "every publish gate passed",
                  [g for g in fp["gates"] or [] if not g["ok"]])
        if new_lib:
            facts = {l["slug"]: l for l in
                     json.loads((WORK / "frontend/public/data/site-facts.json").read_text())["libraries"]}
            opps = json.loads((WORK / f"frontend/public/data/library/{new_lib}/opportunities.json").read_text())["items"]
            flagged = [o for o in opps if o.get("verdict") == "unaudited"]
            check(2, all(o["consumer"].get("verdict_label") == "Flagged by the system, not yet checked" for o in flagged)
                  and facts[new_lib]["results_total"] == sum(1 for o in opps if o.get("verdict") in (None, "genuine")),
                  "new library: flagged pairs labelled 'not yet checked' and never counted", len(flagged))
            check(2, all(o.get("confirm_status") for o in opps if o.get("scorer") == "structural_holes"),
                  "new library: every shown method-transfer lead went through confirmation")
            check(2, "## New libraries" in it["body"] and new_lib in it["body"], "Issue reports the new library")
        # 3 ---------------------------------------------------------------
        d = "2026-10-20"
        m = remote_head()
        r = run_weekly(d, GROW_MOCK=None, OPENALEX_API_KEY=FAKE_SECRET, GEMINI_API_KEY=None)
        it = issue(d)
        check(3, r.returncode == 2 and remote_head() == m and not git("status", "--porcelain"),
              "missing secret: clean stop, nothing pushed or changed", r.stdout[-300:])
        check(3, "GEMINI_API_KEY" in it["body"], "Issue names the secret to add")
        check(3, FAKE_SECRET not in it["body"] + r.stdout + r.stderr, "the set secret appears nowhere")
        # 4 ---------------------------------------------------------------
        d = "2026-10-26"
        pub_before = public_tree_sha("main")
        l_before = ledger_inr()
        r = run_weekly(d, GROW_MOCK_FAIL="openalex", GROW_GATES="skip")
        it = issue(d)
        led_main = json.loads(sh(["git", "show", "main:data/spend_ledger.json"], cwd=REMOTE).stdout)["cumulative_inr"]
        check(4, r.returncode == 2, "OpenAlex down -> clean stop (exit 2)", r.stdout[-300:])
        check(4, led_main > l_before, "the spend recorded before the stop is on main (bookkeeping commit)")
        check(4, public_tree_sha("main") == pub_before, "site files on main unchanged")
        check(4, not git("ls-remote", "--heads", str(REMOTE), "grow/*"), "no blocking branch")
        check(4, "OpenAlex" in it["body"] and "the next run tries again" in it["body"],
              "Issue explains and says it retries")
        # 5 ---------------------------------------------------------------
        sync_main()
        d = "2026-11-02"
        r = run_weekly(d, GROW_GATES="skip")
        check(5, r.returncode == 0 and issue(d)["body"].startswith("**Status:** published"),
              "next week runs normally (not blocked)", r.stdout[-300:])
        # 6 ---------------------------------------------------------------
        d = "2026-11-09"
        r = run_weekly(d, GROW_GATES="skip", GROW_MOCK_USAGE_MULT="600")
        it = issue(d)
        check(6, "BUDGET EXHAUSTED" in it["body"].splitlines()[0] if it["body"] else False,
              "collecting used up the money: status says BUDGET EXHAUSTED", it["body"][:200])
        check(6, "console_spent_inr" in it["body"] and "account_total_inr" in it["body"],
              "Issue says exactly what the owner can do")
        check(6, all(not (WORK / "data/domains" / s / "grow/pending.json").exists() for s in growing),
              "nothing new submitted after exhaustion")
        _set_money(650)          # restore money for the remaining scenarios
        # 7 ---------------------------------------------------------------
        sync_main()
        (WORK / "backend/tests/test_e2e_broken.py").write_text("def test_broken():\n    assert False\n")
        commit_push("e2e: broken test", ["backend/tests/test_e2e_broken.py"])
        d = "2026-11-16"
        pub_before, m = public_tree_sha("main"), remote_head()
        l_before, jobs0 = ledger_inr(), len(list(MOCKST.glob("*.json")))
        r = run_weekly(d, GROW_GATES=None)
        it = issue(d)
        check(7, r.returncode == 3, "a failing test is caught by PREFLIGHT -> exit 3", r.stdout[-300:])
        check(7, remote_head() == m and public_tree_sha("main") == pub_before, "nothing pushed, site unchanged")
        check(7, ledger_inr() == l_before and len(list(MOCKST.glob("*.json"))) == jobs0,
              "nothing spent, collected or submitted")
        check(7, "test_broken" in it["body"] and "nothing spent" in it["body"], "Issue names the failing test")
        check(7, "GATE FAILURES" in r.stdout and "test_broken" in r.stdout.split("GATE FAILURES")[-1],
              "one marked failure block at the end of the log")
        # 8 ---------------------------------------------------------------
        sync_main()
        (WORK / "backend/tests/test_e2e_broken.py").unlink()
        commit_push("e2e: fix test", ["-A", "backend/tests"])
        # 8a: a failed run's branch whose paid data is already on main (the
        #     usual case: checkpoints) does NOT hold the next run, which
        #     republishes everything and records the branch resolved
        git("checkout", "-q", "-b", "grow/2026-11-20")
        (WORK / "docs" / "e2e-branch-note.md").write_text("regenerated site files only\n")
        git("add", "docs/e2e-branch-note.md")
        git("-c", "user.name=e2e", "-c", "user.email=e2e@example.invalid", "commit", "-q", "-m", "site only")
        git("push", "-q", "origin", "grow/2026-11-20")
        sync_main()
        d = "2026-11-23"
        jobs0 = len(list(MOCKST.glob("*.json")))
        r = run_weekly(d, GROW_GATES="skip")
        it = issue(d)
        sync_main()
        resolved = json.loads((WORK / "data/grow/resolved_branches.json").read_text())["resolved"]
        check(8, r.returncode == 0 and "starting nothing new" not in it["body"],
              "a branch whose data is on main does not hold the next run", r.stdout[-300:])
        check(8, len(list(MOCKST.glob("*.json"))) > jobs0, "new batches submitted as usual")
        check(8, "grow/2026-11-20" in resolved and remote_head("grow/2026-11-20") is not None,
              "recorded resolved when the run published; the branch still exists")
        # 8b: a branch whose paid data CONFLICTS with main holds new spending
        #     until the owner resolves it (never deleted)
        note = WORK / "data" / "grow" / "e2e-note.json"
        git("checkout", "-q", "-b", "grow/2026-11-21")
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text('{"side": "branch"}')
        git("add", str(note.relative_to(WORK)))
        git("-c", "user.name=e2e", "-c", "user.email=e2e@example.invalid", "commit", "-q", "-m", "branch data")
        git("push", "-q", "origin", "grow/2026-11-21")
        sync_main()
        note.write_text('{"side": "main"}')
        commit_push("e2e: main changes the same data file", [str(note.relative_to(WORK))])
        d = "2026-11-24"
        jobs0 = len(list(MOCKST.glob("*.json")))
        r = run_weekly(d, GROW_GATES="skip")
        it = issue(d)
        check(8, r.returncode == 0 and "starting nothing new" in it["body"] and "grow/2026-11-21" in it["body"],
              "a branch with conflicting data: runs, collects, starts nothing new", r.stdout[-300:])
        check(8, len(list(MOCKST.glob("*.json"))) == jobs0, "no new batch submitted")
        sync_main()
        rb = WORK / "data" / "grow" / "resolved_branches.json"
        reg = json.loads(rb.read_text())
        reg["resolved"]["grow/2026-11-21"] = {"date": "2026-11-24", "reason": "e2e: owner resolved"}
        rb.write_text(json.dumps(reg, indent=1))
        commit_push("resolve grow/2026-11-21", [str(rb.relative_to(WORK))])
        d = "2026-11-25"
        r = run_weekly(d, GROW_GATES="skip")
        check(8, r.returncode == 0 and "starting nothing new" not in issue(d)["body"]
              and remote_head("grow/2026-11-21") is not None,
              "recorded as resolved by the owner: runs normally again; the branch still exists")
        # 9 ---------------------------------------------------------------
        sync_main()
        g = json.loads((WORK / "config/growth.json").read_text())
        g["paused"] = True
        (WORK / "config/growth.json").write_text(json.dumps(g, indent=1))
        commit_push("pause growth", ["config/growth.json"])
        d = "2026-11-30"
        m, l_before = remote_head(), ledger_inr()
        r = run_weekly(d, GROW_GATES="skip")
        check(9, r.returncode == 0 and remote_head() == m and ledger_inr() == l_before
              and issue(d)["body"].startswith("**Status:** paused"), "paused: nothing collected, spent or pushed")
        g["paused"] = False
        (WORK / "config/growth.json").write_text(json.dumps(g, indent=1))
        commit_push("resume growth", ["config/growth.json"])
        d = "2026-12-07"
        r = run_weekly(d, GROW_GATES="skip")
        check(9, r.returncode == 0 and issue(d)["body"].startswith("**Status:** published"), "resumed",
              r.stdout[-300:])
        # 11 rotation -----------------------------------------------------
        sync_main()
        last = "social-media-teen-mental-health"
        fair_p = WORK / "data" / "grow" / "fairness.json"
        fair = {s: {"extraction_served": "2026-12-07", "followon_served": "2026-12-07", "followon_owed": []}
                for s in growing if s != last}
        fair[last] = {"followon_owed": ["fw_match"]}            # never served for papers; owed its checks
        fair_p.parent.mkdir(parents=True, exist_ok=True)
        fair_p.write_text(json.dumps(fair, indent=1))
        commit_push("e2e: social media starved so far", [str(fair_p.relative_to(WORK))])
        d = "2026-12-14"
        r = run_weekly(d, GROW_GATES="skip")
        order = next((ln.split(":", 1)[1].strip().split(", ") for ln in r.stdout.splitlines()
                      if ln.strip().startswith("allocation order (fair)") or "allocation order (fair):" in ln), [])
        fo = [ln.split("follow-on ", 1)[1].split(":")[0] for ln in r.stdout.splitlines() if "follow-on " in ln
              and ":" in ln.split("follow-on ", 1)[1]]
        sub = json.loads((WORK / "data/domains" / last / "grow/pending.json").read_text())["entries"] \
            if (WORK / "data/domains" / last / "grow/pending.json").exists() else []
        check(11, r.returncode == 0, "rotation week exits 0", r.stdout[-300:])
        check(11, order[:1] == [last], "the never-served library goes first in allocation", order)
        check(11, fo[:1] == [last], "the library owed follow-on checks goes first in the follow-on phase", fo)
        check(11, len(sub) >= 1, "and it gets papers this week", len(sub))
        f_after = json.loads(fair_p.read_text())
        check(11, f_after[last].get("extraction_served") == d, "fairness record updated (served this week)", f_after)
        # 12 scope exclusion -------------------------------------------------
        sync_main()
        diet = "diet-and-mortality"
        pp = WORK / "data/domains" / diet / "grow/pending.json"
        excl_wid = None
        if pp.exists():
            st = json.loads(pp.read_text())
            st["entries"][0]["title"] = "Dietary fibre and the composition of the gut microbiota"
            st["entries"][0]["abstract"] = "We measured fibre intake and microbial diversity in 200 adults."
            excl_wid = st["entries"][0]["wid"]
            pp.write_text(json.dumps(st))
            commit_push("e2e: a pending paper submitted before the scope rule", [str(pp.relative_to(WORK))])
        d = "2026-12-21"
        r = run_weekly(d, GROW_GATES="skip")
        it = issue(d)
        pre = json.loads((WORK / "data/domains" / diet / "prelabelled.json").read_text())
        check(12, excl_wid is not None, "a diet batch was pending to collect", excl_wid)
        check(12, r.returncode == 0, "a scope exclusion never blocks the run", r.stdout[-300:])
        check(12, excl_wid not in {e["wid"] for e in pre["entries"]}
              and excl_wid in {x["wid"] for x in pre.get("scope_excluded", [])},
              "collected, kept on file under scope_excluded, not in the library")
        check(12, "## Scope exclusions" in it["body"] and str(excl_wid) in it["body"],
              "listed as a proposal under 'Scope exclusions' in the Issue")
        check(12, not (WORK / f"frontend/public/data/library/{diet}/paper/{excl_wid}.json").exists(),
              "not published")
        # 13 gate failure after regeneration -----------------------------------
        sync_main()
        d = "2026-12-28"
        pub_before, l_before = public_tree_sha("main"), ledger_inr()
        r = run_weekly(d, GROW_GATES=None, GROW_FAIL_GATE="search regression suite")
        it = issue(d)
        led_main = json.loads(sh(["git", "show", "main:data/spend_ledger.json"], cwd=REMOTE).stdout)["cumulative_inr"]
        check(13, r.returncode == 1, "a failed publish gate -> exit 1", r.stdout[-300:])
        check(13, public_tree_sha("main") == pub_before, "site files on main unchanged")
        check(13, led_main >= l_before and remote_head(f"grow/{d}") is not None,
              "paid work on main (checkpoints/bookkeeping) and the run's grow/<date> branch pushed")
        check(13, "GATE FAILURES" in r.stdout and "search regression suite" in r.stdout.split("GATE FAILURES")[-1],
              "one marked failure block at the end of the log")
        check(13, "search regression suite" in it["body"] and "needs-action" in it["labels"],
              "the Issue names the failing gate and needs action")
        # 14 republish -------------------------------------------------------
        sync_main()
        failed = f"grow/{d}"
        pub_before, m, l_before = public_tree_sha("main"), remote_head(), ledger_inr()
        jobs0 = len(list(MOCKST.glob("*.json")))
        r = run_weekly("2026-12-29", GROW_EVENT="workflow_dispatch", GROW_REPUBLISH=failed, GROW_GATES="skip")
        sync_main()
        resolved = json.loads((WORK / "data/grow/resolved_branches.json").read_text())["resolved"]
        it = issue(d)
        check(14, r.returncode == 0 and "REPUBLISH" in r.stdout, "republish exits 0", r.stdout[-400:])
        check(14, remote_head() != m and public_tree_sha("main") != pub_before, "main fast-forwarded, site updated")
        check(14, ledger_inr() == l_before and len(list(MOCKST.glob("*.json"))) == jobs0,
              "nothing spent, submitted or collected")
        check(14, failed in resolved and remote_head(failed) is not None, "branch recorded as resolved and kept")
        check(14, it.get("state") == "closed", "the failed run's Issue is closed", it.get("state"))
        # 15 self-recovery ----------------------------------------------------
        sync_main()
        d1 = "2027-01-04"
        r = run_weekly(d1, GROW_FAIL_GATE="smoke checks on the build")
        check(15, r.returncode == 1 and remote_head(f"grow/{d1}") is not None,
              "a gate fails: grow/<date> branch, site unchanged", r.stdout[-300:])
        sync_main()
        d2 = "2027-01-11"
        m = remote_head()
        r = run_weekly(d2, GROW_GATES="skip")
        out = r.stdout
        resolved = json.loads(sh(["git", "show", "main:data/grow/resolved_branches.json"], cwd=REMOTE).stdout)
        rec_i = out.find(f"self-recovery: republished grow/{d1}")
        sub_i = out.find("submit ")
        check(15, r.returncode == 0 and rec_i >= 0, "the next scheduled run republishes the failed branch",
              out[-400:])
        check(15, rec_i >= 0 and (sub_i < 0 or rec_i < sub_i) and rec_i < out.find("collect "),
              "recovery happens BEFORE any paid step (collect, submit)")
        check(15, f"grow/{d1}" in resolved["resolved"] and remote_head(f"grow/{d1}") is not None,
              "the branch is recorded resolved and kept")
        log = git("log", "--format=%s", f"{m}..main", cwd=REMOTE)
        check(15, "self-recovery" in log and "Self-recovery" in issue(d2)["body"],
              "a self-recovery commit on main; the Issue says so", log[:300])
        # recovery that still fails: no new paid work at all
        sync_main()
        d3, d4 = "2027-01-18", "2027-01-25"
        r = run_weekly(d3, GROW_FAIL_GATE="smoke checks on the build")
        sync_main()
        pub_before, jobs0 = public_tree_sha("main"), len(list(MOCKST.glob("*.json")))
        led_before = sh(["git", "show", "main:data/spend_ledger.json"], cwd=REMOTE).stdout
        m4 = remote_head()
        r = run_weekly(d4, GROW_FAIL_GATE="smoke checks on the build")
        it = issue(d4)
        check(15, r.returncode == 1 and it["body"].startswith("**Status:** self-recovery failed"),
              "recovery still fails: the run stops with its own status", it["body"][:200])
        tail = r.stdout.split("self-recovery FAILED")[-1]
        paid_fo = [ln for ln in tail.splitlines() if ln.startswith("follow-on ") and "deferred" not in ln]
        check(15, "self-recovery FAILED" in r.stdout and "submit " not in tail and "collect " not in tail
              and not paid_fo and len(list(MOCKST.glob("*.json"))) == jobs0,
              "no API call at all: nothing collected, submitted or checked", paid_fo[:2])
        check(15, remote_head() == m4 and sh(["git", "show", "main:data/spend_ledger.json"], cwd=REMOTE).stdout
              == led_before, "₹0: main (and its ledger) untouched")
        check(15, public_tree_sha("main") == pub_before and remote_head(f"grow/{d4}") is None,
              "site unchanged and no new branch", r.stdout[-300:])
        check(15, "smoke checks on the build" in it["body"] and "needs-action" in it["labels"],
              "the one Issue names the failing gate")
        sync_main()
        r = run_weekly("2027-02-01", GROW_GATES="skip")
        check(15, r.returncode == 0 and f"self-recovery: republished grow/{d3}" in r.stdout,
              "once the gate passes, the next run recovers by itself", r.stdout[-300:])
        # 17 main moves underneath a run ----------------------------------------
        for d, at in (("2027-02-08", "publish"), ("2027-02-15", "checkpoint")):
            sync_main()
            r = run_weekly(d, GROW_GATES="skip", GROW_MOCK_MOVE_MAIN=at)
            sync_main()
            owner = git("log", "--format=%H", "-1", "--grep", f"cosmetic edit during a run ({at})", "main",
                        cwd=REMOTE)
            css = sh(["git", "show", "main:frontend/app/globals.css"], cwd=REMOTE).stdout
            kept = bool(owner) and sh(["git", "merge-base", "--is-ancestor", owner, "main"], cwd=REMOTE,
                                      check_=False).returncode == 0
            check(17, r.returncode == 0 and "main moved underneath" in r.stdout,
                  f"{at}: push rejected, rebuilt on the new main and pushed", r.stdout[-400:])
            check(17, kept and f"cosmetic edit during a run ({at})" in css,
                  f"{at}: the owner's commit stays in main's history (never forced)")
            if at == "publish":
                check(17, sh(["git", "cat-file", "-e", f"main:docs/releases/{d}.json"], cwd=REMOTE,
                             check_=False).returncode == 0, "publish: the run's own release record is on main")
        # 18 no test browser (infrastructure) ---------------------------------
        sync_main()
        d = "2027-02-22"
        pub_before, l_before = public_tree_sha("main"), ledger_inr()
        pending = [p for p in MOCKST.glob("*.json")]
        r = run_weekly(d, GROW_GATES=None, GROW_BROWSER_OK="false")
        it = issue(d)
        out = r.stdout
        led_main = json.loads(sh(["git", "show", "main:data/spend_ledger.json"], cwd=REMOTE).stdout)["cumulative_inr"]
        check(18, bool(pending) and "collect " in out and "submit " not in out and "dry run passed; submitted" not in out,
              "no browser: already-paid batches collected, nothing new submitted or started", out[-400:])
        check(18, r.returncode == 1 and public_tree_sha("main") == pub_before and remote_head(f"grow/{d}")
              is not None and led_main >= l_before,
              "the browser gates fail: site unchanged, paid work on main, grow/<date> branch", out[-300:])
        fails = out.split("GATE FAILURES")[-1]
        check(18, "(infrastructure: could not install test browser: the browser gates could not run and the share "
              "images were not regenerated" in it["body"][:400] and "Not a site failure" in it["body"]
              and "share-image mismatches" in it["body"] and "smoke checks on the build" in fails
              and "share image papers" in fails,
              "the Issue names the infrastructure cause and the share-image knock-on", it["body"][:400])
        sync_main()
        r = run_weekly("2027-03-01", GROW_GATES="skip")
        check(18, r.returncode == 0 and f"self-recovery: republished grow/{d}" in r.stdout,
              "the next run, with a browser, recovers by itself", r.stdout[-300:])
        # 19 RUN ANY TIME: manual runs never double-pay, strand or block --------
        manual = dict(GROW_EVENT="workflow_dispatch", GROW_GATES="skip")
        sync_main()
        # Scenarios 19 and 20 are about batches and supply, not the cap: with 10 libraries growing, ₹60 goes on
        # the follow-on checks before new papers are reached. The committed cap is pinned by the unit tests.
        g = json.loads((WORK / "config" / "growth.json").read_text())
        g["per_run_cost_cap_inr"] = 200
        (WORK / "config" / "growth.json").write_text(json.dumps(g, indent=2) + "\n")
        commit_push("e2e: a ₹200 per-run cap in the mock world for scenarios 19 and 20", ["config/growth.json"])
        _set_money(1050)
        d = "2027-03-08"                                   # a Monday: the scheduled run submits batches
        r = run_weekly(d, GROW_GATES="skip")
        sync_main()
        pend0 = sorted(str(p.relative_to(WORK)) for p in (WORK / "data/domains").glob("*/grow/pending.json"))
        check(19, r.returncode == 0 and pend0, "scheduled run submits batches", r.stdout[-300:])
        pending_ids = lambda: {json.loads(p_.read_text())["batch_id"]
                               for p_ in (WORK / "data/domains").glob("*/grow/pending.json")}
        ids0 = pending_ids()                                 # the batches this scheduled run submitted
        led0, jobs0 = ledger_inr(), len(list(MOCKST.glob("*.json")))
        r = run_weekly(d, **manual, GROW_MOCK_FAIL="batch_pending")    # batches still running at Google
        sync_main()
        pend1 = sorted(str(p.relative_to(WORK)) for p in (WORK / "data/domains").glob("*/grow/pending.json"))
        check(19, r.returncode == 0 and pend1 == pend0 and ledger_inr() == led0
              and not any(f"submit {s_}: " in r.stdout and f"submit {s_}: 0 " not in r.stdout
                          for s_ in [p.split("/")[2] for p in pend0]),
              "with batches pending: nothing billed, no library with a pending batch submits again", r.stdout[-400:])
        check(19, issue(f"{d}-2")["state"] == "open" and issue(d)["body"].startswith("**Status:** published"),
              "a second run that day gets its own label and Issue; the first run's report is kept",
              (issue(f"{d}-2")["state"], issue(d)["body"][:80]))
        r = run_weekly(d, **manual)                        # right after: batches now done
        sync_main()
        hist = {}
        for hp_ in (WORK / "data/domains").glob("*/grow/history/*.json"):
            h = json.loads(hp_.read_text())
            if h.get("batch_id"):
                hist.setdefault(h["batch_id"], []).append(str(hp_))
        # The batches pending before this run are gone (collected). A library may have submitted a NEW batch
        # since, so the same pending.json path can exist again: compare batch ids, not paths.
        check(19, r.returncode == 0 and not (ids0 & pending_ids())
              and all(len(v) == 1 for v in hist.values()),
              "right after another run: each pending batch collected exactly once (one history record each)",
              {k: v for k, v in hist.items() if len(v) > 1})
        check(19, issue(f"{d}-3")["state"] == "open", "and a third run that day gets a third label")
        mid = "2027-03-10"                                 # a Wednesday
        r = run_weekly(mid, **manual)
        sync_main()
        check(19, r.returncode == 0 and issue(mid)["body"].startswith("**Status:** published"),
              "mid-week manual run publishes", r.stdout[-300:])
        r = run_weekly("2027-03-11", **manual, GROW_MOCK_MOVE_MAIN="checkpoint")
        sync_main()
        owner = git("log", "--format=%H", "-1", "--grep", "cosmetic edit during a run (checkpoint)", "main", cwd=REMOTE)
        check(19, r.returncode == 0 and owner and sh(["git", "merge-base", "--is-ancestor", owner, "main"],
                                                      cwd=REMOTE, check_=False).returncode == 0,
              "manual run with main moved underneath: rebuilt on the new main, owner's commit kept", r.stdout[-300:])
        fd = "2027-03-12"
        r = run_weekly(fd, **manual, GROW_FAIL_GATE="search regression suite")
        sync_main()
        check(19, r.returncode == 1 and remote_head(f"grow/{fd}") is not None, "a failed gate leaves grow/<label>",
              r.stdout[-300:])
        r = run_weekly(fd, **manual)                       # same day, failed branch waiting
        sync_main()
        out = r.stdout
        rec_i, col_i = out.find(f"self-recovery: republished grow/{fd}"), out.find("collect ")
        check(19, r.returncode == 0 and rec_i >= 0 and (col_i < 0 or rec_i < col_i),
              "manual run with a failed branch waiting: self-recovery first, then grows", out[-400:])
        r = run_weekly("2027-03-15", GROW_GATES="skip")    # the next scheduled run
        sync_main()
        hist = {}
        for hp_ in (WORK / "data/domains").glob("*/grow/history/*.json"):
            h = json.loads(hp_.read_text())
            if h.get("batch_id"):
                hist.setdefault(h["batch_id"], []).append(str(hp_))
        pend_ids = {json.loads(p.read_text())["batch_id"] for p in (WORK / "data/domains").glob("*/grow/pending.json")}
        submitted_ids = {"batches/" + p.stem.split("_", 1)[1] for p in MOCKST.glob("*.json")
                         if json.loads(p.read_text())["display_name"].startswith("researchmap-grow-")}
        check(19, r.returncode == 0, "the next scheduled run is not blocked", r.stdout[-300:])
        check(19, all(len(v) == 1 for v in hist.values()) and submitted_ids <= set(hist) | pend_ids,
              "over all runs: no batch billed twice, none stranded (each collected once, or still pending on main)",
              sorted(submitted_ids - set(hist) - pend_ids)[:5])
        check(19, remote_head(f"grow/{fd}") is not None, "the recovered branch is kept (never deleted)")
        # 20 SUPPLY + SYNC: the widening search reaches the target; sync adds the papers in the run --
        sync_main()
        d = "2027-03-17"
        growing = [s_ for s_, l in registry().items() if l["status"] == "built" and not l["frozen"]]
        before = {s_: papers(s_) for s_ in growing}

        def grow_jobs():
            return sum(1 for p in MOCKST.glob("*.json")
                       if json.loads(p.read_text())["display_name"].startswith("researchmap-grow-"))
        gj0 = grow_jobs()
        r = run_weekly(d, **manual, GROW_MOCK_DEEP="1", GROW_MODE="sync", GROW_TARGET_PAPERS="12")
        sync_main()
        it = issue(d)
        after = {s_: papers(s_) for s_ in growing}
        led = json.loads((WORK / "data" / "spend_ledger.json").read_text())["entries"]
        sync_rows = [e for e in led if (e.get("stage") or "").startswith("grow_extract_sync")]
        sync_added = sum(len(json.loads(p.read_text())["outcome"]["added"])
                         for p in (WORK / "data/domains").glob(f"*/grow/history/{d}-sync-*.json"))
        grown = sum(after[s_] - before[s_] for s_ in growing)       # also last run's collected batches
        check(20, r.returncode == 0 and sync_added == 12 and len(sync_rows) == 12 and grown >= 12,
              "sync, target 12: twelve papers added IN THIS RUN, each billed once at the interactive rate",
              (sync_added, len(sync_rows), grown, r.stdout[-300:]))
        check(20, not list((WORK / "data/domains").glob("*/grow/pending.json"))
              and not list((WORK / "data/domains").glob("*/grow/sync_inflight.json")) and grow_jobs() == gj0,
              "no batch submitted for extraction, nothing left in flight", (gj0, grow_jobs()))
        check(20, "vocabulary" in it["body"] and "mode **sync**" in it["body"] and "planned: **12**" in it["body"]
              and "Fewer papers than the target" not in it["body"],
              "the Issue shows the plan: the vocabulary tier found the extra candidates; target met", it["body"][:400])
        d = "2027-03-18"
        r = run_weekly(d, **manual, GROW_MOCK_DEEP="1", GROW_TARGET_PAPERS="12")
        sync_main()
        pend = [json.loads(p.read_text()) for p in (WORK / "data/domains").glob("*/grow/pending.json")]
        check(20, r.returncode == 0 and sum(len(p_["entries"]) for p_ in pend) == 12
              and "planned: **12**" in issue(d)["body"],
              "batch, target 12: the same target submitted as batches for the next run", r.stdout[-300:])
        # 21 DRY RUN: every number, nothing spent ------------------------------
        sync_main()
        led_b, jobs_b, head_b = (WORK / "data" / "spend_ledger.json").read_bytes(), len(list(MOCKST.glob("*.json"))), \
            remote_head()
        r = subprocess.run([PY, "tools/grow/run_weekly.py", "--dry-run"], cwd=WORK, capture_output=True, text=True,
                           env=env("2027-03-22", GROW_MOCK_DEEP="1", GROW_TARGET_PAPERS="55"), timeout=1800)
        (OUT / "dry-run.log").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr)
        out = r.stdout
        check(21, r.returncode == 0 and all(f"| {s_} |" in out for s_ in growing)
              and "| batch |" in out and "| sync |" in out and "money allows it?" in out and "run time" in out,
              "dry run prints candidates and kept per library, batch and sync cost, run time, money verdict",
              (out[-600:], r.stderr[-400:]))
        check(21, (WORK / "data" / "spend_ledger.json").read_bytes() == led_b
              and len(list(MOCKST.glob("*.json"))) == jobs_b and remote_head() == head_b
              and not git("status", "--porcelain"),
              "and spends nothing: ledger, batches, main and the checkout untouched")
        # 22 OUT OF CREDIT at the provider, mid-run -----------------------------
        sync_main()
        _set_money(1050)                                   # our own money rule has plenty: only the provider refuses
        d = "2027-03-25"

        def home():
            return json.loads((WORK / "frontend/public/data/home.json").read_text())

        def on_site():
            return {p_["wid"] for f in (WORK / "frontend/public/data/library").glob("*/papers.json")
                    for p_ in json.loads(f.read_text())["items"]}

        def waiting():
            return {e["wid"] for p in (WORK / "data/domains").glob("*/grow/waiting.json")
                    for e in json.loads(p.read_text())["entries"]}
        home0, jobs0 = home(), len(list(MOCKST.glob("*.json")))
        batches = {p["batch_id"] for p in pend}            # scenario 20's: submitted, not collected yet
        r = run_weekly(d, GROW_GATES="skip", GROW_MOCK_FAIL="credit")
        sync_main()
        it, held = issue(d), waiting()
        done = [json.loads(p.read_text()) for p in (WORK / "data/domains").glob("*/grow/history/*.json")]
        got = {x.split(":")[-1] for h in done if h.get("batch_id") in batches for x in h["outcome"]["added"]}
        check(22, r.returncode == 0 and it["body"].startswith("**Status:** published"),
              "the run ends normally and publishes (exit 0)", (r.stdout[-400:], it["body"][:200]))
        check(22, "OUT OF CREDIT" in it["body"].splitlines()[0] and "## Skipped for lack of money" in it["body"]
              and "Google AI Studio" in it["body"] and "not a site failure" in it["body"]
              and "needs-action" in it["labels"], "the Issue says what was skipped, why, and what to do", it["body"][:600])
        check(22, "mock-key" not in it["body"] + r.stdout + r.stderr, "the refused request's address is not printed")
        check(22, len(got) > 0 and got == held and not (got & on_site()) and not list(
              (WORK / "data/domains").glob("*/grow/pending.json")),
              "paid batches collected; their papers wait and are not on the site", (len(got), len(held)))
        check(22, len(list(MOCKST.glob("*.json"))) == jobs0, "nothing new was submitted")
        check(22, home()["papers_added_on"] == home0["papers_added_on"] and home()["searched_on"] == home0["searched_on"],
              "the site claims no new papers and no new search", (home0, home()))
        d = "2027-04-01"
        r = run_weekly(d, GROW_GATES="skip")
        sync_main()
        done = [json.loads(p.read_text()) for p in (WORK / "data/domains").glob("*/grow/history/*.json")]
        times = [h["batch_id"] for h in done if h.get("batch_id") in batches]
        check(22, r.returncode == 0 and not waiting() and got <= on_site() and "OUT OF CREDIT" not in issue(d)["body"],
              "with credit again, the next run puts the waiting papers on the site", r.stdout[-400:])
        check(22, sorted(times) == sorted(batches), "each batch was collected and billed once, over both runs", times)
        check(22, home()["papers_added_on"] == d and home()["searched_on"] == d, "and the site gives that run's date",
              home())
        # 10 --------------------------------------------------------------
        e = env("x", NEXT_PUBLIC_SITE_URL="http://127.0.0.1:9")
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True, env=e)
        hp = ISSUES / "Daily-health-check-failing.json"
        check(10, r.returncode == 1 and json.loads(hp.read_text())["state"] == "open", "site down -> Issue opened")
        ap = ISSUES / "Application-claims-check-failing.json"
        claims_cmd = [PY, "tools/claims/guard.py", "check", "--sitemap", "--issue"]      # daily-health.yml, job claims
        r = subprocess.run(claims_cmd, cwd=WORK, capture_output=True, text=True, env=e)
        check(10, r.returncode == 1 and ap.exists() and json.loads(ap.read_text())["state"] == "open"
              and "application" in json.loads(ap.read_text())["labels"],
              "site down -> the ONE application-claims Issue opened too (label application)", r.stdout[-600:])
        sync_main()
        sh(["npm", "run", "build"], cwd=WORK / "frontend", env={**os.environ, "NEXT_PUBLIC_SITE_URL": SITE})
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True, env=env("x"))
        check(10, r.returncode == 0 and json.loads(hp.read_text())["state"] == "closed", "site up -> Issue closed",
              r.stdout[-600:])
        r = subprocess.run(claims_cmd, cwd=WORK, capture_output=True, text=True, env=env("x"))
        check(10, r.returncode == 0 and json.loads(ap.read_text())["state"] == "closed" and re.search(r"(\d+)/\1 hold", r.stdout)
              and re.search(r"(\d+)/\1 resolve", r.stdout),
              "site up -> every application claim and frozen URL holds; that Issue closed", r.stdout[-900:])
        ip = ISSUES / "Daily-health--could-not-install-test-browser.json"
        gho = OUT / "health-github-output"
        gho.write_text("")
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True,
                           env=env("x", HEALTH_BROWSER_OK="false", GITHUB_OUTPUT=str(gho)))
        check(10, r.returncode == 0 and gho.read_text() == "infra=true\n" and not ip.exists()
              and json.loads(hp.read_text())["state"] == "closed" and "PASS: live check" in r.stdout,
              "no browser, site up: live check ran, no Issue, retry marker", r.stdout[-600:])
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True,
                           env=env("x", HEALTH_BROWSER_OK="false", HEALTH_RETRY="true"))
        check(10, r.returncode == 1 and ip.exists() and json.loads(ip.read_text())["state"] == "open"
              and "infrastructure" in json.loads(ip.read_text())["labels"]
              and json.loads(hp.read_text())["state"] == "closed",
              "no browser on the retry too: ONE infrastructure Issue, the site Issue stays closed", r.stdout[-600:])
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True,
                           env=env("x", NEXT_PUBLIC_SITE_URL="http://127.0.0.1:9", HEALTH_BROWSER_OK="false"))
        check(10, r.returncode == 1 and json.loads(hp.read_text())["state"] == "open"
              and json.loads(hp.read_text())["body"].startswith("**site check failed**"),
              "site down without a browser is still a site failure", r.stdout[-600:])
        r = subprocess.run([PY, "tools/grow/health.py"], cwd=WORK, capture_output=True, text=True, env=env("x"))
        check(10, r.returncode == 0 and json.loads(hp.read_text())["state"] == "closed"
              and json.loads(ip.read_text())["state"] == "closed",
              "browser back, site up: both Issues closed", r.stdout[-600:])
        # all -------------------------------------------------------------
        check("all", (ROOT / "data" / "spend_ledger.json").read_bytes() == real_ledger_before,
              "the real ledger was never touched")
        check("all", FAKE_SECRET not in "".join(p.read_text() for p in ISSUES.glob("*.json")),
              "no secret in any Issue")
    finally:
        srv.terminate()
    rep = OUT / "grow-e2e.json"          # never ~/ResearchMap-private (left untouched)
    rep.write_text(json.dumps({"dir": str(OUT), "quick": QUICK, "results": R}, indent=1))
    n_fail = sum(not x["ok"] for x in R)
    print(f"\ne2e: PASS={len(R) - n_fail} FAIL={n_fail} (logs in {OUT})")
    if not QUICK and n_fail == 0:
        if git("rev-parse", "HEAD", cwd=ROOT) != tested:
            print(f"e2e: HEAD moved during the run (tested {tested}); no marker written")
            return 1
        write_marker(R, tested)
        print(f"e2e: marker written for tree {tree_without_marker(tested)} (commit {tested})")
    return 1 if n_fail else 0


if __name__ == "__main__":
    if "--verify-marker" in sys.argv:
        i = sys.argv.index("--verify-marker")
        ok, why = verify_marker(sys.argv[i + 1] if len(sys.argv) > i + 1 else "HEAD")
        print(("OK: " if ok else "MISMATCH: ") + why)
        raise SystemExit(0 if ok else 1)
    raise SystemExit(main())
