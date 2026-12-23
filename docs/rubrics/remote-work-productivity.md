# Labelling rubric — remote-work-productivity

Discriminator: contribution, not vocabulary. Adapted from `docs/labelling-rubric.md` for remote work and productivity.

- **on-domain** (core): the paper is about remote work, telework, or working from home **and** productivity, performance or work engagement.
- **borderline** (peripheral): both are present but not studied against each other.
- **off-domain**: who chooses to telework; well-being or isolation without any performance outcome.

## How the code applies it

`backend/app/corpus/domains_2026_12.py`: the subject and an outcome must both appear in the title, or within 30 words of
each other in the abstract. An outcome word alone never counts. Growth also applies the core scope in
`backend/app/grow/scope.py`, and
takes on-domain papers only.

## Check

Blind self-audit, 2026-12-22, 15 papers (titles and abstracts only, labels hidden), by AI, not by a person: in-or-out
agreement **80%** (80% required). `data/domains/remote-work-productivity/audit_result.json`.

Growth (2026-12-22): the paper's title must name the subject (`TITLE_MUST_NAME` in `backend/app/grow/scope.py`); added after the
deeper search let papers in that only mention it in passing.
