# Proposal: keep method-transfer leads stable across weekly runs

Status: **approved and built (2026-12-08)**, with one added rule: a new lead is shown only after it
appears in two consecutive runs (until then it is a hidden "candidate"). Measured result:
`docs/findings/method-transfer-stability.md`. Note: the "leads" totals in the first table below
include the LLM-calibration library's 12 unchanged leads; the findings page counts the four
growing libraries only. One change from this proposal: the "weakly linked" test is pair-level (no
direct citation, at most 2 shared citation links), because citation counts between whole
neighbourhoods rejected nearly every lead in the replay. New leads are still discovered through
clusters, from the warm-started clusters and a fresh clustering together, because warm-starting
alone found no new leads at all.

## What the last six weekly runs show

Method-transfer leads (`opp-<library>-hole-…`) per published run, all libraries, from the
committed snapshots (`frontend/public/data/**/opportunities.json` at each weekly grow commit):

| run | leads | shown | set aside | new | new, shown | new, set aside | left since last run |
|---|---|---|---|---|---|---|---|
| 2026-11-02 | 18 | 2 | 16 | 6 | 0 | 6 | 0 |
| 2026-11-09 | 12 | 2 | 10 | 0 | 0 | 0 | 6 |
| 2026-11-16 | 23 | 4 | 19 | 11 | 2 | 9 | 0 |
| 2026-11-23 | 23 | 4 | 19 | 0 | 0 | 0 | 0 |
| 2026-11-30 | 19 | 2 | 17 | 7 | 0 | 7 | 11 |
| 2026-12-08 | 23 | 2 | 21 | 10 | 0 | 10 | 6 |

New leads followed up (cohorts that can be judged):

| created | new | still there 1 week later | still there 2 weeks later |
|---|---|---|---|
| 2026-11-02 | 6 | 0 | 0 |
| 2026-11-16 | 11 | 11 | 0 |
| 2026-11-30 | 7 | 1 | n/a yet |

- **12 of 24 new leads (50%) vanished within a week**, and **0 of 17** lasted two weeks. Both shown
  leads created on 2026-11-16 left on 2026-11-30.
- None left with evidence about the lead itself: every removal reason is "method-transfer candidates
  are recomputed every run from the library's paper clusters; with the library's current papers
  this pair is no longer a candidate".
- The 12 leads that existed before 2026-10-26 are all still there: the churn is in what new
  papers trigger.

The threshold (a third) is exceeded, so a fix is proposed.

## Why they churn

`score_structural_holes` (backend/app/reasoning/scorers.py) re-clusters every library from scratch:

1. k = round(√n) (`run_library_scorers.n_clusters_for`): it changes as a library grows.
2. k-means starts from `k` papers drawn with a fixed seed from the sorted paper list. Adding one
   paper shifts the list, so the starting points, and the whole partition, can change.
3. A lead needs A and B in different clusters with at most 2 citations between the clusters,
   and A's method absent from B's cluster. All three depend on the partition, so a new
   partition removes leads whose papers, method, limitation and similarity have not changed.

## Proposed fix (deterministic, ₹0)

1. **Judge a kept lead on its own evidence.** A lead found in an earlier run is re-checked
   on pair-level facts only: the A method claim still matches B's limitation at the threshold,
   B's limitation is still open (not addressed by a later paper), and A's method is still absent
   from B's neighbourhood, measured on B's nearest papers rather than on a cluster. It stays while
   these hold. It leaves only when one of them stops holding, and its status line names which one
   and the paper that changed it.
2. **Stable clusters for new leads.** Store each run's centroids
   (`data/domains/<slug>/reasoning/clusters.json`) and warm-start k-means from them. Match
   new clusters to old ones by member overlap so labels persist. Change k only when √n moves past
   the current k by a margin (hysteresis), not on every added paper.
3. **Measure it.** Each weekly Issue reports lead churn (new, left, left without pair-level
   evidence). Acceptance: replaying the last six runs from git, fewer than a third of new leads
   leave within a week without pair-level evidence. Existing leads keep their ids (`opp:hole:A->B`),
   so no page moves.

No LLM call is added. The existing confirmation step (at most 15 leads per library) is unchanged
and only sees fewer re-generated duplicates. It touches the reasoning engine, so it would be its
own PR with the full e2e, and the scorer's output would change, so you would review a before and
after list first.
