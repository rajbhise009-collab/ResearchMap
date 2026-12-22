# Labelling rubric — ultra-processed-foods-health

Discriminator: contribution, not vocabulary. Adapted from `docs/labelling-rubric.md` for ultra-processed foods and health.

- **on-domain** (core): the paper is about ultra-processed foods (the NOVA class) **and** a health or diet-quality outcome.
- **borderline** (peripheral): both are present but not studied against each other.
- **off-domain**: sugar, snacks or food environments studied without the ultra-processed class.

## How the code applies it

`backend/app/corpus/domains_2026_12.py`: the subject and an outcome must both appear in the title, or within 30 words of
each other in the abstract. An outcome word alone never counts. Growth also applies the core scope in
`backend/app/grow/scope.py`, and
takes on-domain papers only.

## Check

Blind self-audit, 2026-12-22, 15 papers (titles and abstracts only, labels hidden), by AI, not by a person: in-or-out
agreement **93%** (80% required). `data/domains/ultra-processed-foods-health/audit_result.json`.
