# Operations runbook

Two GitHub Actions workflows keep the site growing and watched, and a third
tells search engines what changed. Nothing else runs on its own. The website is static: visitors never trigger an API call,
so they cannot run up costs.

## What runs when

| Workflow | When | What it does | Costs |
|---|---|---|---|
| **Weekly grow** (`.github/workflows/weekly-grow.yml`) | Mondays 05:23 UTC (10:53 IST), or **Actions → Weekly grow → Run workflow** | Adds papers to every growing library, builds a queued library when money allows, checks everything, publishes only if every check passes | Gemini, paced by the money rule (below) |
| **Daily health** (`.github/workflows/daily-health.yml`) | Daily 06:41 UTC (12:11 IST), or by hand; a retry slot at 12:41 UTC runs only after an infrastructure failure that day | Checks the live site (headers, sitemap, share images, one library's search, the application claims, a sixth of the frozen URLs) and a build of the same commit (every smoke, click and timing check, every frozen URL). On Sundays everything runs against the live site | Free |
| Vercel | On every push to `main`, and only there (`git.deploymentEnabled` in `frontend/vercel.json`; other branches get no preview) | Rebuilds and deploys the site | Free on Hobby; on Pro, build minutes count against the plan |
| **IndexNow** (`.github/workflows/indexnow.yml`) | After each production deploy that succeeded, or by hand | Sends the addresses of new and changed pages to IndexNow (Bing and others, not Google): `tools/indexnow/submit.py`. The key is a public file, `frontend/public/<key>.txt`; no secrets. By hand with `full`: every address in the sitemap, meant to be used once | Free |

### Which libraries exist

`data/library_registry.json` is the one place a library is declared.

| status | meaning |
|---|---|
| `built` | On the site. Grown every week unless `frozen`. |
| `queued` | Prepared (rubric, papers, blind audit passed). The weekly run builds it when money allows. |
| `building` | Its extraction batch is submitted. The next weekly run finishes it. |
| `not-ready` | Failed its rubric audit. Never built automatically; see its `not_ready_reason`. |

LLM calibration is `frozen`. Its corpus is the baseline for the planned
validation test (tag `llm-cal-baseline-v1`).

## The money rule (the only spending limit)

`config/money.json`:

- **Ceiling** = `account_total_inr` − `safety_buffer_inr` (1500 − 50 = ₹1450).
- **Remaining:**
  - while `console_spent_inr` is empty: ceiling − the ledger total
    (`data/spend_ledger.json`). The ledger rounds projections up, so this is
    conservative;
  - once you fill in `console_spent_inr` and `console_spent_date` (and, for a
    reading taken mid-day, `console_spent_at` with the time): ceiling −
    console_spent_inr − ledger spend recorded after that date.
- **Enforcement:** at call time, before every paid call, in every path
  (local, batch, Actions). A call that would cross it is refused.
- **One run's budget** (`config/growth.json`, `backend/app/grow/plan.py`) =
  min(`per_run_cost_cap_inr`, a manual run's `run_budget_inr`, the money
  available). Available = remaining − batches submitted but not yet billed.
  The budget covers this run's NEW commitments (padded projections). Batches
  an earlier run submitted are collected on top of it, because they were
  approved when submitted. The same figure is also set as a call-time ledger
  cap for the run.
- **Briefs, capped separately** (`brief_cap_inr`, default ₹250 per brief).
  A brief run spends only inside `money.brief_budget(<brief id>)`: its calls
  are tagged `category: brief` in the ledger and refused once that brief's
  spend would pass `brief_cap_inr` (a lower cap may be passed, never a
  higher one) or the ceiling. The weekly run's per-run cap does not apply to
  a brief, and a brief's cap does not apply to growth. A call tagged brief
  outside `brief_budget()` is refused. `python -m backend.app.extraction.money`
  prints `brief_cap_inr` and the spend by category.
  **Measured cost (2026-12-09, two test briefs, batch, kept private):** ₹57.13
  for 37 papers and ₹25.42 for 23 papers, about ₹1.40 a paper (model fees
  only; thinking tokens are most of the output). A 40-paper brief costs about
  ₹55-60. The figures are on /accuracy, computed from the ledger.
- **Target:** `target_papers_per_run` (default 55) across all growing
  libraries, split by fair rotation in proportion to `library_weights`
  (owner decision 2026-12-09: diet, social media and nudges 3 each,
  ml-fairness 1; unlisted libraries 1; llm-calibration stays frozen; the
  scope rule is unchanged). A run that cannot afford its target, or
  whose libraries run out of in-scope candidates, adds fewer papers. Its
  Issue says why ("Fewer papers than the target").
- **Queued library:** built only when its extraction projection ×1.5 plus
  `queued_reserve_runs` (default 4) runs of growth fits what remains.
- **Padding:** every projection is padded before it is committed to
  (extraction ×1.5, classification ×2). A stage halts if the real cost per
  call exceeds 1.5× the projection. Batch state is saved, so nothing is paid
  twice.

Each run's Issue shows the remaining and available money, this run's
budget, and its plan. The plan gives, per library: share, search need,
candidates seen, kept, planned, tiers tried, and drops by reason.

### Mode: batch or sync

- **batch** (the default): extraction goes into a Gemini batch at the batch
  price. The papers appear when the next run collects the batch.
- **sync** (manual runs only, input `mode`): extraction runs in this run
  through the interactive API, at about 2× the batch price. The papers, and
  their follow-on checks, appear in this run.
  - Each result is validated and cached as it arrives; a cached result is
    never paid for again.
  - An in-flight file is pushed before the first call, then again every 10
    papers.
  - If the job dies mid-way, the next run adds whatever was cached, for
    free. At most the last 10 papers' cost can be lost.

`python tools/grow/run_weekly.py --dry-run` prints, with nothing spent, what
one run would do now:
- candidates seen, kept and dropped per library;
- the plan within this run's budget;
- the full target's cost in batch and in sync mode;
- the run time;
- whether the money allows it.

It uses OpenAlex filter calls (credits) and no Gemini call.

## One weekly run, step by step

1. **Checks.** The run stops if a secret is missing.
   - If `config/growth.json` says `"paused": true`, it does nothing except
     open its Issue.
   - **Self-recovery.** If an earlier run failed its gates and its paid data
     is already on main (the usual case), the run first regenerates the site
     on main, runs every gate and publishes, before preflight and before any
     new paid work (no API calls; the ledger is untouched). It comes before
     preflight because main's tests can fail until the site is regenerated
     from that data; when it passes, its gates stand in for preflight. If that still fails, the run makes
     no API call at all (₹0, nothing collected), leaves main and the site
     unchanged and updates its Issue; batches already paid for wait for the
     first run that recovers. The next run tries again by itself.
   - If a `grow/<date>` branch holds data that conflicts with main, it
     collects what was already paid for but starts nothing new.
2. **Collect** the batches earlier runs submitted. Each is billed to the
   ledger once, at the batch rate. Papers that extracted cleanly join their
   library. A sync extraction that a stopped run left is finished from the
   cache, for free.
3. **Follow-on checks** on the new material, within the run's budget and
   bounded per run (`max_disagreement_pairs_per_run`, `max_fw_pairs_per_run`,
   `max_confirm_leads_per_run`). Whatever a run does not reach stays
   unchecked and hidden, and is carried over. A follow-on batch still running
   near the run's deadline (300 of the job's 330 minutes, with time kept for
   every gate) stays pending; the next run collects it.
   - **The disagreement check.** New disagreements show as
     **"Flagged by the system, not yet checked"** and never count until you
     audit them.
   - **The future-work matcher.** Open questions keep their "weak" label.
   - **Method-transfer confirmation.** A lead is shown only after this check
     has looked at it.
