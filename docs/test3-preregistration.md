# Test 3 pre-registration: Haiku 5.5 (medium effort) and Gemini 3.6 Flash (thinking minimal) vs Gemini 3.6 Flash (default thinking), hardened prompt v2

Written and committed 2026-12-20, before any paid call. Owner: Raj. Harness and scorer: `tools/qa/test3.py`
(tests: `backend/tests/qa/test_test3.py`, fully mocked). Verdict file: `docs/runs/test3-verdict.md`.

## Why this test

Goal: find the cheapest setup that matches Gemini 3.6 Flash's quality, so the 5,000-paper expansion is affordable.

- Test 2 (`docs/runs/haiku-ab-test2-verdict.md`) FAILED for Haiku at **low** effort (bars 1 and 3 not met). That
  verdict stands for Haiku at low effort. This test runs Haiku at **medium** effort.
- Test 2's cost driver was Gemini's output, most of it thinking tokens: Gemini $0.69 vs Haiku $0.20 on the same
  requests. So a Gemini setup with thinking set to **minimal** is a candidate too.
- The prompt is hardened with **general** rules drawn from the **types** of test-2 Haiku errors
  (`docs/runs/test2-haiku-errors.md`: 34 errors on design, exposure, measurement and population, in three types:
  "randomized" without randomization stated (20), a number not in its own source sentence (10), a source
  sentence not copied word for word (4)). No rule names an item, paper or field value from test 2.
- The sample is **held out**: none of its papers was used in tests 1 or 2, so the prompt cannot have been tuned to it.

All test-1 and test-2 results were seen before this was written (stated, as in test 2).

## Hardened prompt v2 (one prompt for every arm)

`backend/app/studydesign/prompt_hardened_v2.md`, version `studydesign-hardened-v2`, sha256 prefix **3547fe1dcdba**.
The hash is in every study-design result key (`B|<paper>|3547fe1dcdba`) and in provenance (`StudyDesign.prompt_hash`,
`schema_version = studydesign-hardened-v2`). Rules, all general:

- Use only the provided paper text: no outside knowledge, nothing about the paper or field from memory, no
  assumptions about what similar studies usually do.
- Every value comes with a source sentence copied word for word; none means "not reported". A value that needs
  several sentences gives each one verbatim, separated by ` || `; code checks every one is in the text.
- Numbers: only numbers in the source sentence; never calculate, round, convert, sum, average or estimate; if
  several could fit, the one the sentence ties to the field, else "not reported".
- Never invent or infer randomization, blinding, sample sizes, populations, outcomes, dates or availability statements.
- Design decision guide with definitions: "randomized experiment" only if randomization or random assignment is
  stated; **new category "experiment (randomization not stated)"**; quasi-experiment, cohort, cross-sectional,
  case-control, meta-analysis, systematic review and theory or narrative review defined; "other" when unsure.
- Population, exposure/intervention, measurement, outcome: the most specific description stated, never a title
  paraphrase; several studies as "Study 1: ...; Study 2: ...".
- Result direction: positive / negative / null / mixed / moderation or interaction / not applicable, from the
  paper's stated main finding.
- Data/code availability and preregistration only from an explicit statement, links copied exactly.
- "not reported" means not stated, not hard to find; check the whole text first. Output only the required format.

Code still enforces (as in test 2): allowed values, whole-number sample size, quotes verbatim, and "randomized
experiment" is rejected when the text never mentions randomization.

The extraction stage (set A, the stage the 5,000-paper expansion runs) uses the **production extraction prompt**,
unchanged, for every arm; the hardened prompt is the study-design prompt.

## Sample

