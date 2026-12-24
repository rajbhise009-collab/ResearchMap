"""Disagreement explainer: for each audited disagreement, the two studies
compared field by field (study-design-v1), every value with its source
sentence, and one label made by code:

  likely genuine contradiction | differs in population | differs in design |
  differs in follow-up | differs in measurement | differs in outcome definition |
  possibly compatible | not enough information

  python -m backend.app.api.explainer    # writes frontend/public/data/explainers/<result slug>.json

The label never changes the AI check result (the audit verdict); it is shown beside it.
Rules (deterministic):
  1. Fewer than COMPARABLE_MIN of the compared fields described by BOTH
     studies (a text value needs at least 2 descriptive words; a bare head
     count is not a population), or a result direction missing: not
     enough information.
  2. The first field that differs, in the order population, design,
     outcome definition, measurement, follow-up: "differs in <field>".
     Design differs when the two design categories differ; a text field
     differs when the two values share less than TEXT_SAME_MIN of their
     content words.
  3. No field differs and the result directions are opposite (positive vs
     negative, or either vs null): likely genuine contradiction.
  4. Otherwise (same direction, or mixed): possibly compatible.
Study-design fields come from data/studydesign/<slug>/<wid>.json (written
by the study-design pass); a paper without one has nothing to compare.
"""
from __future__ import annotations

import json
import re

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
SD_DIR = REPO_ROOT / "data" / "studydesign"
COMPARED = ("population", "design", "outcome_definition", "measurement", "follow_up")
SHOWN = ("population", "design", "sample_size", "follow_up", "exposure_or_intervention", "outcome_definition",
         "measurement", "datasets", "result_direction")
COMPARABLE_MIN = 3
TEXT_SAME_MIN = 0.3
AUDITED = {"genuine", "artifact", "duplicate"}
LABELS = ("likely genuine contradiction", "differs in population", "differs in design", "differs in follow-up",
          "differs in measurement", "differs in outcome definition", "possibly compatible", "not enough information")
_STOP = {"the", "a", "an", "of", "in", "and", "or", "with", "for", "to", "at", "on", "by", "from", "as", "who",
         "were", "was", "is", "are", "aged", "years", "year"}


def _words(s: str, keep_numbers: bool = True) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", str(s).lower())
            if w not in _STOP and (keep_numbers or not w.isdigit())}


def _informative(field: str, v) -> bool:
    """A population with fewer than 2 descriptive words (a bare head count,
    "3,998,626 individuals") cannot be compared. Other fields: as given
    (numbers are the content of a follow-up)."""
    return field != "population" or len(_words(v, keep_numbers=False)) >= 2


def _same(field: str, a, b) -> bool:
    if field == "design":
        return str(a).lower() == str(b).lower()
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return False
    return len(wa & wb) / len(wa | wb) >= TEXT_SAME_MIN


def label(fa: dict | None, fb: dict | None) -> tuple[str, str]:
    """(label, the rule that gave it) for two studies' fields."""
    def rep(f, k):
        return f and (f.get(k) or {}).get("status") == "reported"
    if not fa or not fb:
        return "not enough information", "study-design fields not extracted for both studies"
    both = [k for k in COMPARED if rep(fa, k) and rep(fb, k)
            and _informative(k, fa[k]["value"]) and _informative(k, fb[k]["value"])]
    if len(both) < COMPARABLE_MIN:
        return "not enough information", (f"only {len(both)} of {len(COMPARED)} compared fields are described by "
                                          f"both studies (needs {COMPARABLE_MIN})")
    if not (rep(fa, "result_direction") and rep(fb, "result_direction")):
        return "not enough information", "a study does not report the direction of its main result"
    for k in COMPARED:
        if k in both and not _same(k, fa[k]["value"], fb[k]["value"]):
            return f"differs in {k.replace('_', ' ').replace('follow up', 'follow-up')}", f"{k} differs"
    da, db = fa["result_direction"]["value"], fb["result_direction"]["value"]
    if {da, db} in ({"positive", "negative"},) or (da != db and "null" in (da, db) and "mixed" not in (da, db)):
        return "likely genuine contradiction", f"comparable studies, opposite results ({da} vs {db})"
    return "possibly compatible", f"comparable studies, results {da} and {db}"


def _sd(slug: str, wid: str) -> dict | None:
    p = SD_DIR / slug / f"{wid}.json"
    return json.loads(p.read_text()).get("fields") if p.exists() else None


def explain(slug: str, card: dict) -> dict:
    wa = (card.get("a_paper_id") or "").rsplit(":", 1)[-1]
    wb = (card.get("b_paper_id") or "").rsplit(":", 1)[-1]
    fa, fb = _sd(slug, wa), _sd(slug, wb)
    lab, why = label(fa, fb)
    rows = []
    for k in SHOWN:
        cell = lambda f: (({"value": "not verified", "source_sentence": None}
                           if (f or {}).get(k, {}).get("status") == "not verified" else
                           {"value": (f or {}).get(k, {}).get("value", "not reported"),
                            "source_sentence": (f or {}).get(k, {}).get("source_sentence", "not reported")})
                          if f else {"value": "not yet extracted", "source_sentence": None})
        rows.append({"field": k.replace("_", " "), "a": cell(fa), "b": cell(fb),
                     "compared": k in COMPARED})
    verdict = card.get("verdict") or (card.get("consumer") or {}).get("verdict")
    return {"result_slug": card.get("slug"), "a_paper": wa, "b_paper": wb, "label": lab, "label_rule": why,
            "audit_verdict": verdict, "audit_unchanged": True, "rows": rows,
            "note": "The label is made by code from the extracted study designs. It never changes the AI check result."}


def main() -> int:
    libs = json.loads((PUB / "libraries.json").read_text())["libraries"]
    out_dir = PUB / "explainers"
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for l in libs:
        d = PUB if l["snapshot_path"] == "/data" else PUB / l["snapshot_path"].removeprefix("/data/")
        for f in sorted((d / "opportunity").glob("*.json")) if (d / "opportunity").exists() else []:
            c = json.loads(f.read_text())
            v = c.get("verdict") or (c.get("consumer") or {}).get("verdict")
            if c.get("gap_type") != "disagreement" or v not in AUDITED:
                continue
            e = explain(l["slug"], {**c, "slug": f.stem})
            (out_dir / f"{f.stem}.json").write_text(json.dumps(e, ensure_ascii=False))
            counts[e["label"]] = counts.get(e["label"], 0) + 1
    print(f"explainers: {sum(counts.values())} audited disagreements {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
