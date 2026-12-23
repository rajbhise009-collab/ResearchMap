# Haiku 5.5 vs Gemini 3.6 Flash — pre-registration (A/B quality test)

Written 2026-12-19, **before any paid call** and before the harness that runs
the test was committed. The git commit that adds this file is its timestamp.
Any deviation from it in the results is reported as a deviation.

## Question

Can extraction move from Gemini 3.6 Flash (`gemini:gemini-3.6-flash`) to
Claude Haiku 5.5 (`anthropic:claude-haiku-5-5`) without losing quality?
The LLM still only extracts; nothing in this test asks it to rank or judge
importance.

## Arms

- **Gemini (reference):** the outputs already stored in the repo. No new
  Gemini calls.
- **Haiku:** `claude-haiku-5-5`, Message Batches API, `output_config.effort =
  "low"`, structured JSON output (`output_config.format` json_schema from the
  stage's Pydantic model, unsupported keywords stripped), `max_tokens` 16000.
  The prompt text is **byte-identical** to the stored Gemini run's prompt
  (same prompt version and hash), and so is the paper text (same input source).
  Requests whose input would exceed 90,000 tokens are split into chunks on
  paragraph boundaries and merged deterministically
  (`anthropic_client.merge_extractions`). One run; no prompt tuning.

## Sets (fixed now)

| set | what | n | Gemini reference |
|:--|:--|--:|:--|
| A | **Frozen LLM-calibration library**: every paper in `data/live_samples/expanded_corpus_manifest.json` with a stored Gemini extraction at prompt v1.1.0 under its manifest input source | ≤ 113 | `data/cache/extractions/<paper>/gemini_gemini-3.6-flash__<src>__<hash>.json` |
| B | **Study design (population, outcome and 10 other fields)**: every ego-depletion paper with a stored Gemini study-design output | 57 | `data/studydesign/ego-depletion/W*.json` |
| C | **Ego-depletion audited disagreements**: the 23 flagged pairs in `data/domains/ego-depletion/reasoning/contradiction_audit.json` (7 genuine / 11 artifact / 5 duplicate), each matched to its stored pair input in `reasoning/verdicts.jsonl` by both paper IDs and both claim texts | 23 (21 match uniquely today; unmatched pairs are excluded and listed) | the stored Gemini `relationship` |
| D | **Follow-up precision benchmark** | — | see "Not measurable" |

## Metrics (definitions fixed now)

1. **Valid-output rate** (A, B, C): share of requests that return a result
   which parses and passes the existing code validation unchanged
   (`PaperExtraction` + paper_id match for A; `studydesign.extract.validate`
   for B; `parse_verdict` for C). Chunked papers count as valid only if every
   chunk is valid. Gemini reference: share of the set with a stored valid
   output (survivor-biased toward Gemini; stated, not corrected).
2. **Field agreement with stored Gemini outputs** (A, B).
   - A: per paper and per list field (claims, limitations, future_work,
     methodologies — `text`, or `name + description`), greedy one-to-one
     matching by token-set Jaccard ≥ 0.5 (lower-cased alphanumeric tokens);
     field F1 = 2·matched / (n_haiku + n_gemini), 1.0 when both are empty.
     Field agreement = mean over papers and fields. Claim-type agreement on
     matched claims is reported alongside.
   - B: per paper and field, status agreement (reported / not reported); when
     both report, value agreement (exact after lower-casing for design,
     result_direction, sample_size; Jaccard ≥ 0.5 otherwise).
3. **Source-sentence faithfulness** (B): of the fields a model reported a
   value for, the share whose `source_sentence` is found verbatim in the
   paper text by the existing check (`studydesign.extract._quoted`).
   Gemini: stored fields with a value count as found; stored fields carrying
   the note "the quoted sentence was not found in the paper text" count as
   not found. Set A has no verbatim quote field, so faithfulness is B only.
4. **"Not reported" accuracy** (B): of the fields a model marked "not
   reported", the share for which the other arm has no verbatim-verified
   value either (a "not reported" contradicted by a verified quote from the
   other arm counts as wrong). Computed symmetrically for both arms.
5. **Invented-value rate**
   - B: share of attempted values the code rejects (quote not in text,
     disallowed design/direction, non-integer sample size, bad datasets).
   - A: share of claims containing a number (digit run, ignoring the paper's
     own year) that does not appear anywhere in the paper's input text.
6. **Reproduction of audited disagreement verdicts** (C): genuine pairs
   should be classed `contradicts`; artifact pairs should not. Reported as
   genuine recall (of 7), artifact rejection (of 11 matched), and balanced
   accuracy over genuine + artifact. Duplicates are a counting property (the
   same dispute counted twice), not a property of the pair, so they are
   reported but not scored. Gemini reference: its stored verdicts. **Bias:
   all 23 pairs were selected because Gemini flagged them**, so Gemini's
   genuine recall is 7/7 and its artifact rejection is 0 by construction.
7. **Follow-up precision**: not measurable (below).

## Pass bar (fixed now)

Haiku passes only if **all** hold:
- valid-output rate, "not reported" accuracy and audited-verdict balanced
  accuracy: each no more than **5 percentage points worse** than Gemini;
- source-sentence faithfulness: **no worse at all** than Gemini;
- invented-value rate (A and B): **no worse at all** (Haiku ≤ Gemini).

**Field agreement (metric 2) is reported, not pass/fail.** It measures
Haiku against Gemini; Gemini agrees with itself by construction, so "5
points worse than Gemini" has no reference value. Scoring it needs either
an owner-set floor or a paid Gemini re-run of the same sets to measure
Gemini's own run-to-run agreement; neither is assumed here.

## Not measurable: follow-up precision (set D)

The follow-up check's benchmark is 40 items "labelled in-session" on
2026-07-30 (`docs/relationship-layer.md:193-196`). **The 40 labels were never
saved** — no file in the repo or its git history holds them — so Haiku's
precision cannot be computed against them. Note also that **57% is not
Gemini's follow-up precision**: 0.57 is the best precision of raw cosine
similarity alone (`relationship-layer.md:141, 204`); the Gemini-confirmed
check used on the site measured **0.64** precision / 0.90 recall on those 40
items (`relationship-layer.md:156`, `frontend/public/data/accuracy.json`).
`docs/design/survey-spec.md:11` says "about 57%"; that conflicts with the
data file and is flagged, not changed. Set D therefore needs 40 items
relabelled (by the owner) before it can be scored; it is excluded from the
pass bar until then.

## Limits

- **Some audits were done by AI.** The ego-depletion audit (set C) is the
  pipeline builder's own read (Claude, in a build session;
  `not_expert_review: true`). The follow-up labels were made in a build
  session with no labeller recorded. Gemini's stored outputs are a
  reference, not ground truth.
