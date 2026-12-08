# Method-transfer leads: keeping them steady from week to week

**Finding, 2026-12-08.** A change to how ResearchMap finds method-transfer leads, and what it did
to their week-to-week churn, measured by replaying the last six weekly runs offline (no paid calls).

## What a method-transfer lead is

A method-transfer lead pairs two papers in a library: paper A uses a method, and paper B reports
a limitation of its own work that the method might help with. The two papers barely cite each
other, and the method does not appear in B's part of the literature. A lead is a suggestion to
check, not a finding. A language model then reads each lead once and marks it worth a look or
sets it aside. Everything else is ordinary code.

## The problem

Every weekly run rebuilt the leads from scratch. The papers were grouped into clusters, and a lead
existed only if the new grouping produced it again. Adding a single paper could reshuffle every
cluster, so leads came and went although nothing about the two papers had changed.

Over the six weekly runs from 2 November to 8 December 2026, in the four libraries that grow:

- 12 of 24 new leads disappeared within a week;
- none of the 17 new leads old enough to judge lasted two weeks;
- the two leads that were shown as worth a look each lasted one week.

Every one of those removals gave the same reason: the clusters had been recomputed. None was about
the papers themselves.

## What changed

1. **Clusters carry over.** Each run starts from last run's clusters instead of from scratch, and
   the number of clusters changes only when the library has grown enough to need a whole new one.
   A cluster keeps its label from one week to the next.
2. **A lead is judged on its own evidence.** Once found, a lead stays while the facts about its
   two papers still hold. Both papers are still in the library. A method claim of A still closely
   matches B's work. B still reports a limitation of its own work. A's method is still absent from
   the papers nearest to B. The two papers still do not cite each other, and they share at most
   two citation links. Whether the clusters happen to produce the lead again no longer matters.
   When a lead does leave, its page stays, with a dated status line naming the fact that changed.
3. **A new lead waits one run before it is shown.** A newly found lead is recorded as a candidate
   and is not shown. It is listed only if it still holds in the next run. Only listed leads go to
   the language-model check, so no money is spent on leads that would have vanished.

A "run" here means a weekly run that changed the library's papers. Rebuilding the site with the
same papers changes nothing.

## Measured: the last six weekly runs, before and after

Leads per run in the four growing libraries. "Listed" is everything visible: shown as worth a look,
plus set aside after the language-model check. Before is what the site published. After is the
same six runs replayed offline with the new method, from the data each run had, at no cost.

| run | listed before | listed after | shown before | shown after | new before | new after | left before | left after | candidates after |
|---|---|---|---|---|---|---|---|---|---|
| 2 Nov | 6 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 2 |
| 9 Nov | 0 | 2 | 0 | 0 | 0 | 2 | 6 | 0 | 0 |
| 16 Nov | 11 | 2 | 2 | 0 | 11 | 0 | 0 | 0 | 6 |
| 23 Nov | 11 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 6 |
| 30 Nov | 7 | 8 | 0 | 1 | 7 | 6 | 11 | 0 | 3 |
| 8 Dec | 11 | 10 | 0 | 1 | 10 | 2 | 6 | 0 | 4 |

| | before | after |
|---|---|---|
| new leads gone within a week | 12 of 24 | 0 of 8 |
| new leads still there two weeks later | 0 of 17 | 2 of 2 |
| leads shown as worth a look, still there two weeks later | 0 of 2 | 1 shown, too recent to judge |

On 23 November no papers were added, so nothing moved: the six candidates of 16 November were
listed at the next run that added papers, on 30 November.

## What this does not show

- The numbers are small: four libraries and six weeks. Under the new method only one lead was
  shown as worth a look in this window, and it was listed on 30 November, so the replay cannot yet
  say whether shown leads last two weeks. The weekly runs from now on will.
- Fewer leads are listed at first, because each waits a run. That is the intended trade.
- New leads are still first found through clusters. The new method changes what a lead needs to
  stay, not how it is first noticed.
- When the change went live, the 11 method-transfer leads on the site were kept as listed. Three of
  them do not meet the new evidence test: in one, the two papers cite each other directly. They will
  leave at the next weekly run that adds papers, and their pages will stay with a status line
  saying why.
- The LLM-calibration library is left out of the tables. It does not grow, and its 12 leads did not
  change in any of these runs.

Reproduce the tables: `python tools/qa/replay_method_transfer.py` (offline, free).
Code: `backend/app/reasoning/stable_holes.py`; each library's record is
`data/domains/<library>/reasoning/method_transfer_leads.json`; the rule is criterion 4 in
`docs/opportunity-criteria.md`.