4. **Finish a library being built**, if one was started last week. It gets
   the same checks, and its disagreements are flagged, not counted.
5. **Corrections check** (free, no key): Crossref update notices
   (corrections, retractions, expressions of concern, errata) for every
   paper's DOI, 20 DOIs per request, one request at a time. New ones are
   appended to `data/corrections/events.jsonl` as dated events, never
   rewritten; `data/corrections/state.json` records the last check. A failed
   check never blocks the run (`python -m backend.app.corpus.corrections`).
   The same step asks OpenAlex, for free, whether any paper is now marked
   retracted (`data/retractions.json`). A partial answer never replaces the
   last complete check.
6. **Rebuild** site data, docs numbers and (when needed) share images. The
   rebuild also syncs the **provenance ledger**
   (`data/provenance/ledger.jsonl`): one append-only record per displayed
   claim and result, with source paper and DOI, abstract or full text,
   model and prompt version, timestamp, and machine, AI-audited or human-audited. A
   change is appended as a new version naming the one it supersedes; a
   field nobody recorded says "unknown" (`python -m
   backend.app.provenance.ledger`, `--check`).
6. **Submit** (batch) or **extract** (sync) this run's papers. Each growing
   library gets a share of the target. It searches for its share plus a
   spare (`candidate_spare_per_library`), widening tier by tier until it has
   enough:
   1. **recent:** papers from the last 10 days that cite both sides of a
      checked disagreement, cite a paper whose open question is unanswered,
      or cite the library;
   2. **forward:** papers citing the library, from the last two years first,
      then any year;
   3. **backward:** works the library's papers cite, most co-cited first;
   4. **vocabulary:** the library's own seed query, by year slice: the last
      two years, then 3–5 and 6–10 years back.

   All of them are OpenAlex `filter=` calls. One run is limited to
   `openalex_max_calls_per_run` calls. Every candidate passes the library's
   rubric (on-domain only) and its core scope, then dedupe (id, DOI, title,
   full ingestion dedupe). Nothing is loosened to find more: a library that
   runs out says so. Open full text is fetched for the kept papers.

   The run's budget is then shared round-robin, one paper per library per
   round, up to the target. Library order is the fair order. A library that
   ran out drops out of later rounds, so the others fill its share.
