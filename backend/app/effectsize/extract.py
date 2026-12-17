"""Effect sizes for the papers in a disagreement (schema v1). Behind LLMClient: nothing here makes a paid call unless a
real client is passed in, and nothing is run without the owner's dispatch (see run.py and docs/runs/).

The language model only EXTRACTS: for each field a value and one sentence copied from the paper. Code then checks every
value. A value that fails a check is kept and shown as "Not yet verified" with the reason (never dropped, never
"corrected"); a value the paper does not give is "not reported" (never inferred or computed). No pooled estimate, no
meta-analysis, no verdict is made anywhere in this package.

Checks (deterministic):
  the quoted sentence is in the paper text; each number really appears in its sentence;
  the measure is one of the allowed ones; unit sanity (ratios are positive, correlations lie in -1..1, percentage
  points in -100..100); direction agrees with the sign of the estimate; the confidence interval contains the estimate
  (low < high); n is a positive whole number.

Versioned: SCHEMA_VERSION and PROMPT_HASH (first 12 hex of the prompt file's sha256).
"""
from __future__ import annotations

import hashlib
import json
import re
import string
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.app.config import REPO_ROOT

SCHEMA_VERSION = "effect-size-v1"
PROMPT_FILE = Path(__file__).with_name("prompt_v1.md")
PROMPT = PROMPT_FILE.read_text()
PROMPT_HASH = hashlib.sha256(PROMPT.encode()).hexdigest()[:12]
NOT_REPORTED = "not reported"
RATIOS = ("risk ratio", "hazard ratio", "odds ratio")
MEASURES = (*RATIOS, "mean difference", "standardized mean difference", "correlation", "regression coefficient",
            "percentage-point difference", "other")
DIRECTIONS = ("increase", "decrease", "no difference")
FIELDS = ("effect_measure", "effect_value", "ci", "ci_level", "standard_error", "n", "direction")
OUT_TOKENS = 3800       # the study-design extraction measured 629 answer + 3,079 thinking tokens per paper (2026-12-09);
                        # the same model and a similar task, so the same figure is used until this one is measured
OUT = REPO_ROOT / "data" / "effectsize"

Status = Literal["reported", "not reported", "not yet verified"]


class FieldValue(BaseModel):
    value: Any = NOT_REPORTED
    source_sentence: str = NOT_REPORTED
    status: Status = "not reported"
    note: str | None = None          # why a value is "not yet verified"


class Check(BaseModel):
    name: str
    ok: bool
    detail: str


class EffectSize(BaseModel):
    schema_version: str = SCHEMA_VERSION
    paper_id: str
    claim_text: str
    claim_key: str
    input_source: Literal["abstract", "fulltext"]
    model: str
    prompt_hash: str = PROMPT_HASH
    fields: dict[str, FieldValue] = Field(default_factory=dict)
    checks: list[Check] = Field(default_factory=list)
    verification: Literal["verified", "not yet verified", "not reported"] = "not reported"


def claim_key(paper_id: str, claim_text: str) -> str:
    return hashlib.sha1(f"{paper_id}|{claim_text}".encode()).hexdigest()[:12]


def render(title: str, claim: str, text: str, source: str) -> str:
    return string.Template(PROMPT).safe_substitute(title=title or "", claim=claim or "", text=text or "",
                                                   source="full text" if source == "fulltext" else "abstract")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[‘’“”]", "'", s)).strip().lower()


def _quoted(sentence: str, text: str) -> bool:
    s = _norm(sentence).rstrip(".")
    return len(s) >= 12 and s in _norm(text)


_NUM = re.compile(r"[-−–]?\d[\d,]*(?:\.\d+)?|[-−–]?\.\d+")


def _numbers(sentence: str) -> list[float]:
    out = []
    for m in _NUM.findall(sentence):
        t = m.replace("−", "-").replace("–", "-")
        t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)
        try:
            out.append(float(t))
        except ValueError:
            pass
    return out


def _in_sentence(x: float, sentence: str) -> bool:
    nums = _numbers(sentence)
    return any(abs(x - n) < 1e-9 or abs(x + n) < 1e-9 and x < 0 for n in nums)      # a "-" may be a dash in the text


def _num(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.replace("−", "-").replace("–", "-").strip())
        except ValueError:
            return None
    return None


