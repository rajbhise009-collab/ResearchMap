# Labelling rubric — stereotype-threat

Discriminator: contribution, not vocabulary. Adapted from `docs/labelling-rubric.md` for stereotype threat.

- **on-domain** (core): the paper is about stereotype threat or stereotype lift **and** what it does: test performance, memory, engagement, belonging, or an intervention against it.
- **borderline** (peripheral): both are present but not studied against each other.
- **off-domain**: benevolent sexism, ageism or achievement gaps studied without stereotype threat.

## How the code applies it

`backend/app/corpus/domains_2026_12.py`: the subject and an outcome must both appear in the title, or within 30 words of
each other in the abstract. An outcome word alone never counts. Growth also applies the core scope in
`backend/app/grow/scope.py`, and
takes on-domain papers only.

## Check

Blind self-audit, 2026-12-22, 15 papers (titles and abstracts only, labels hidden), by AI, not by a person: in-or-out
agreement **100%** (80% required). `data/domains/stereotype-threat/audit_result.json`.

Growth (2026-12-22): the paper's title must name the subject (`TITLE_MUST_NAME` in `backend/app/grow/scope.py`); added after the
deeper search let papers in that only mention it in passing.