- Small sets (≤ 113, 57, 18 scored pairs); one Haiku run; no confidence
  intervals are claimed. A 5-point margin on 18 pairs is under one pair.
- Set C is selected on Gemini's own flags (see metric 6).
- Haiku runs at effort `low`; a higher effort could change results and cost.
- Set A covers one library (the frozen LLM-calibration corpus); set B one
  library (ego depletion, abstracts).

## Money

One batch, capped at **₹150** (`config/money.json` → `anthropic.
quality_test_cap_inr`), refused unless `--pay` is given and the padded
projection fits both the cap and the Anthropic account's remaining money
(account $5.00, buffer $0.50; separate from the Gemini rule). The free dry
run (`docs/runs/haiku-ab-dryrun.md`) gives the projection first. Errored
requests are reported, not silently retried.

## Addendum — 2026-12-19, still before any paid call

- **Same augment step for both arms (set A).** Stored Gemini extractions went through the extractor's
  compound-claim splitting (`parse.enforce_compound_splitting`); Haiku's output now goes through the same
  step before scoring, so claim counts and the invented-number denominator are comparable.
- **Chunked papers (3 in set A):** the invented-number check compares against the text of all chunks.
- **Hard spend ceiling:** the guard checks the larger of the padded projection and the worst case (every
  request uses all 16,000 `max_tokens`, thinking included): ₹77.22, under the ₹150 cap.
- **Metric 6 note:** Gemini's balanced accuracy on set C is 0.5 by construction (it flagged all pairs), so a
  constant answer would also pass the "≤ 5 points worse" bar; read set C's genuine recall and artifact
  rejection separately, not only the bar.
- **Set D, where we looked:** `docs/relationship-layer.md`, every entry of `frontend/public/data/accuracy.json`,
  `frontend/public/data/validation.json`, `data/validation/`, `data/review/`, `data/relationships/`,
  `tools/benchmark/`, `docs/findings/validation-v1.md`, `docs/benchmark-preregistration*.md`, and the full git
  history of file names. No saved follow-up labels and no ~0.57 follow-up measurement were found.

## Amendment 1 — owner decisions, 2026-12-20 (before dispatch; no paid call made yet)

These decisions are the owner's. Where they conflict with anything above, this amendment wins.
The requests the paid run sends are unchanged except for item 3 (two pairs added).