7. **Start a queued library** (at most one per run) if it is affordable and
   no earlier failed run is unresolved. First, for free, the run builds that
   library with mocked OpenAlex and Gemini in a throwaway copy and runs every
   publish gate there (its scope, search phrases, smoke checks, all tests).
   If that dry run fails, nothing is spent on it; it stays queued, the next
   queued library may go instead, and the Issue says why. Otherwise its
   extraction is submitted now and finished next week.
   Two pace limits in `config/growth.json` apply first:
   `max_queued_builds_per_month` (default 1, counted per calendar month from
   `data/grow/queued_builds.json`), and `min_growth_reserve_per_run_inr`
   (default ₹15) with `queued_reserve_runs` (default 4): a queued build may
   never leave less money than ₹15 of growth for each of the next 4 runs.
8. **Fingerprint and changelog:** `docs/releases/<label>.json` and
   `docs/CHANGELOG.md`. The label is the run's date. A later run on the same
   day gets `<date>-2`, `<date>-3` and so on (`data/grow/runs.json`), so it
   never overwrites an earlier run's record, Issue or branch.
9. **Publish gates.** Every one must pass:
   - full test suite, typecheck and production build;
   - the docs check and the cross-surface consistency script;
   - the banned-phrase tests and the search regression suite;
   - the hardening tests, the browser "curious visitor" checks, and the
     smoke checks on the built site.
10. **Publish.**
    - **All pass:** commit to `main` and push. Vercel deploys. After about
      5 minutes the run checks the live site (the domain in
      `frontend/site.config.json`).
    - **main moved meanwhile** (you pushed during the run): the push is
      rejected; the run fetches, re-applies its own data on the new main,
      regenerates, reruns every gate and pushes again (at most 3 times). It
      never forces. Your commits stay; if the gates fail on the new main,
      the run's work goes to `grow/<date>` instead.
    - **Any gate fails:** the site is not changed. The run's work goes to
      `grow/<date>`, and the bookkeeping (everything under `data/`) is
      committed to main so nothing paid for is lost.
11. **One Issue per run,** "Weekly grow — <label>".

### When something goes wrong

| what | what the run does | what you do |
|---|---|---|
| OpenAlex or Gemini hiccup | Retries with backoff (four tries). | Nothing. |
| Still failing after retries | Stops. Commits only the bookkeeping under `data/` to main (ledger, batch states, extractions), so paid work is kept. The site is unchanged, and next week resumes. | Nothing, unless it repeats for weeks. |
| Money runs out (at the start or mid-run) | No new spending. Batches already submitted are still collected. The site stays live. The Issue status says **BUDGET EXHAUSTED**. | Either enter the console's real spend in `config/money.json` (`console_spent_inr` plus `console_spent_date`; the ledger usually overstates, so this frees money), or add money and raise `account_total_inr`. Commit. |
| The provider refuses for lack of credit (Gemini or Claude), even though our own ledger says there is money | The first refusal stops every paid step at that provider; it is not called again in that run. Batches already paid for are still collected. Papers that were read but could not be indexed wait in `data/domains/<library>/grow/waiting.json`, off the site, and the next run adds them without paying for them again. The free steps go on: corrections (Crossref), retractions (OpenAlex), rebuilding, the gates and the publish. The run ends normally (exit 0). The Issue status says **OUT OF CREDIT** and lists what was skipped. | Add credit at the provider named in the Issue, then record it in `config/money.json` (`tools/money/topup.py`). |
| A publish gate fails | Site unchanged. Branch `grow/<date>` plus an Issue with the failing output. The next run recovers by itself (self-recovery, above) once the cause is fixed. | Fix the cause on main. Optionally republish sooner (below). |
| A push fails | Network errors: retried with backoff. main moved underneath: rebuilt on the new main, at most 3 times. | Nothing. |
| Missing or invalid secret | Stops before doing anything. | Add or replace the secret. |
| Live site fails after publishing | Reports it; nothing is auto-reverted. | Roll back (below). |

