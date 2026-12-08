# Benchmark pre-registration: human agreement with ResearchMap's verdicts

> **DRAFT, NOT YET COMMITTED AS FINAL.** Nothing here is registered until the owner
> replaces every `<TO FILL>` below, removes this banner and commits the file under a
> final name. The sample must not be drawn (`tools/benchmark/sample.py`) before that
> commit; the commit's hash is the registration.

## Question

How often do independent human raters agree with the verdicts ResearchMap shows or
relies on, for three kinds of item?

1. **Status verdicts**: does a later paper address an open question an earlier paper
   raised (addressed / partly / not)? These verdicts decide which open questions the
   site lists (`fw_addressals.jsonl`).
2. **Disagreement pairs**: do two claims from different papers conflict? These decide
   which disagreements are flagged (`verdicts.jsonl`).
3. **Open questions**: is a listed open question a real, specific open question the
   paper states?

## Items (fixed before rating)

`tools/benchmark/sample.py`, seed **20261208**, about 120 items, drawn only from what
the system already recorded:

| type | n | drawn from | stratified by |
|---|---|---|---|
| status | 50 | addressal verdicts, all libraries | verdict (addressed / partial / not addressed), library |
| disagreement | 40 | classified claim pairs, all libraries | "contradicts" vs other: half and half where possible |
| open question | 30 | open questions the libraries list | library |

Known imbalance: on 2026-12-08 only 12 pairs across all libraries were classified
"contradicts", so the disagreement items are 12 "contradicts" and 28 other. Kappa is
reported with that prevalence; it is not reweighted.

## Raters and blinding

- `<TO FILL: number of raters (at least 2)>` raters, `<TO FILL: who (background), how recruited>`.
- Raters get `form.html` only: items shuffled, opaque ids, no system verdict, no library
  name. They judge only from what is shown and may answer "can't tell".
- Raters work independently; no discussion until all ratings are in.

## Measures (`tools/benchmark/agreement.py`)

- Rater vs system, per type and overall: percent agreement and Cohen's kappa, each with a
  seeded bootstrap 95% interval (2,000 resamples of items).
- Rater vs rater, pairwise: the same.
- "Can't tell" is counted and reported, and left out of agreement and kappa.
- Open questions: the system makes one claim per item (it is a real open question), so
  kappa is undefined; the share rated "real" is reported with its interval.

## Gate 2a: decision rules

The thresholds come from the owner's plan, which was not available when this draft was
written. They must be filled in before registration:

| measure | passes Gate 2a if | fails if |
|---|---|---|
| status: kappa, rater vs system (lower 95% bound) | `<TO FILL: Gate 2a threshold>` | `<TO FILL>` |
| disagreement: kappa, rater vs system (lower 95% bound) | `<TO FILL: Gate 2a threshold>` | `<TO FILL>` |
| open questions: share rated real (lower 95% bound) | `<TO FILL: Gate 2a threshold>` | `<TO FILL>` |
| raters vs each other: kappa (floor below which the task itself is unreliable) | `<TO FILL>` | `<TO FILL>` |

If rater-vs-rater agreement is below its floor, the result is **inconclusive**, not a
fail: the task is too ambiguous to score the system on.

## What will be published

All four outcomes (pass, fail, inconclusive, and any item excluded with its reason), the
per-type tables and intervals, and the rating CSVs with rater codes. No outcome is
withheld. Changes after registration are listed as dated amendments, never edits.

## Not covered

Whether open questions are still open outside the library (that is verifier v2's job,
not yet run), the accuracy of briefs, and any library built after the sample is drawn.
