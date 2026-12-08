# Benchmark pre-registration: human agreement with ResearchMap's verdicts

> **Registered.** The commit that adds this file under this name is the registration; its
> hash is recorded with the results. The sample (`tools/benchmark/sample.py`) is drawn only
> after that commit. Changes after registration are dated amendments at the end of this file,
> never edits.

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

- **2 independent raters per item**, PhD students or postdocs in the item's field, recruited
  by **2027-04-15**. Names are recorded privately, never in the repo; results use rater codes.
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

Thresholds set by the owner on 2026-12-08. All three are computed on the **expert majority**
label per item: the answer more than half of the raters chose. With 2 raters per item that
means both raters gave the same answer. Items with no majority (the two disagree), or whose
majority is "can't tell", are left out and their number is reported.

| rule | measure | passes if |
|---|---|---|
| G1 | status verdicts that match the expert majority, of all status items | **80% or more** |
| G2 | "no direct evidence found" verdicts (system: not addressed) that the expert majority judges already addressed | **20% or less** |
| G3 | flagged disagreements (system: contradicts) that the expert majority judges genuine (the claims conflict) | **70% or more** |

- Each is reported as a point estimate with its seeded bootstrap 95% interval; the rule is
  judged on the point estimate. For G2, items the majority judges *partly* addressed are
  reported alongside and do not count towards the 20%.
- Percent agreement and Cohen's kappa (rater vs system, rater vs rater) are always
  reported, per type and overall.
- **Gate 2a passes** if G1, G2 and G3 all pass; **fails** if any fails; is **inconclusive**
  if fewer than two raters finish or any rule has no usable items.
- Sample-size caveat, stated in advance: G3 rests on the 12 "contradicts" pairs that exist
  (2026-12-08), so its interval will be wide.

## What will be published

All four outcomes (pass, fail, inconclusive, and any item excluded with its reason), the
per-type tables and intervals, and the rating CSVs with rater codes. No outcome is
withheld. Changes after registration are listed as dated amendments, never edits.

## Not covered

Whether open questions are still open outside the library (that is verifier v2's job,
not yet run), the accuracy of briefs, and any library built after the sample is drawn.
