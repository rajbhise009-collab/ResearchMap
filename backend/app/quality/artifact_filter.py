"""Deterministic pre-sort of flagged disagreements before a person audits them (no language model, no score).

Each rule is a reason that past hand audits gave for setting a pair aside (contradiction_audit.json). A match is a
hint for the audit order only: it is never a verdict, is never written to contradiction_audit.json, and every flag,
filtered or not, stays in the audit queue as Pending review.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

NULL = re.compile(r"\b(?:no|not|none|null|neither|nor|never|without|unlikely|fail(?:s|ed)?|little|cannot|lack(?:s|ed)?|"
                  r"non-?significant|insignificant|unrelated|absence|absent|weak|negligible|limited|contrary|rather than|"
                  r"disappear\w*|only|near[- ]zero|mixed|inconsistent|inconclusive|independent(?:ly)? of)\b|n't\b", re.I)
UP = re.compile(r"\b(?:increas\w*|higher|greater|more|elevat\w*|rais\w*|rise\w*|positive\w*|improv\w*|benefi\w*|protect\w*|"
                r"enhanc\w*|better|effective\w*|strong\w*|larger?|gains?)\b", re.I)
DOWN = re.compile(r"\b(?:decreas\w*|lower\w*|less|reduc\w*|declin\w*|negative\w*|inverse\w*|impair\w*|harm\w*|worse\w*|"
                  r"detriment\w*|ineffective\w*|small\w*|adverse\w*|undermin\w*|poor\w*|drop\w*|loss\w*|deplet\w*)\b", re.I)
CURVED = re.compile(r"\b(?:non-?linear\w*|curvilinear|[ju]-shaped|threshold|plateau\w*)", re.I)
STRAIGHT = re.compile(r"\b(?:linear\w*|monotonic\w*|dose-dependent)\b", re.I)
SAYS_COMPATIBLE = re.compile(r"both (?:can|could|may|might) (?:be|hold)|not (?:necessarily|directly) contradict|"
                             r"different (?:populations?|outcomes?|measures?|exposures?|constructs?|samples?)|"
                             r"do(?:es)? not (?:directly )?contradict", re.I)


def reasons(a_text: str, b_text: str, explanation: str = "") -> list[str]:
    """Reasons to expect an artifact; empty when none applies."""
    out = []
    if SAYS_COMPATIBLE.search(explanation or ""):
        out.append("the checker's own note says the two claims differ in population, measure or outcome")
    has_null = bool(NULL.search(a_text) or NULL.search(b_text))
    opposed = bool((UP.search(a_text) and DOWN.search(b_text)) or (DOWN.search(a_text) and UP.search(b_text)))
    shapes = bool((CURVED.search(a_text) and STRAIGHT.search(b_text)) or (STRAIGHT.search(a_text) and CURVED.search(b_text)))
    if not has_null and not opposed and not shapes:
        out.append("no null result and no opposite directions in the two claims (may differ in size or detail only)")
    return out


def annotate(items: Iterable[dict]) -> list[dict]:
    """items: flagged pairs, best first. Adds "filter": [reasons]. A second pair between the same two papers is
    marked a likely duplicate (past audits count a paper pair once)."""
    seen: set[tuple[str, str]] = set()
    out = []
    for it in items:
        rs = reasons(it["a_text"], it["b_text"], it.get("explanation", ""))
        key = tuple(sorted((it["a_paper_id"], it["b_paper_id"])))
        if key in seen:
            rs.append("same two papers as a pair higher in the queue (counted once)")
        elif not rs:
            seen.add(key)
        out.append({**it, "filter": rs})
    return out