**Dates on the site.** The home page never says that a weekly redraw happened. `python -m backend.app.grow.home`
(part of every rebuild) writes `frontend/public/data/home.json` from the records on disk: the day a paper last joined
a library, the last run that finished its search for new papers, and the last completed corrections and retractions
checks. A run cut short for lack of money moves only the dates of what it did.

## The terrain maps (Survey)

Each library is drawn as a terrain map (`tools/terrain/build_terrain.py`, run by every weekly publish after the
question records are regenerated; no API call, no spend). Every paper's place is written once to
`data/terrain/<library>.json` and **never recomputed**: a paper added later is placed beside its most similar existing
papers, and papers that leave a library keep their place. So the map does not reshuffle week to week
(`backend/tests/terrain/test_terrain_stability.py`: five new papers move no existing paper). Do not delete or
hand-edit those files; to redraw a library from scratch, say so in a commit and delete its file on purpose. The
site reads `frontend/public/data/terrain/<library>.json` (and a small `.svg` for tiles); both are committed, so the
frontend build never needs Python. Needs scipy, scikit-learn and scikit-image (`requirements.txt`; build-time only,
never imported by the site or the daily health check). The design spec: `docs/design/survey-spec.md`.

## What each Issue means

| Issue | Status line | What to do |
|---|---|---|
| Weekly grow — <date> | **published to main** | Read the new items. Audit any flagged pairs. |
| Weekly grow — <date> | **… BUDGET EXHAUSTED** | See the money row above. |
| Weekly grow — <date> | **… OUT OF CREDIT, paid steps skipped** | The provider's account is empty. Not a site failure. See "The provider refuses" above. |
| Weekly grow — <date> | **publish gates failed — the site was not changed** | See "A run failed". |
| Weekly grow — <date> | **stopped cleanly — the site was not changed** | Read "What you need to do" in the Issue. |
| Weekly grow — <date> | **paused** | Nothing; set `paused` to false to resume. |
| Weekly grow — <date> | **… LIVE CHECK FAILED** | Roll back (below). |
| Weekly grow — <date> | **publish gates failed … (infrastructure: could not install test browser; not a site failure …)** | Nothing: the runner could not install Chromium. Paid batches were collected and nothing new was started; the next run republishes by itself. |
| Application claims check failing | (open, label `application`) | A claim in `config/application-claims.json` no longer holds, or a URL of the frozen December 2026 sitemap no longer resolves (see "Outside review" below). From daily health: the live site; roll back in Vercel if a deploy broke it. From a weekly run's gate: the site was not changed. Closes itself on the first daily pass. |
| Daily health check failing | (open) | **site check failed**: the live site failed its checks. It closes itself when they pass again. |
| Daily health: could not install test browser | (open) | **infrastructure**, not the site: Chromium could not be installed on two runs in a row the same day (the live check passed). Run Daily health again by hand; it closes itself on the first full pass. |

`needs-action` marks the Issues that need you.

## Auditing flagged disagreements

Each Issue lists new pairs with a checkbox and a link to the card. For each
pair:

1. Open the card and read both abstracts.
2. Decide one verdict:
   - `genuine`: same question, comparable populations, opposite findings;
   - `artifact`: they measure different things;
   - `duplicate`: the same disagreement as another pair.
3. Add the verdict to `data/domains/<library>/reasoning/contradiction_audit.json`
   under `verdicts`:
   ```json
   {"a_paper_id": "openalex:W…", "b_paper_id": "openalex:W…",
    "a_text_starts": "<first ~60 characters of claim A>",
    "b_text_starts": "<first ~60 characters of claim B>",
    "verdict": "genuine", "reason": "<one line>", "topic": "<short topic>"}
   ```
   The ids and texts are in `data/domains/<library>/reasoning/contradictions.json`.
4. Commit. The next run publishes it.

The workflow never writes to `contradiction_audit.json`, the frozen review
folders under `docs/review/`, or the baseline tag.

## Before any money is spent: preflight

Every live run first runs, on its fresh checkout:

1. the typecheck;
2. the production build;
3. the full test suite.

If any fails, the run spends ₹0, submits and collects nothing, puts the
failing test names in its Issue, and exits with status 3. (When the run
began with a self-recovery that passed, those gates already covered all
three on the same tree, so preflight is not repeated.) The publish gates
after regeneration are unchanged.

