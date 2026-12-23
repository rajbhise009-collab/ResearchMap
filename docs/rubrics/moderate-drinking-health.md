# Labelling rubric — moderate-drinking-health

Discriminator: contribution, not vocabulary. Adapted from `docs/labelling-rubric.md` for moderate drinking and health.

- **on-domain** (core): the paper is about light, low-risk or moderate drinking (a dose, not alcohol in general) **and** a health outcome: mortality, heart disease, stroke, cancer, cognition, diabetes.
- **borderline** (peripheral): both are present but not studied against each other.
- **off-domain**: risk-factor papers that list alcohol among many exposures; treatment of alcohol dependence.

## How the code applies it

`backend/app/corpus/domains_2026_12.py`: the subject and an outcome must both appear in the title, or within 30 words of
each other in the abstract. An outcome word alone never counts. Growth also applies the core scope in
`backend/app/grow/scope.py`, which requires the title to name alcohol or drinking, and
takes on-domain papers only.

## Check

Blind self-audit, 2026-12-22, 15 papers (titles and abstracts only, labels hidden), by AI, not by a person: in-or-out
agreement **80%** (80% required). `data/domains/moderate-drinking-health/audit_result.json`.
