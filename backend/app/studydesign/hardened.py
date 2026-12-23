"""Study-design hardened prompt v2 (test 3 pre-registration, owner decision 2026-12-20).

One prompt for every candidate. General rules drawn from test-2 error TYPES (docs/runs/test2-haiku-errors.md):
randomization claimed without being stated, numbers not in the quoted sentence, paraphrased or merged quotes,
multi-study values. Differences from schema v2 (v2.py, kept unchanged):
  - design adds "experiment (randomization not stated)"; "randomized experiment" still needs "random" in the text;
  - source_sentence may hold several verbatim sentences separated by " || "; each must be in the text, and every
    number in the value must appear in them;
  - the prompt hash is carried in provenance (StudyDesign.prompt_hash) and in result keys.
"""
from __future__ import annotations

import hashlib
import json
import re
import string
from pathlib import Path

from backend.app.studydesign import extract as SD

PROMPT_VERSION = "studydesign-hardened-v2"
PROMPT = Path(__file__).with_name("prompt_hardened_v2.md").read_text()
PROMPT_HASH = hashlib.sha256(PROMPT.encode()).hexdigest()[:12]
DESIGNS = ("randomized experiment", "experiment (randomization not stated)", "quasi-experiment",
           "observational cohort", "cross-sectional", "case-control", "meta-analysis", "systematic review",
           "theory or narrative review", "other")
DIRECTIONS = ("positive", "negative", "null", "mixed", "moderation or interaction", "not applicable")
FIELDS = SD.FIELDS
SEP = " || "
NOTE_NOT_RANDOM = "design 'randomized experiment' but the paper text never states randomization"
NOTE_QUOTE = "the quoted sentence was not found in the paper text"


def render(title: str, text: str, source: str) -> str:
    return string.Template(PROMPT).safe_substitute(title=title or "", text=text or "",
                                                   source="full text" if source == "fulltext" else "abstract")


def sentences(source_sentence: str) -> list[str]:
    return [s.strip() for s in str(source_sentence or "").split("||") if s.strip()]


def quoted(source_sentence: str, text: str) -> bool:
    parts = sentences(source_sentence)
    return bool(parts) and all(SD._quoted(p, text) for p in parts)


def validate(raw: str, *, paper_id: str, text: str, source: str, model: str,
             prompt_hash: str = PROMPT_HASH, prompt_version: str = PROMPT_VERSION):
    """Code checks every field: allowed values, whole-number sample size, every quoted sentence verbatim in the
    text, randomization stated for 'randomized experiment'. Provenance carries this prompt's hash."""
    from backend.app.extraction.anthropic_client import unflatten_answer
    fixed = unflatten_answer(raw)
    # v1's checker accepts one sentence; check multi-sentence quotes here and pass the first sentence through
    d = SD._json(fixed) if fixed else {}
    multi_bad = set()
    if isinstance(d, dict):
        for f, item in d.items():
            if isinstance(item, dict) and SEP.strip() in str(item.get("source_sentence") or ""):
                ok = quoted(item["source_sentence"], text)
                if not ok:
                    multi_bad.add(f)
                item["_full_quote"] = item["source_sentence"]
                item["source_sentence"] = sentences(item["source_sentence"])[0] if ok else "\x00not-in-text"
        fixed = json.dumps(d)
    sd = SD.validate(fixed, paper_id=paper_id, text=text, source=source, model=model,
                     designs=DESIGNS, directions=DIRECTIONS)
    for f in FIELDS:
        fv = sd.fields[f]
        item = d.get(f) if isinstance(d, dict) and isinstance(d.get(f), dict) else {}
        if fv.status == "reported" and item.get("_full_quote"):
            sd.fields[f] = fv.model_copy(update={"source_sentence": item["_full_quote"]})
        elif f in multi_bad:
            sd.fields[f] = fv.model_copy(update={"note": NOTE_QUOTE})
    dz = sd.fields["design"]
    if dz.status == "reported" and str(dz.value).lower() == "randomized experiment" and not re.search("random", text or "", re.I):
        sd.fields["design"] = dz.model_copy(update={"value": None, "status": SD.NOT_REPORTED, "note": NOTE_NOT_RANDOM})
    return sd.model_copy(update={"prompt_hash": prompt_hash, "schema_version": prompt_version})