**Zero-spend check on the runner:** Actions → Weekly grow → Run workflow,
with **gates_only** ticked. It makes no API call, submits and collects
nothing, publishes nothing and leaves the ledger untouched. It runs the
preflight and every publish gate and prints a pass/fail table (also in the
run's summary). Use it after any change, before a paid run.

**Reading a failure:** the log ends with one block marked
`GATE FAILURES`, listing each failed gate, its failing test names and the
last 60 lines of its output. The Issue carries the same.

**Run the runner's checks locally:** `make test` (or `tools/test.sh`). It
runs the suite, then the same suite the way the runner sees it:

- a fresh clone with no local caches;
- `CI=1`, `TZ=UTC`, and no `~/ResearchMap-private`;
- the regenerate step first, then the build.

With `CI=1` the safety tests (distress handling, banned phrases,
consistency, money rule, no full text) are not allowed to skip.

## What weekly growth admits

A candidate is added only if:

- the domain rubric labels it **on-domain** (borderline papers are
  excluded); and
- it meets the domain's **core scope** (`backend/app/grow/scope.py`,
  deterministic):
  - **Diet:** a mortality or survival outcome that the paper reports;
  - **Social media:** adolescents or young people, plus a mental-health
    outcome;
  - **ML fairness:** fairness of algorithmic decisions.

A library without a core scope is not grown unattended. Papers already
submitted or published are never re-filtered. Proposed removals go to
`docs/proposals/` for approval.

## Unattended weekly growth

- **Schedule:** Mondays 05:23 UTC (10:53 IST). A scheduled run has no
  inputs: `config/growth.json` and the money rule decide everything.
  `run_budget_inr` (can only lower the per-run cap), `mode`, `target_papers`,
  `build_queued`, `gates_only` and `republish_branch` apply to manual runs
  only.
- **Run any time:** a manual run may start whenever you like. Runs never
  overlap; a newer one waits. Each run has its own label, Issue and branch.
  A library whose batch is still pending gets no new search until it is
  collected. Every batch is billed once, when collected. A failed run's
  branch is recovered first. The offline e2e proves this (scenario 19):
  batches pending, right after another run, mid-week, with main moved, and
  with a failed branch waiting.
- **Time and Actions minutes:** the job timeout is 330 minutes (GitHub's
  limit is 360); the run plans for 300. Measured on GitHub, a scheduled
  run adding 3–7 papers took 27–30 minutes (19 Oct – 9 Nov 2026), and
  `gates_only` takes about 13. The dry run estimates a run at the target.
- **Concurrency:** one run at a time, scheduled and manual alike, and the
  keepalive shares the group. A running job is never cancelled. After every
  paid step, `data/` (ledger, batch states, pending batches) is pushed to
  main straight away, so a timeout or cancellation loses nothing and nothing
  is paid twice.
- **Fairness:** both the follow-on checks and the share of new papers go in
  a fair order (`data/grow/fairness.json`). A library owed follow-on checks
  that were skipped for budget goes first, then the library served longest
  ago, then the one with fewest papers. Skipped checks carry over and are
  listed in the Issue.
- **Scope exclusions:** a paper already paid for that fails the core scope
  when collected is kept on file (`scope_excluded`), not published, and
  listed in the Issue under "Scope exclusions". It never blocks a run. To
  publish one anyway, move its entry back into `entries`.
- **Queued libraries** are built only from prepared papers that meet their
  core scope (`backend/app/grow/scope.py`; blind-audit agreement: nudges
  93%, ego depletion 100%, growth mindset 87%). The others are kept under
  `scope_excluded`. Minimum wage, deep-RL and microplastics have no core
  scope and are never built unattended.
- **Failures:** preflight failures spend ₹0. Gate failures leave the site
  unchanged and print one `GATE FAILURES` block. Anything the run cannot
  report itself (install failure, crash, timeout, cancellation) is reported
  by the workflow's last step. Each case updates the run's ONE Issue,
  `Weekly grow — <date>`.
- **Keepalive:** GitHub disables schedules after 60 days without commits.
  `keepalive.yml` checks weekly and commits a one-line heartbeat
  (`data/keepalive.json`) only if main has been quiet for 40 days.
- **Daily health:** one Issue, "Daily health check failing". It is updated
  each failing day, closed on the first passing day, and reopened (never
  duplicated) if it fails again.
