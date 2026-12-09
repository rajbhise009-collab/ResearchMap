# Benchmark pre-registration v2: disagreement labels and shared-data counts

> **DRAFT, NOT REGISTERED.** Nothing here is registered until the owner fills every `<TO FILL>`,
> removes this banner and commits the file under its final name
> (`docs/benchmark-preregistration-v2.md`). The commit's hash is the registration. No item is drawn
> before that commit. v1 (`docs/benchmark-preregistration.md`, registered in commit
> 726ed9938c6fe113519230a0073e192bf2840d7a) is unchanged by this draft.

## Question

How often do independent human raters agree with two things the site now shows, both made by code
from extracted study-design fields:

1. **Disagreement labels.** For each audited disagreement, code compares the two studies field by
   field and gives one label: *likely genuine contradiction*, *differs in population*, *differs in
   design*, *differs in follow-up*, *differs in measurement*, *differs in outcome definition*,
   *possibly compatible*, or *not enough information*. The label never changes the owner's audit
   verdict.
2. **Shared-data counts.** "N papers, M distinct datasets", where code groups extracted dataset or
   cohort names, with the papers listed for each dataset.

## Items (fixed before rating)

| type | n | drawn from | stratified by |
|---|---|---|---|
| disagreement label | `<TO FILL: all audited disagreements with study-design fields, or 40>` | audited disagreements | label |
| dataset grouping | `<TO FILL: 40>` | (paper, dataset name) pairs the code grouped | library |

Seed `<TO FILL>`. Items come only from what the system recorded; nothing is generated for the test.

## Raters and blinding

- 2 independent raters per item (as v1), PhD students or postdocs in the item's field; names recorded
  privately. `<TO FILL: recruitment date>`.
- Disagreement items: raters see the two studies' extracted fields **with their source sentences**,
  and the two claims. They choose the label they think fits, from the same eight. They never see the
  code's label.
- Dataset items: raters see a paper's source sentence naming the dataset and the code's group name,
  and answer "same dataset", "different dataset" or "can't tell".

## Measures

- Label agreement: percent agreement and Cohen's kappa (rater vs code, rater vs rater), with seeded
  bootstrap 95% intervals, as v1 (`tools/benchmark/agreement.py`).
- Two collapsed checks, reported separately: (a) *likely genuine contradiction* vs everything else;
  (b) *not enough information* vs everything else.
- Dataset grouping: precision of "same dataset" groupings, with interval.

## Decision rules (thresholds to be set by the owner)

| rule | measure | passes if |
|---|---|---|
| L1 | code label matches the expert majority | `<TO FILL>` |
| L2 | of code "likely genuine contradiction", the majority agrees | `<TO FILL>` |
| L3 | of code "possibly compatible", the majority judges the claims compatible | `<TO FILL>` |
| D1 | dataset groupings judged "same dataset" by the majority | `<TO FILL>` |

Inconclusive if fewer than two raters finish or any rule has no usable items. Outcomes, all tables
and the rating files (rater codes only) are published whatever they show; changes after
registration are dated amendments.

## Known limits, stated in advance

- Both features depend on the study-design extraction (schema `study-design-v1`), which is not yet
  run on any library: it needs a paid pass, waiting on money. Until then every label is *not enough
  information* and no dataset counts exist beyond the methodology extraction's dataset names.
- Disagreements are few: at most a few dozen audited pairs exist across libraries, so intervals will
  be wide.
