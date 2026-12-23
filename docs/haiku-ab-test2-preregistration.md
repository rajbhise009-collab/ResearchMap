# Haiku 5.5 vs Gemini 3.6 Flash: test 2 pre-registration (2026-12-20)

Written and committed before any test-2 paid call, before the test-2 harness or scorer exists.

## Test 1 results were seen; why the bars changed

Test 1 (`docs/haiku-ab-preregistration.md`, verdict `docs/runs/haiku-ab-verdict.md`) failed. Its results,
including the blind sheet and the answer key, have been seen by the owner and by the session writing this.
Test 2 is therefore **not blind to test 1**. The bars change for stated reasons, not to reach a verdict:

- Gemini also failed test 1's absolute bars (field agreement below 0.80 on several fields; the blind sheet
  had Gemini at 14/20, below 16). An absolute bar both models miss cannot pick a winner, so test 2 is
  **comparative (non-inferiority)**: Haiku must be no worse than Gemini by a fixed margin.
- The single AI rater put half the non-correct blind items down to the schema, not the model: "design" had no
  lab-experiment category and "result_direction" had no answer for moderation effects. Test 2 fixes the
  schema for **both** models first (study-design schema v2, below).
- Test 1's set-A numbers measured a harness bug: the structured format dropped data fields named
  `description`. It is fixed, with a regression test (`test_strict_schema_keeps_every_model_field_including_description`).

## Schema v2 (both models; `backend/app/studydesign/v2.py`, `prompt_v2.md`)

- design: randomized experiment (includes lab experiments), quasi-experiment, observational cohort,
  cross-sectional, case-control, meta-analysis, systematic review, theory or narrative review, other.
  "randomized experiment" is accepted only if the paper text states randomization (code checks for "random").
- result_direction: positive, negative, null, mixed, moderation or interaction, not applicable.
- Every value is flat text or a number. datasets arrive "; "-delimited and code splits them back (amendment 3 rule).
- v1 is unchanged, so stored v1 outputs keep their meaning.

## Samples, prompts, arms (same as test 1)

Same papers and prompts as test 1's paid plan (`data/qa/haiku/ab_plan.json`): set A 117 extraction requests
(3 papers chunked under 90K), set B 57 study-design papers (prompt re-rendered with schema v2), set C the
23 audited pairs. Haiku 5.5: Batch API, effort low, enforced format (set A: the fixed extraction schema;
set B: the flat v2 schema; set C: the verdict schema). Gemini 3.6 Flash: Batch API, JSON mode, same prompts.

**Money forces one deviation, stated openly.** The owner asked for both models to re-run all three sets
under a ₹150 total cap. Gemini on set A alone is about 2.4M input tokens, about ₹176 before any output, so
that does not fit. Gemini is re-run on sets B and C. For set A, Gemini's stored v1.1.0 extractions are used:
the same prompt, papers and format, produced by the production pipeline. Set A's extraction schema did not
change between tests. Haiku is re-run on all three sets.

## Pass bars (all must be met; Haiku vs Gemini; scored by committed code)

1. **Deterministic errors**, per study-design field (12 fields; a quote not found verbatim, numbers in the
   value missing from its own sentence, or a value outside the allowed set or type): Haiku's error rate is
   at most Gemini's + 3 percentage points on every field.
2. **Invented numbers** (set-B values plus set-A claims; a number missing from its source, year excluded):
   Haiku's pooled rate is no higher than Gemini's.
3. **Verdict accuracy on the 23 pairs** (genuine → contradicts, artifact → not, duplicate → contradicts):
   Haiku correct ≥ Gemini correct − 1.
4. **False "genuine"** (an artifact pair called contradicts): Haiku's count ≤ Gemini's.
5. **Genuine misses** (of the 7 genuine pairs): Haiku's count ≤ Gemini's + 1. With n = 7, zero tolerance
   would let one answer decide the test, so a margin of 1 is allowed; this is a weak check.
6. **Validity**: at least 95% of each model's outputs (set-A papers, set-B papers, set-C pairs) parse and
   validate. Gemini's stored set-A extractions were validated when stored.
7. **"Not reported" misuse** (a field left unreported although the paper text matches that field's fixed
   cue pattern from amendment 1, item 6a): Haiku's pooled rate ≤ Gemini's.

The verdict is PASS only if all seven bars are met. It is printed automatically by the dispatch command and
written to `docs/runs/haiku-ab-test2-verdict.md`, with each bar's numbers and the total cost.

## Blind sheet (optional cross-check; does not change the verdict)

After the verdict, 40 set-B items (20 per model, stratified across the 12 fields, model hidden, shuffled)
go to `docs/runs/haiku-ab-test2-blind-rating.md`, key in `data/qa/haiku/t2_blind_key.json`, unopened. If a
later rating strongly disagrees with the verdict (Haiku fully correct at least 4 items fewer than Gemini),
that is reported as a caveat.

## Money and running

Total cap ₹150 for test 2 (both ledgers together, test-2 spend only), plus each provider's own ledger rule.
Free checks first. The Haiku format pre-flight (one minimal request per enforced format, about $0.001 in
all) runs inside the dispatch and stops before any batch is submitted if a format is refused. The dispatch
is one command; re-running it resumes and never pays twice. Errored requests are counted as invalid
outputs and reported; they are not retried.

## Limits

Not blind to test 1. Small samples (57, 23, 117). The audit labels and the "not reported" cues were made by
AI in build sessions, not by experts. Gemini's set A is not a fresh run.

## Amendment 1, 2026-12-20 (owner decision; before the dispatch; no test-2 paid call made)

Total cap raised from ₹150 to **₹170**. Reason: the free projection is ₹166.54 padded (about ₹111 unpadded),
dominated by Gemini's measured study-design output (about 3,200 tokens per paper, `data/spend_ledger.json`).
Padding was not reduced to fit. Nothing else changes: samples, prompts, schema, bars and scorer stay as
committed (scorer `6c88e2a4`). Dispatch: `.venv/bin/python tools/qa/haiku_ab_test2.py --pay --cap 170`.