- **Test browser (both workflows):** Chromium comes from the cache
  (`~/.cache/ms-playwright`, keyed on the Playwright version) or a plain
  download by `tools/ci/install_browser.py`: three attempts with backoff,
  each with a timeout, and apt (`playwright install-deps`) only if the
  installed browser will not launch. Its failure is labelled
  "infrastructure: could not install test browser" and never counts as the
  site being down:
  - daily health still runs the live check (it needs no browser). A site
    failure still opens the site Issue. Otherwise no Issue: the 12:41 UTC
    retry slot runs everything again, and only a repeat there opens
    "Daily health: could not install test browser" (label `infrastructure`);
  - weekly grow collects batches already paid for and starts nothing new;
    its browser gates fail as infrastructure, so the run's data waits on
    `grow/<date>` and the next run republishes it (self-recovery, below).

## When a run's publish gates fail

Paid work is never left only on the run's `grow/<date>` branch. Every paid
step pushes `data/` to main straight away (checkpoints), so the branch holds
only regenerated site files.

- **Next run, automatically:** a branch whose data is already on main does
  not hold back spending. The next run regenerates and publishes everything,
  then records the branch as resolved. If the branch holds data that main
  lacks and main has not touched those files, that data is brought to main
  first. Only data that both sides changed (rare) holds back spending; the
  Issue then says which files.
- **Sooner, at zero spend, once the cause is fixed:** Actions → Weekly grow
  → Run workflow → `republish_branch: grow/<date>` (leave everything else
  as it is). It makes no API calls and leaves the ledger untouched. It
  regenerates on main, runs every gate, and fast-forwards main only if all
  pass. It then records the branch as resolved (never deleted) and closes
  that run's Issue.

## Removing a paper from a library

Write a spec like `data/removals/2026-10-10.json`, then run
`python tools/corpus/apply_removals.py <spec>`. It costs nothing (an
embedding call would raise, and the ledger is checked byte for byte):

- each paper moves to `removed` in `prelabelled.json` with its reason;
- coverage, site data, docs and share images are regenerated;
- every result change is accounted for (an UNEXPLAINED change aborts);
- the change is recorded in the changelog and in
  `docs/releases/<date>-removals.json`.

Removed papers can never re-enter through weekly growth. A removed paper's
page is retired, not deleted: it stays live with a status line giving the
decision's date and reason (see "Results that leave a library").

## Results that leave a library

