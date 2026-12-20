"""Study-design schema v2 (Haiku test 2 pre-registration, owner decision 2026-12-20).

Used by Haiku test 2 and bulk grow, for both providers. v1 (extract.py) is
unchanged so existing stored outputs keep their meaning.

Changes from v1: design categories (lab experiments count as "randomized
experiment", which is accepted only if the paper text states randomization),
result_direction adds "moderation or interaction" and "not applicable", and
every value is flat text or a number (datasets arrive "; "-delimited and are
split back by anthropic_client.unflatten_answer before validation).
"""
from __future__ import annotations

import hashlib
import re
import string
from pathlib import Path

from backend.app.studydesign import extract as SD

PROMPT = Path(__file__).with_name("prompt_v2.md").read_text()
PROMPT_HASH = hashlib.sha256(PROMPT.encode()).hexdigest()[:12]
SCHEMA_VERSION = "studydesign-v2"
DESIGNS = ("randomized experiment", "quasi-experiment", "observational cohort", "cross-sectional",
           "case-control", "meta-analysis", "systematic review", "theory or narrative review", "other")
DIRECTIONS = ("positive", "negative", "null", "mixed", "moderation or interaction", "not applicable")
FIELDS = SD.FIELDS
NOTE_NOT_RANDOM = "design 'randomized experiment' but the paper text never states randomization"
_RANDOM = re.compile(r"random", re.I)


def quoted(source_sentence: str, text: str) -> bool:
    return SD._quoted(source_sentence, text)


def render(title: str, text: str, source: str) -> str:
    return string.Template(PROMPT).safe_substitute(title=title or "", text=text or "", source=source or "")


def validate(raw: str, *, paper_id: str, text: str, source: str, model: str):
    """v1 validation with the v2 allowed values, then the randomization rule."""
    from backend.app.extraction.anthropic_client import unflatten_answer
    sd = SD.validate(unflatten_answer(raw), paper_id=paper_id, text=text, source=source, model=model,
                     designs=DESIGNS, directions=DIRECTIONS)
    d = sd.fields["design"]
    if d.status == "reported" and str(d.value).lower() == "randomized experiment" and not _RANDOM.search(text or ""):
        sd.fields["design"] = d.model_copy(update={"value": None, "status": SD.NOT_REPORTED, "note": NOTE_NOT_RANDOM})
    return sd
