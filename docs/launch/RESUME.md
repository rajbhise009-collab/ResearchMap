# Launch work: where it stands

Everything planned for launch is done except two things only the owner can do.

1. **Study design for the 293 papers behind the disagreements** (paid, at most $0.95, expected $0.27; asks for the Anthropic key):

   ```
   .venv/bin/python tools/launch/disagreement_papers.py --pay --cap-usd 0.95
   ```

   It can be stopped and started again; it never pays twice for a paper. Afterwards run the weekly run's rebuild steps and publish.
2. **Check the twelve flagship pairs** in `flagship-12.md` before posting any of them.

The re-check of the 216 disagreements is applied: see `recheck-2026-12-24/SUMMARY.md` and `docs/decisions.md` (2026-12-25).