A result that leaves is **retired, never removed** (until 2027-05-31 and
after): its page stays live at the same URL with a dated status line at the
top ("Status changed on <date>: now addressed | partly addressed | merged |
set aside | no longer listed"), the reason, and links to the papers that
caused it. It leaves the result lists, the counts and search, and stays in
the sitemap and in the library page's "Changed since" list
(`changes.json`). The record is `data/domains/<slug>/reasoning/retired.json`
(written by the export, `backend/app/api/retirement.py`): each item is dated
once, when it first left, and comes back as a result if a later run lists it
again. Papers that leave (merged, removed) are retired the same way.

Every weekly run also records each result that leaves, together with the rule
that removed it, in three places:

- the Issue;
- `docs/CHANGELOG.md`;
- `docs/releases/<date>.json` (`results_changed`).

The rules are:

- **Open question answered:** a later paper was judged to address it
  (`fw_addressals.jsonl`).
- **Method-transfer lead's evidence no longer holds:** since 2026-12-08 a listed
  lead leaves only when a pair-level condition fails (`stable_holes.py`, recorded
  under `left` in `data/domains/<slug>/reasoning/method_transfer_leads.json`); the
  reason names the condition. Older entries say the candidates were recomputed
  from the paper clusters. New leads are hidden candidates for one run first.

Counts separate results that were shown from set-aside items that were never
shown. A removal that no rule explains is listed as **UNEXPLAINED**, and the
Issue is labelled `needs-action`.

## Money already committed: pending batches

A batch submitted but not yet collected is not in the ledger yet. The
money rule subtracts these **pending commitments**: available = remaining −
pending. The weekly budget is paced on available money. A library with a
pending batch gets nothing new until that batch is collected and billed,
once. A manual run's `run_budget_inr` applies to its own new spending;
collecting an earlier run's batch does not use it up. The dry run lists
every pending batch.

## A grow/<date> branch you will not merge

The workflow never deletes branches. If you decide a `grow/<date>` branch
should not be merged, add it with a reason to
`data/grow/resolved_branches.json` and commit. Runs then stop holding back
new spending for it. A branch whose commits are already on main is ignored
automatically.

## Manual runs: cap and dry run

**Run workflow** (Actions → Weekly grow) takes two inputs. They apply only to
manual runs; scheduled Monday runs follow the money rule as described above.

| input | default | effect |
|---|---|---|
| `run_budget_inr` | 25 | Caps **total** spend for this run, in rupees. It is enforced at call time like the money rule: any paid call that would take the ledger past (ledger at the start of the run + this amount) is refused. |
| `build_queued` | false | When false, no queued library is started or finished in this run. A queued library's extraction batch that an earlier run submitted (already paid for) is still collected, but its paid follow-on checks wait for a run that allows them (`queued_finish_followon` in `tools/grow/run_weekly.py`). |

**See what a run would spend, for free, before running it:**

```bash
.venv/bin/python tools/grow/run_weekly.py --dry-run
GROW_RUN_BUDGET_INR=40 GROW_BUILD_QUEUED=true .venv/bin/python tools/grow/run_weekly.py --dry-run
```

It prints, per library:

- the candidates found (free OpenAlex queries);
- the papers that would be submitted;
- the projected extraction and follow-on cost.

It also prints the cap and the remaining money afterwards. It makes no
Gemini call, writes no commit and opens no Issue.

## Pause, resume, change the pace

- **Pause everything:** set `"paused": true` in `config/growth.json` and
  commit. Set it back to `false` to resume. Or disable the workflow in the
  Actions tab.
- **Lower a week's budget:** the repository variable `WEEKLY_BUDGET_INR`, or
  the Run workflow form. It can only lower the computed budget, never raise
  it.
- **Change the pace** (₹60 cap, 12-week horizon, 4-week reserve for queued
  libraries): edit `config/money.json`.

## Roll back

- **Site broken:** Vercel → the project → **Deployments** → the previous
  deployment → ⋯ → **Promote to Production**.
- **Undo a week's data but keep the bookkeeping** (the money was spent):
  ```bash
  git revert --no-commit <weekly-grow-commit>
  git checkout <weekly-grow-commit> -- data/spend_ledger.json data/spend_projections.jsonl data/domains data/cache data/library_registry.json
  git commit -m "revert weekly grow <date> (bookkeeping kept)"
  ```

## A run failed (publish gate)

The Issue shows which gate failed and its output. The bookkeeping is already
on main. The rest of the run's work is on `grow/<date>`.

1. Fix the cause, on the branch or on main.
2. Merge `grow/<date>` into main, or delete it if the fix is on main.
3. Delete the branch. The next run returns to normal.

## Outside review: claims guard and frozen URLs (until 2027-05-31)

Nothing a reviewer could check on research-map.com may break, disappear or
become untrue before 31 May 2027 (CLAUDE.md, "Add, never remove").

- **The claims.** The owner keeps the list privately
  (`~/ResearchMap-private/application-claims.md`: claim | URL | expected).
  `python tools/claims/guard.py sync` writes `config/application-claims.json`
  with the URL and expected text only; the claims' wording never enters the
  repo. Expected forms: `text: …`, `element: …`, `count >= N: … {n} …`,
  `total >= N: … {n} …`, and `json <path>` for a `.json` URL. Counts may
  grow, never shrink below N or vanish.
- **The frozen URLs.** `backend/tests/fixtures/sitemap-2026-12.txt` (749
  URLs, 7 Dec 2026). Each must give 200, or one redirect to the canonical
  host that then gives 200. Never delete a line.
- **Where it runs:**
  - daily health, against the live site (`python tools/claims/guard.py check --sitemap --spread --issue`): every claim
    each day, and a sixth of the frozen URLs (all of them on Sundays, and while the Issue is open). All 749 are also
    checked every day in the build daily health makes;
  - weekly grow, as the publish gate "application claims + frozen URLs
    (built site)", against the build about to be published;
  - `backend/tests/api/test_frozen_urls.py` in the full test suite (no skip on the runner).
- **A failure** opens or updates ONE Issue, "Application claims check
  failing", label `application`. Daily health closes it on a full pass; a
  weekly gate never closes it.
- **Check by hand:** against a local build, `.venv/bin/python tools/claims/guard.py check-build`.
  `... check --sitemap` asks the live site for all 749: once after a deploy is enough.
- **Keep our own requests small.** In the week to 1 January 2027, 27% of all requests to the site were our own checks.
  Run crawls, link checks, screenshots and repeated smoke checks against a local build (`tools/qa/serve.py`); on the live
  site, one pass after a deploy.
- **The frozen copy:** tag `application-snapshot-2026-12`, deployable from
  branch `snapshot/2026-12` as its own static site (no workflows, noindex,
  canonical links to www.research-map.com), served at v1.research-map.com.
  Archived captures: `docs/archive.md`.

## Secrets and variables

| Name | Kind | Used by |
|---|---|---|
| `GEMINI_API_KEY` | secret | Weekly grow ("Grow, gate, publish" step only). Use a key restricted to the Generative Language API. |
| `OPENALEX_API_KEY` | secret | Weekly grow (same step) |
| `RESEARCHMAP_ANTHROPIC_KEY` | secret | Weekly grow (same step). Reads new papers with Claude Haiku (input `provider`, default anthropic). To go back to Gemini, run with provider = gemini, or change the default in the workflow. |
| `WEEKLY_BUDGET_INR` | variable (optional) | Lowers the computed weekly budget |
| `NEXT_PUBLIC_SITE_URL` | variable (optional) | Both workflows and the frontend build; overrides `siteUrl` in `frontend/site.config.json` (the production domain, `https://www.research-map.com`). The live checks also accept the old `vercelHost` address there when it redirects to the domain or serves the site with the domain as its canonical URL. |

| `GROW_GIT_NAME`, `GROW_GIT_EMAIL` | variables (optional) | Author of the weekly run's and keepalive's commits (default `researchmap-bot`). Required once the repository is private: see below. |

Secrets are never printed. Every message is redacted, and OpenAlex errors
never carry the request URL, which holds the key.

## Counting actions needs Vercel Pro

The site counts nine actions through Vercel Web Analytics (`frontend/lib/action-events.ts`). That needs custom events, which Pro has and Hobby does
not. The team is on Pro (checked 2027-01-01; `vercel teams ls` shows the plan). Each action is billed like a page view.

**If we move to Hobby, turn it off first:** set `"actionEvents": false` in `frontend/site.config.json` and merge. The site works the same, and the
sentence about actions leaves the privacy page with it. The address cutting (`frontend/lib/page-address.ts`) stays on in every plan.

## Private repository

Everything keeps working when the repository is private, with two settings
done at the same time as the switch:

- **Vercel deploys (Hobby plan).** For a private repository, Vercel deploys a
  commit only when its author email is verified on the GitHub account that
  owns the Vercel project. The weekly run commits as `researchmap-bot`, which
  would be blocked: the site would stop updating while the run reports
  success. Set the repo variables `GROW_GIT_NAME` to your name and
  `GROW_GIT_EMAIL` to your GitHub noreply address
  (`<id>+<login>@users.noreply.github.com`, shown under GitHub Settings ->
  Emails). Commits you merge through pull requests are already yours.
- **Contact page.** `/contact` links to GitHub Issues only while
  `repoIsPublic` is true in `frontend/site.config.json`, and `/terms` links
  the licence only then. It is `true` since 2026-12-31, as the repository is
  public; set it to `false` with the switch. `contactEmail` is the site's public address, which is also the
  contact given to Unpaywall (`backend.app.config.site_contact_email`).
  That address must be able to receive mail (the domain needs MX records or
  a forwarding service).

Unchanged when private: the workflows (Linux runners; private repos use
Actions minutes, about 300-450 a month here against the 2,000 free), their
secrets and variables, `GITHUB_TOKEN` permissions (each workflow declares
its own), Issues, and the daily health check (it reads the public site).
GitHub Pages is not available for private repositories on the free plan,
so its old copy (rajbhise009-collab.github.io/ResearchMap, a stale build)
goes offline with the switch; it can also be unpublished first under
Settings -> Pages. The Vercel site is the only one meant to be public. The keepalive
workflow is only needed for public repositories (GitHub's 60-day rule) and is
harmless otherwise.

## Testing the workflows without spending anything

```bash
.venv/bin/python tools/grow/e2e_mock.py           # every gate where it matters
.venv/bin/python tools/grow/e2e_mock.py --quick   # gates skipped except scenario 7
.venv/bin/python tools/qa/synthetic_libs.py       # the UI with 8 libraries
.venv/bin/python tools/grow/e2e_mock.py --verify-marker <rev>   # was <rev>'s content the content tested?
```

A full pass writes `docs/releases/growth-e2e-passed.json` with the tested
TREE (the tested commit's files, the marker itself left out). A squashed
or rebased PR branch with the same files verifies; any other change does
not. Run `--verify-marker` on a PR head before merging grow changes.

The end-to-end test runs ten scenarios in a throwaway clone, with mocked
OpenAlex and Gemini, a temporary ledger and money config, and a local
stand-in for GitHub:

1. Two normal weeks, including a queued library built and published.
2. A missing secret.
3. An OpenAlex outage (bookkeeping kept) and the unblocked next week.
4. Money running out mid-run.
5. A failing gate and the run after it.
6. Pause and resume.
7. The health check going down and up.
8. The provider out of credit mid-run, and the next run picking up what waited (scenario 22).
