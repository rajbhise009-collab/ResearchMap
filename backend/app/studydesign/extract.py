"""Study-design extraction, schema v1 (behind LLMClient; nothing here runs a
paid call unless a real client is passed in).

The language model only extracts: for each field a value and one sentence
copied from the paper. Code then checks every quoted sentence against the
paper text it was given; a quote that is not found is not trusted (the
field becomes "not reported", with the reason kept). Code, not the model,
decides what is shown.

Versioned: SCHEMA_VERSION, and PROMPT_HASH (first 12 hex of the prompt
file's sha256). A changed prompt is a new file and a new version.

  python -m backend.app.studydesign.extract --dry-run   # free: projected cost of the paid steps
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import string
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.app.config import REPO_ROOT

SCHEMA_VERSION = "study-design-v1"
PROMPT_FILE = Path(__file__).with_name("prompt_v1.md")
PROMPT = PROMPT_FILE.read_text()
PROMPT_HASH = hashlib.sha256(PROMPT.encode()).hexdigest()[:12]
NOT_REPORTED = "not reported"
DESIGNS = ("randomized controlled trial", "cohort", "case-control", "cross-sectional", "meta-analysis",
           "systematic review", "modelling or simulation", "qualitative", "other")
DIRECTIONS = ("positive", "null", "negative", "mixed")
FIELDS = ("population", "design", "sample_size", "follow_up", "exposure_or_intervention", "outcome_definition",
          "measurement", "datasets", "result_direction", "data_availability", "code_availability",
          "preregistration")
OUT_TOKENS = 3800        # measured 2026-12-09 (diet pair papers, batch): 629 answer + 3,079 thinking
                         # tokens per paper, billed as output; 900 (answer only) underestimated 2.1x


class FieldValue(BaseModel):
    value: Any = NOT_REPORTED
    source_sentence: str = NOT_REPORTED
    status: Literal["reported", "not reported", "not verified"] = "not reported"   # not verified: withheld by the gate
    note: str | None = None             # why a value was not accepted, when it was not


class StudyDesign(BaseModel):
    schema_version: str = SCHEMA_VERSION
    paper_id: str
    input_source: Literal["abstract", "fulltext"]
    model: str
    prompt_hash: str = PROMPT_HASH
    fields: dict[str, FieldValue] = Field(default_factory=dict)


def render(title: str, text: str, source: str) -> str:
    return string.Template(PROMPT).safe_substitute(title=title or "", text=text or "",
                                                   source="full text" if source == "fulltext" else "abstract")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[‘’“”]", "'", s)).strip().lower()


def _quoted(sentence: str, text: str) -> bool:
    s = _norm(sentence).rstrip(".")
    return len(s) >= 12 and s in _norm(text)


def _json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-z]*\n?|```$", "", raw).strip()
    return json.loads(raw)


def validate(raw: str, *, paper_id: str, text: str, source: str, model: str,
             designs: tuple = DESIGNS, directions: tuple = DIRECTIONS) -> StudyDesign:
    """Parse the model's answer; code checks every field (allowed values,
    integer sample size, and that the quote really is in the text)."""
    data = _json(raw)
    out: dict[str, FieldValue] = {}
    for f in FIELDS:
        item = data.get(f) if isinstance(data.get(f), dict) else {}
        val, sent = item.get("value", NOT_REPORTED), str(item.get("source_sentence") or NOT_REPORTED)
        if val in (None, "", NOT_REPORTED, []) or sent == NOT_REPORTED:
            out[f] = FieldValue(value=[] if f == "datasets" else NOT_REPORTED)
            continue
        note = None
        if f == "design" and str(val).lower() not in designs:
            note = f"design {val!r} is not one of the allowed designs"
        elif f == "result_direction" and str(val).lower() not in directions:
            note = (f"direction {val!r} is not positive, null, negative or mixed" if directions == DIRECTIONS
                    else f"direction {val!r} is not one of " + ", ".join(directions))
        elif f == "sample_size" and not (isinstance(val, int) or (isinstance(val, str) and val.isdigit())):
            note = f"sample size {val!r} is not a whole number"
        elif f == "datasets" and not (isinstance(val, list) and all(isinstance(x, str) for x in val)):
            note = "datasets is not a list of names"
        elif not _quoted(sent, text):
            note = "the quoted sentence was not found in the paper text"
        if note:
            out[f] = FieldValue(value=[] if f == "datasets" else NOT_REPORTED, note=note)
            continue
        if f == "sample_size":
            val = int(val)
        elif f in ("design", "result_direction"):
            val = str(val).lower()
        out[f] = FieldValue(value=val, source_sentence=sent, status="reported")
    return StudyDesign(paper_id=paper_id, input_source="fulltext" if source == "fulltext" else "abstract",
                       model=model, fields=out)


def extract(paper_id: str, title: str, text: str, source: str, llm) -> StudyDesign:
    """One paper through `llm` (any LLMClient; a mock in tests)."""
    raw = llm.generate(render(title, text, source))
    return validate(raw, paper_id=paper_id, text=text, source=source,
                    model=getattr(llm, "model_name", None) or getattr(llm, "name", "unknown"))


# ---------------------------------------------------------------------------
# free dry run: projected cost of the paid steps, in the owner's order
# ---------------------------------------------------------------------------

def _paper_text(entry: dict) -> tuple[str, str]:
    from backend.app.corpus.multi_domain_extract import _paper_from_entry
    p = _paper_from_entry(entry)
    if entry.get("input_source") == "fulltext" and p.fulltext:
        return p.fulltext, "fulltext"
    return p.abstract or "", "abstract"


def projection(slug: str, wids: set[str] | None = None) -> dict:
    from backend.app.extraction.pricing import cost
    from backend.app.extraction.rate_limiter import estimate_tokens
    pre = json.loads((REPO_ROOT / "data" / "domains" / slug / "prelabelled.json").read_text())
    n = tin = 0
    for e in pre["entries"]:
        if wids is not None and e["wid"] not in wids:
            continue
        text, src = _paper_text(e)
        tin += estimate_tokens(render(e.get("title") or "", text, src))
        n += 1
    inr = cost(tin, n * OUT_TOKENS, batch=True) * 84.0
    return {"library": slug, "papers": n, "input_tokens": tin, "batch_inr": round(inr, 2),
            "batch_inr_padded_x1_5": round(inr * 1.5, 2)}


def disagreement_papers(slug: str) -> set[str]:
    pub = REPO_ROOT / "frontend" / "public" / "data" / "library" / slug / "opportunity"
    out = set()
    for f in pub.glob("opp-contra-*.json"):
        c = json.loads(f.read_text())
        out |= {x.rsplit(":", 1)[-1] for x in (c.get("a_paper_id"), c.get("b_paper_id")) if x}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Study-design extraction (schema v1)")
    ap.add_argument("--dry-run", action="store_true", help="free: projected cost of the paid steps")
    a = ap.parse_args(argv)
    if not a.dry_run:
        print("Only --dry-run is available from the command line; paid steps go through the money rule.")
        return 2
    steps = [("1 diet-and-mortality: papers in disagreement pairs",
              projection("diet-and-mortality", disagreement_papers("diet-and-mortality"))),
             ("2 diet-and-mortality: whole library", projection("diet-and-mortality"))]
    for s in ("ml-fairness", "nudge-effectiveness", "social-media-teen-mental-health"):
        steps.append((f"3 {s}: whole library", projection(s)))
    for name, p in steps:
        print(f"{name}: {p['papers']} papers, ~{p['input_tokens']:,} input tokens, batch ₹{p['batch_inr']:.2f} "
              f"(padded ₹{p['batch_inr_padded_x1_5']:.2f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
