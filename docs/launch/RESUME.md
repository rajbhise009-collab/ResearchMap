# Launch-ready: where the work stands (2026-12-24, evening)

Integration branch `launch-ready` (main checkout). Tracks: `lr-a`, `lr-b`, `lr-d` in `../rm-wt/`. Rules and file ownership: `recheck-2026-12-24/brief.md`.

- Track C command (owner runs it): `.venv/bin/python tools/launch/disagreement_papers.py --pay --cap-usd 0.95`.
- Re-check of the 216 disagreements: read, NOT applied. 37 keep, 152 less sure, 27 not a disagreement (`recheck-2026-12-24/`).
  Check: `tools/launch/apply_recheck.py --from docs/launch/recheck-2026-12-24 --pairs PAIRS`; PAIRS comes from
  `tools/launch/passages.py --out DIR` (run it before regenerating the site data). Add `--write` to apply.
  Still owed first: the lead's own reading of the failures, and the owner's word on listing 37 instead of 216.
- Then: pass `checked_against` through contradiction_audit.py and the exporters; flagship file (only 12 kept pairs have both papers in full,
  5 of them psychology or remote work, so "at least 8" cannot be met yet); merge a, b, d; apply their integration notes; regenerate once;
  one build; full suite; screenshots; guards; one e2e; PR; merge; publish; live check.