def _json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-z]*\n?|```$", "", raw).strip()
    return json.loads(raw)


def validate(raw: str, *, paper_id: str, claim_text: str, text: str, source: str, model: str) -> EffectSize:
    """Parse the model's answer and run every deterministic check. Never raises on a bad value: it is recorded."""
    data = _json(raw)
    f: dict[str, FieldValue] = {}
    checks: list[Check] = []
    for name in FIELDS:
        item = data.get(name) if isinstance(data.get(name), dict) else {}
        val, sent = item.get("value", NOT_REPORTED), str(item.get("source_sentence") or NOT_REPORTED)
        if val in (None, "", NOT_REPORTED, []) or sent == NOT_REPORTED:
            f[name] = FieldValue()
            continue
        notes = []
        if not _quoted(sent, text):
            notes.append("the quoted sentence was not found in the paper text")
        fv = FieldValue(value=val, source_sentence=sent, status="reported")
        if notes:
            fv.status, fv.note = "not yet verified", "; ".join(notes)
        f[name] = fv

    def fail(name: str, why: str, *fields: str) -> None:
        checks.append(Check(name=name, ok=False, detail=why))
        for k in fields:
            if f[k].status == "reported":
                f[k].status, f[k].note = "not yet verified", why

    def ok(name: str, detail: str) -> None:
        checks.append(Check(name=name, ok=True, detail=detail))

    measure = f["effect_measure"].value if f["effect_measure"].status != "not reported" else None
    if measure is not None:
        measure = str(measure).lower()
        f["effect_measure"].value = measure
        if measure not in MEASURES:
            fail("measure is an allowed one", f"{measure!r} is not one of the allowed effect measures", "effect_measure")
        else:
            ok("measure is an allowed one", measure)
    est = _num(f["effect_value"].value) if f["effect_value"].status != "not reported" else None
    if f["effect_value"].status != "not reported":
        if est is None:
            fail("estimate is a number", f"{f['effect_value'].value!r} is not a number", "effect_value")
        else:
            f["effect_value"].value = est
            if _in_sentence(est, f["effect_value"].source_sentence):
                ok("estimate appears in its sentence", str(est))
            else:
                fail("estimate appears in its sentence", f"{est} is not in the quoted sentence", "effect_value")
    ci = None
    if f["ci"].status != "not reported":
        v = f["ci"].value
        lo, hi = (_num(v[0]), _num(v[1])) if isinstance(v, (list, tuple)) and len(v) == 2 else (None, None)
        if lo is None or hi is None:
            fail("interval is two numbers", f"{v!r} is not a [low, high] pair of numbers", "ci")
        else:
            ci = (lo, hi)
            f["ci"].value = [lo, hi]
            if _in_sentence(lo, f["ci"].source_sentence) and _in_sentence(hi, f["ci"].source_sentence):
                ok("interval appears in its sentence", f"{lo} to {hi}")
            else:
                fail("interval appears in its sentence", f"{lo} and {hi} are not both in the quoted sentence", "ci")
            if not lo < hi:
                fail("interval is ordered", f"low {lo} is not below high {hi}", "ci")
    lvl = _num(f["ci_level"].value) if f["ci_level"].status != "not reported" else None
    if f["ci_level"].status != "not reported":
        if lvl is None or not 0 < lvl < 100:
            fail("interval level is a percentage", f"{f['ci_level'].value!r} is not between 0 and 100", "ci_level")
        else:
            f["ci_level"].value = lvl
    se = _num(f["standard_error"].value) if f["standard_error"].status != "not reported" else None
    if f["standard_error"].status != "not reported":
        if se is None or se <= 0 or not _in_sentence(se, f["standard_error"].source_sentence):
            fail("standard error is a positive number in its sentence", f"{f['standard_error'].value!r}",
                 "standard_error")
        else:
            f["standard_error"].value = se
    if f["n"].status != "not reported":
        n = _num(f["n"].value)
        if n is None or n != int(n) or n <= 0 or not _in_sentence(n, f["n"].source_sentence):
            fail("n is a positive whole number in its sentence", f"{f['n'].value!r}", "n")
        else:
            f["n"].value = int(n)
            ok("n is a positive whole number in its sentence", str(int(n)))
    direction = None
    if f["direction"].status != "not reported":
        direction = str(f["direction"].value).lower()
        f["direction"].value = direction
        if direction not in DIRECTIONS:
            fail("direction is an allowed one", f"{direction!r} is not increase, decrease or no difference", "direction")
            direction = None

    # unit sanity and consistency (only on what was reported)
    if est is not None and measure in MEASURES:
        null = 1.0 if measure in RATIOS else 0.0
        if measure in RATIOS and (est <= 0 or (ci and ci[0] <= 0)):
            fail("ratio is positive", f"a {measure} must be above 0 (estimate {est}"
                 + (f", interval {ci[0]} to {ci[1]})" if ci else ")"), "effect_value", *(["ci"] if ci else []))
        elif measure == "correlation" and (abs(est) > 1 or (ci and (abs(ci[0]) > 1 or abs(ci[1]) > 1))):
            fail("correlation lies in -1 to 1", f"estimate {est} or its interval is outside -1 to 1", "effect_value",
                 *(["ci"] if ci else []))
        elif measure == "percentage-point difference" and abs(est) > 100:
            fail("percentage points lie in -100 to 100", f"estimate {est} is outside -100 to 100", "effect_value")
        else:
            ok("unit is consistent with the measure", f"{measure}: {est}")
        if ci and ci[0] < ci[1]:
            if ci[0] <= est <= ci[1]:
                ok("interval contains the estimate", f"{ci[0]} <= {est} <= {ci[1]}")
            else:
                fail("interval contains the estimate", f"estimate {est} is outside its interval {ci[0]} to {ci[1]}",
                     "effect_value", "ci")
        if direction is not None:
            sign = "increase" if est > null else "decrease" if est < null else "no difference"
            if direction == "no difference" and ci and ci[0] < ci[1]:
                good = ci[0] <= null <= ci[1]
            else:
                good = direction == sign or (direction == "no difference" and sign == "no difference")
            if good:
                ok("direction agrees with the estimate", f"{direction}, estimate {est} against {null:g}")
            else:
                fail("direction agrees with the estimate",
                     f"reported direction is {direction} but the estimate {est} against {null:g} reads {sign}"
                     if not (direction == "no difference" and ci) else
                     f"reported direction is no difference but the interval {ci[0]} to {ci[1]} excludes {null:g}",
                     "direction", "effect_value")
    has_effect = f["effect_value"].status != "not reported" and f["effect_measure"].status != "not reported"
    if not has_effect:
        verification = "not reported"
    elif all(c.ok for c in checks) and all(v.status != "not yet verified" for v in f.values()):
        verification = "verified"
    else:
        verification = "not yet verified"
    return EffectSize(paper_id=paper_id, claim_text=claim_text, claim_key=claim_key(paper_id, claim_text),
                      input_source="fulltext" if source == "fulltext" else "abstract", model=model, fields=f,
                      checks=checks, verification=verification)


def extract(paper_id: str, title: str, claim_text: str, text: str, source: str, llm) -> EffectSize:
    """One (paper, claim) through `llm` (any LLMClient; a mock in tests)."""
    raw = llm.generate(render(title, claim_text, text, source))
    return validate(raw, paper_id=paper_id, claim_text=claim_text, text=text, source=source,
                    model=getattr(llm, "model_name", None) or getattr(llm, "name", "unknown"))


# ---------------------------------------------------------------------------
# what to extract: every live disagreement paper, with the claim it carries in that disagreement
# ---------------------------------------------------------------------------

def disagreement_items(pub: Path | None = None) -> list[dict]:
    """One item per (paper, claim) across every library's live disagreement results (listed, not retired), whatever the
    audit verdict: the pages of set-aside pairs are live too. A paper in several disagreements with the same claim text
    is one item."""
    pub = pub or REPO_ROOT / "frontend" / "public" / "data"
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    seen: dict[tuple[str, str], dict] = {}
    for l in libs:
        d = pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/")
        for it in sorted((d / "opportunity").glob("*.json")) if (d / "opportunity").exists() else []:
            c = json.loads(it.read_text())
            if c.get("gap_type") != "disagreement" or c.get("status_change"):
                continue
            for side in ("a", "b"):
                pid, txt = c.get(f"{side}_paper_id"), c.get(f"{side}_text")
                if not (pid and txt):
                    continue
                k = (pid, txt)
                item = seen.setdefault(k, {"library": l["slug"], "paper_id": pid, "wid": pid.rsplit(":", 1)[-1],
                                           "claim_text": txt, "claim_key": claim_key(pid, txt), "results": []})
                item["results"].append(c.get("slug") or it.stem)
    return sorted(seen.values(), key=lambda x: (x["library"], x["paper_id"], x["claim_key"]))