- **55 held-out papers** (owner decision 2026-12-20: 55, not 60, to keep Gemini's share under ₹150), seed
  20261221, taken round-robin across libraries: diet and mortality 14, ML fairness 14, nudges 14, social media and
  teen mental health 13. **8 full text** (2 per library), 47 abstract-only.
- **Ego depletion contributes none**: every ego-depletion paper with text was used in tests 1–2; its other 11
  papers have no abstract. Stated as a deviation from "the 5 growable libraries".
- Each paper has text, a stored production extraction by gemini-3.6-flash (default thinking) on the **same input**
  the candidates read (a paper whose full text is missing locally is excluded), and was not in tests 1–2 (sets A
  and B, and any paper named in the pair prompts).
- The drawn sample is committed in `data/qa/test3/sample.json` (paper, library, input, stored baseline file); `--pay` refuses if the plan differs from it.
- Plus the **23 audited disagreement pairs**, reused from tests 1–2 **only for verdict accuracy** (bars 3–5).
  They are not held out; stated.

## Arms (all batch APIs, same samples)

| arm | model and setting | sets run |
|:--|:--|:--|
| **(A) haiku_medium** | claude-haiku-5-5, effort **medium**, enforced output formats (as test 2), max 16,000 output tokens | A (chunked under 90K, as bulk grow sends it), B, C |
| **(B) gemini_minimal** | gemini-3.6-flash, thinkingLevel **minimal**, JSON mode, maxOutputTokens 16,000 | A (whole paper), B, C |
| **baseline** | gemini-3.6-flash, default thinking, JSON mode, maxOutputTokens 16,000 | B, C; its set A is its stored production extraction (same model, same prompt, same input), as in test 2 |

**Staged (owner decision 2026-12-20):** Haiku is far cheaper than any Gemini setup (5,000-paper projections:
`docs/runs/bulk-5000-dryrun.md`), so if Haiku passes it is the winner whatever the cost-saver does. Stage 1 runs
Haiku and the baseline. The cost-saver runs **only if Haiku fails**, and only if its padded projection fits the
caps below; otherwise it is refused, nothing is submitted for it, and the verdict says what it would need.

## Pass bars (the same 7 automatic bars as test 2, each candidate vs the baseline)

Scored by `score_candidate`, which calls test 2's committed `score()` with the hardened prompt's checks
(candidate in test 2's Haiku slot, baseline in its Gemini slot). Definitions as in
`docs/haiku-ab-test2-preregistration.md`:

1. Deterministic error rate (invalid quote, number not in its own quote, value outside the allowed values) per
   field ≤ baseline + 3 percentage points, on every field.
2. Invented-number rate (set B numeric fields and set A claims) no higher than the baseline.
3. Correct verdicts on the 23 audited pairs within 1 of the baseline.
4. False "genuine" (an audited artifact called contradicts) no higher than the baseline.
5. Genuine disagreements missed ≤ baseline + 1 (n = 7: a weak check).
6. Valid outputs ≥ 95% for both the candidate and the baseline.
7. "Not reported" misuse rate no higher than the baseline.

**Winner = the cheapest candidate that passes all 7 bars** (order: haiku_medium, then gemini_minimal). If none
passes, the baseline wins. If Haiku fails and the cost-saver is refused for budget, the baseline is the standing
winner until the cost-saver is run.

## Budget and money rules (refuse rather than exceed)

- Test cap **₹200 total**; Gemini's share **≤ ₹150** and never above the Gemini ledger's remaining balance
  (₹244.66 on 2026-12-20). Anthropic: the account money rule (`config/money.json`, total $6.35 after the owner's
  2026-12-20 top-up).
- Projections are padded ×1.5 from measured means (Gemini ledger: extraction ~3,200, study design 3,040–3,690,
  pair verdicts 370–520 output tokens per request including thinking; Haiku from test 2, doubled for medium
  effort; thinking-minimal output assumed 0.6× default, unmeasured, projection only).
- Free run (2026-12-20): **haiku_medium ₹17.32, baseline ₹137.18, stage 1 ₹154.50 of ₹200**. gemini_minimal
  ₹183.30, which cannot fit the ₹150 Gemini share after the baseline: it runs only with a larger Gemini budget
  (re-run with `--cap` / `--cap-gemini`).
- Before anything is submitted: cap check, the Anthropic money rule, the Gemini spend gate, then the Haiku format
  pre-flight (one tiny real request per output format, about $0.0003, recorded at 2× price). If any format is
  refused, nothing is submitted. Gemini JSON mode has no schema to compile; a request it rejects is not billed and
  counts as invalid.
- Each batch is billed to its ledger once, by code. Re-running resumes from `data/qa/test3/state.json` and never
  pays twice.

## Cost measurement and the 5,000-paper projection

Actual input and output tokens per paper are measured from each arm's batch usage, for extraction (set A) and
study design (set B), split abstract vs full text. The baseline's extraction is not re-run: its input comes from
the plan's whole-paper prompts and its output (3,268 tokens/paper) from the production ledger, labelled as such.

Projected padded (×1.5) extraction cost for the 4,411 new papers that take the libraries to 5,000
(`data/qa/haiku/cost_5000.json`), for each setup measured:
- **standard**: 30.7% of papers with full text (the current share);
- **abstract-only except contested subsets**: full text only for the 10.1% of papers cited by a disagreement
  (`contradictions.json` across the 5 growable libraries, 2026-12-20), the rest abstract-only.

## Limits stated in advance

- n = 55 papers: one error on one field moves that field's rate by ~1.8 points (bar 1's margin is 3).
- Pairs are reused, not held out; n = 7 genuine pairs.
- Thinking-minimal's output factor is an assumption for the projection only; the test measures it if it runs.
- The verdict is automatic; no blind rating sheet is part of this test.