1. **Guard lines.** The two lines that name the generic Anthropic key variable to block or scrub it
   (`.claude/hooks/guard.py`, `tools/grow/run_weekly.py` SECRET_ENV) stay allowlisted in
   `backend/tests/test_no_anthropic_api_key.py`. Approved.

2. **Field agreement with Gemini: minimum 80% per field.** Pass needs every field at ≥ 0.80:
   set A, each list field's mean F1 (claims, limitations, future_work, methodologies, as defined in
   metric 2); set B, each of the 12 fields' status agreement, and value agreement where both arms
   report (a field where neither arm reports a value in any paper is n/a, not a fail). Also export
   **20 Haiku-vs-Gemini disagreements** (seeded, set B first: status or value disagreements, each with
   both values and both source sentences; topped up from set A unmatched items if B has fewer than 20)
   to `docs/runs/haiku-ab-disagreements.md` for the owner to judge.

3. **Audited pairs: all 23** (7 genuine / 11 artifact / 5 duplicate). The two pairs that matched two
   stored rows (audit items 12 and 13) are matched to the row Gemini flagged `contradicts` — the audit
   covers flagged pairs only, and exactly one candidate row of each is flagged. Correct verdict:
   genuine → `contradicts`; artifact → not `contradicts`; duplicate → `contradicts` (a duplicate is a
   real dispute counted twice, which no pair-level classifier can see). Gemini's stored verdicts give
   12 / 23 correct (7 genuine, 0 artifact, 5 duplicate). **Pass: Haiku correct ≥ Gemini correct AND
   Haiku misses no more of the 7 genuine than Gemini (0).**

4. **Follow-up precision: dropped from this test.** Recorded for a later test: Gemini's measured
   precision is **0.64** (recall 0.90) on the 40-item band (`docs/relationship-layer.md:156`).
   Correction to "Not measurable" above: the 40 labels **were** saved, but only in the git-ignored
   `scratch/` folder (`scratch/fw_labelled.json`, 40 items with a `gold` field; `scratch/fw_band.json`),
   so the later test may not need relabelling.

5. **New libraries:** deferred until after the result.

6. **Absolute quality** (only outputs this run produces; no extra paid calls).
   a. **Deterministic checks on every Haiku and Gemini output**, error rate per field per model:
      - quote verbatim: the source sentence is found in the paper text (`studydesign.extract._quoted`) — set B;
      - numbers: every number in a set-B value appears in its own source sentence; every number in a set-A
        claim appears in the paper's input text (the paper's year excluded);
      - value checks: design and result_direction in the allowed lists; sample_size a whole number > 0;
        datasets a list of names (`studydesign.extract.validate`);
      - effect-size consistency (CI contains the estimate, n > 0, units and direction consistent):
        **not applicable** — this run has no effect-size outputs; sample_size > 0 is checked above;
      - "not reported" only where absent: a "not reported" is flagged when the paper text matches that
        field's cue pattern (fixed now, case-insensitive): population `participants|subjects|sample of|adults|children|students|patients`;
        sample_size `\bn\s*=\s*\d|\d+\s+(participants|subjects|students|adults|children|patients)`;
        design `random|experiment|cohort|cross-sectional|meta-analy|longitudinal|survey|trial`;
        follow_up `follow-up|followed up|weeks later|months later|years later`;
        exposure_or_intervention `condition|manipulat|intervention|exposed|treatment|task`;
        outcome_definition `outcome|dependent variable|measured|performance on`;
        measurement `scale|questionnaire|measured (with|using|by)|inventory|task`;
        datasets `dataset|data set|database|panel|registry`;
        result_direction `significant|no effect|did not|increase|decrease|reduc|improv`;
        data_availability `data (are|is) available|osf\.io|open data|available (on|upon) request|repository`;
        code_availability `code (is|are) available|github|software is available|scripts`;
        preregistration `pre-?regist|registered report|clinicaltrials\.gov|aspredicted`.
      **Pass: on every field, Haiku's error rate ≤ Gemini's.** (Gemini's stored set-B outputs were
      saved after code validation, so its quote and value failures are read from the stored notes.)
   b. **Hand labels.** Score both arms against `scratch/corpus_review.csv` (60 papers; git-ignored; labelled
      in a build session) on the **33 of its papers that are in set A**: `limitation_scope` (prior / own /
      both / none; "unknown" excluded; an arm's label is derived from its limitations' `source_scope`:
      only prior_work → prior, only this_work → own, both → both, no limitations → none),
      `has_limitation` and `has_future_work`. Reported next to Gemini's earlier **73% (22/30)**
      (`PROGRESS.md:2861`; a different 30-paper subset). The 60-paper `on_domain` label is **not
      scorable**: extraction outputs no domain judgement. Reported only; no pass bar.
   c. **Blind rating sheet**: 40 extractions (20 Haiku, 20 Gemini), drawn seeded from set-B reported
      fields, stratified round-robin across the 12 fields, model hidden, shuffled, each next to its
      source sentence and paper title, in `docs/runs/haiku-ab-blind-rating.md` with columns correct /
      partly / wrong. The answer key is written to `data/qa/haiku/blind_key.json`; Claude does not open
      or summarise it until the owner says rating is finished.
   **Pass bars:** Haiku ≥ 80% fully correct on its 20 blind items (≥ 16), Haiku "wrong" ≤ Gemini
   "wrong", and every deterministic error rate (6a) no worse than Gemini's on any field.

7. **Final verdict rule.** Haiku passes only if it meets **every** pass bar in items 2, 3 and 6. Each bar
   is reported as met / not met with its numbers. The metrics and bars in the original sections above are
   still computed and reported, but they do not decide the verdict. **No verdict is given until the
   owner's blind ratings are in.**

Limits added: the 60-paper labels and the ego-depletion audit were made in build sessions (by AI), not by
experts; 6a's "not reported" cues are keyword heuristics, so a flag means "check", not "wrong".

## Amendment 3 — set-B re-run, 2026-12-20 (after the paid batch; before any set-B answer exists)

(Numbered by the owner. The 2026-12-19 addendum and amendment 1 come before it; there is no separate
amendment titled "2".)

**What happened.** The paid batch (197 requests, `data/qa/haiku/ab_state.json`) returned sets A
(117/117) and C (23/23). All 57 set-B (study design) requests errored before any answer was produced,
each with the API message "The compiled grammar is too large, which would cause performance issues."
This is our format bug, not the model's: the enforced answer format for the 12 fields (a value that may
be text, number or list, per field) compiled to a grammar the API refuses. `count_tokens` accepted the
same format, so the free dry run did not catch it. Spend for the first attempt: $0.1747 in the
Anthropic ledger, which records only the 140 returned requests.

**Change (owner decision, option 1).** Re-run set B only, once, with a simplified enforced format:
each field is `{value, source_sentence}` where value is flat text or a number. No lists, no `anyOf`.
A list field (datasets) comes back as delimited text and code turns it back into a list by one fixed
rule (`unflatten_answer`): a value that parses as a JSON array is that array; otherwise it is split on
`;`, trimmed, empties dropped; "not reported" is left as is; a whole-number float becomes an int. Then
the unchanged code validation (`studydesign.extract.validate`) runs. Same 57 papers, same prompts and
content (taken from the paid plan, not rebuilt), same model, effort, batch path and money rule. The
re-run is capped at the quality-test cap minus the spend so far.

**Pre-flight (new, before any paid batch).** Every distinct output format is compiled against the real
API with one minimal standard request (`preflight_formats`) before a batch is submitted. A refusal stops
the run with nothing submitted. Not free: an accepted check bills a few hundred input tokens (about
$0.0003), recorded in the ledger at standard rates.

**Reporting.** The first attempt is reported in the results, not hidden: 57/57 set-B requests errored,
with the reason above. Set-B metrics (item 2's set-B fields, item 6a, item 6c's blind sheet) come only
from the re-run. Sets A and C keep their first-attempt answers. The blind-sheet builder refuses to build
if either model has fewer than 20 reported items. If the re-run also fails, set B is reported as not
scorable and every bar that depends on it is "not met". Nothing else in the test changes.

## Amendment 4 — blind-sheet rater, 2026-12-20 (before the answer key is opened)

The owner chose not to rate further. Item 6c is scored with a single AI rater (rater A: Claude Opus 5.5
via chat, rating blind to model); ratings are stored in `data/qa/haiku/blind_ratings_raterA.json`. Every
6c result is labelled **"single AI rater, not human-validated"**. Pass bars are unchanged (Haiku ≥16/20
fully correct; Haiku wrong ≤ Gemini wrong; all 6a bars). Non-correct items are also reported split by
cause, using the rater's note, fixed here before the key is opened: schema problems are items 8, 28
(design has no lab-experiment category), 13, 40 (randomized controlled trial overstated, same cause) and
14, 33 (result_direction ambiguous for moderation effects); every other non-correct item counts as a
model problem. The split is reported only; it does not change a bar. Scored by `score_blind` in
`tools/qa/haiku_ab_amend1.py`.
