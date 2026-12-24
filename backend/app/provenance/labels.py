"""Verification labels: how far each displayed item has been checked.

Every disagreement, limitation, open question and lead (the library's results), and every extracted finding (claim)
carries exactly one of four labels. Labels are assigned by code from records that already exist; nothing is inferred
and nothing is set by hand here.

  Machine-generated      Made by a language model or by code from papers. No check recorded. (the default)
  Machine-checked        A machine check is recorded for it in the data (see MACHINE_CHECKS below).
  Researcher-reviewed    A named person, not an AI, read it against the papers and recorded the outcome (none yet).
  Independently validated  Checked by someone outside the project, or by the retrospective time-split test (Phase 6).
                         Nothing has this label yet: Phase 6 has not been run and no outside review is recorded.

"Pending review" is a state, not a fifth label: a machine-only item that has been queued for a hand audit, with the date
it was queued (data/review/queue.json, written only by `queue` below). It keeps its label.

  python -m backend.app.provenance.labels                 # print counts
  python -m backend.app.provenance.labels write           # write labels.json beside each library's results
  python -m backend.app.provenance.labels queue --kind disagreement   # queue machine-only items for audit (dated today)

Deterministic; no API call. A label change reaches the provenance ledger (backend/app/provenance/ledger.py, which
records label, reason and date as part of an item's content) and the question record's history
(backend/app/api/questions.py).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from backend.app.config import REPO_ROOT

PUB = REPO_ROOT / "frontend" / "public" / "data"
DOMAINS = REPO_ROOT / "data" / "domains"
QUEUE = REPO_ROOT / "data" / "review" / "queue.json"

GENERATED, CHECKED, REVIEWED, VALIDATED = ("Machine-generated", "Machine-checked", "Researcher-reviewed",
                                           "Independently validated")
NAMES = (GENERATED, CHECKED, REVIEWED, VALIDATED)
DEFINITIONS = {
    GENERATED: "Made by a language model reading the papers, or by code from what it read. No check of it is recorded.",
    CHECKED: "A machine check is recorded for it: code compared it against other papers in the library, or an AI "
             "audited it against the papers' abstracts during the build. No person is recorded as having read it.",
    REVIEWED: "A named person, not an AI, read it against the source papers and recorded the outcome. An audit only "
              "counts when its record names a human auditor. No item has this label yet.",
    VALIDATED: "Checked by someone outside the project, or by the retrospective time-split test. "
               "No item has this label yet: that test has not been run.",
}
PENDING_NOTE = "Queued for a person to audit; not yet read by a person."

AUDITED = {"genuine", "artifact", "duplicate"}          # same set as the provenance ledger
KIND_OF = {"disagreement": "disagreement", "unaddressed_limitation": "limitation",
           "unfollowed_future_work": "open question", "method_transfer": "lead"}
KINDS = ("disagreement", "limitation", "open question", "lead", "finding")

# What counts as a recorded machine check, by kind of result. Only checks that exist as data are listed; a check that
# has not been run on anything (verifier v2, "is it still open beyond the library?", mocks only so far) is not here.
MACHINE_CHECKS = {
    "open question": "The two-stage matcher compared this future-work item with the closest later papers in the "
                     "library (up to four each time it ran) and found none that addressed it. Papers outside the "
                     "library are not checked.",
    "open question, AI-read": "Code picked the later papers in the library closest to this next step, and an AI (Claude, in "
                              "a build session, not a person) compared it with the closest finding of up to four of them. "
                              "None took it up. Papers outside the library are not checked.",
    "open question, none close": "Code compared the wording of this next step with the findings of every later paper in the "
                                 "library. None was close enough to be read as a pair, so no model or person has read one. "
                                 "Papers outside the library are not checked.",
}
AI_READER = "claude"         # detector_model prefix of a pair an AI read in a build session (fw_addressals.jsonl)


def label(name: str, why: str, since: str | None = None, pending_since: str | None = None) -> dict:
    out = {"name": name, "why": why}
    if since:
        out["since"] = since
    if pending_since:
        out["pending_since"] = pending_since
    return out


def default_label() -> dict:
    return label(GENERATED, DEFINITIONS[GENERATED])


def _read(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def load_queue(path: Path | None = None) -> dict[str, dict]:
    d = _read(path or QUEUE) or {}
    return d.get("items") or {}


class Context:
    """What one library's labels are made from."""

    def __init__(self, slug: str, domains: Path | None = None, queue: dict | None = None):
        dom = (domains or DOMAINS) / slug / "reasoning"
        a = _read(dom / "contradiction_audit.json") or {}
        self.audit_date = a.get("date")
        self.audit_basis = a.get("basis")
        # Researcher-reviewed needs a human auditor named in the audit record ({"auditor": {"kind": "human", "name": ...}}).
        # Every audit on disk so far was done by Claude in a build session (its notes and commits say so), or does not
        # say who did it: either way it is not a person's review.
        who = a.get("auditor") if isinstance(a.get("auditor"), dict) else {}
        self.audit_human = who.get("kind") == "human" and bool(str(who.get("name") or "").strip()) \
            and "claude" not in str(who.get("name")).lower()
        fw = _read(dom / "fw_checked.json")
        self.fw_checked = set(fw["ids"]) if fw else None       # None: no check recorded for this library
        ap = dom / "fw_addressals.jsonl"
        pairs = [json.loads(l) for l in ap.read_text().splitlines() if l.strip()] if ap.exists() else []
        self.fw_read = {r["future_work_id"] for r in pairs}
        self.fw_ai_read = {r["future_work_id"] for r in pairs
                           if str(r.get("detector_model") or "").startswith(AI_READER)}
        self.queue = queue if queue is not None else load_queue()
        self.slug = slug


READ_FROM = {"full text": "against passages from both papers' full text",
             "full text of one paper": "against passages from one paper's full text and the other's abstract"}


def result_id(slug: str, opp_slug: str) -> str:
    return f"result:{slug}/{opp_slug}"


def _verdict(card: dict) -> str | None:
    return card.get("verdict") or (card.get("consumer") or {}).get("verdict")


def result_label(ctx: Context, card: dict) -> dict:
    """The label of one library result (a published opportunity card or its summary)."""
    gap = card.get("gap_type")
    pend = (ctx.queue.get(result_id(ctx.slug, str(card.get("slug") or card.get("id") or ""))) or {}).get("queued")
    if gap == "disagreement" and _verdict(card) in AUDITED:
        if ctx.audit_human:
            why = (f"Reviewed by a named person on {ctx.audit_date}: {ctx.audit_basis}. Verdict: {_verdict(card)}. "
                   "Not an outside expert review.")
            return label(REVIEWED, why, since=ctx.audit_date)
        own = card.get("audit") if isinstance(card.get("audit"), dict) else {}
        when = own.get("rechecked") or own.get("date") or ctx.audit_date
        how = ("from the two claims and the papers' titles" if str(own.get("basis") or "").startswith("claims")
               else READ_FROM.get(own.get("checked_against"), "against the two papers' abstracts"))
        why = (f"Audited by AI during build{f' on {when}' if when else ''} (Claude, in a build "
               f"session, {how}). Verdict: {_verdict(card)}. No person is recorded as "
               "having reviewed it, so it is not Researcher-reviewed.")
        return label(CHECKED, why, since=when, pending_since=pend)
    if gap == "unfollowed_future_work" and ctx.fw_checked is not None:
        ids = [t.get("id") for t in card.get("evidence_trail") or [] if t.get("kind") == "future_work"]
        if not ids:                                       # the summary has no trail: the id is in the slug
            import re
            m = re.search(r"-orphan-openalex-(w\d+)-(f\d+)$", card.get("slug") or "")
            ids = [f"openalex:{m.group(1).upper()}:{m.group(2)}"] if m else []
        if any(i in ctx.fw_checked for i in ids):
            how = ("open question, AI-read" if any(i in ctx.fw_ai_read for i in ids)
                   else "open question" if any(i in ctx.fw_read for i in ids) else "open question, none close")
            return label(CHECKED, MACHINE_CHECKS[how], pending_since=pend)
    return label(GENERATED, DEFINITIONS[GENERATED], pending_since=pend)


def _libs(pub: Path) -> list[tuple[str, Path]]:
    libs = (_read(pub / "libraries.json") or {})["libraries"]
    return [(l["slug"], pub if l["snapshot_path"] == "/data" else pub / l["snapshot_path"].removeprefix("/data/"))
            for l in libs]


def library_labels(slug: str, d: Path, domains: Path | None = None, queue: dict | None = None) -> dict:
    """{items: {result slug: label}, counts: {kind: {label: n}}} for one library's current (listed) results."""
    ctx = Context(slug, domains, queue)
    items: dict[str, dict] = {}
    counts: dict[str, dict[str, int]] = {}
    for it in (_read(d / "opportunities.json") or {}).get("items", []):
        kind = KIND_OF.get(str(it.get("gap_type")))
        if not kind:
            continue
        card = _read(d / "opportunity" / f"{it['slug']}.json") or it
        if card.get("status_change"):
            continue                                       # retired: out of the lists and counts
        lab = result_label(ctx, {**card, "gap_type": it["gap_type"], "slug": it["slug"]})
        items[it["slug"]] = lab
        c = counts.setdefault(kind, {})
        c[lab["name"]] = c.get(lab["name"], 0) + 1
    return {"items": items, "counts": counts}


def claim_counts(d: Path) -> int:
    """How many extracted findings (claims) the library displays: all Machine-generated (extraction only)."""
    n = 0
    for f in sorted((d / "paper").glob("*.json")) if (d / "paper").exists() else []:
        n += len((_read(f) or {}).get("claims") or [])
    return n


def snapshot(pub: Path | None = None, domains: Path | None = None, queue: dict | None = None) -> dict[str, dict]:
    """slug -> library_labels(...) with the finding count added."""
    pub = pub or PUB
    out = {}
    for slug, d in _libs(pub):
        L = library_labels(slug, d, domains, queue)
        n = claim_counts(d)
        if n:
            L["counts"]["finding"] = {GENERATED: n}
        out[slug] = L
    return out


def current_for_ledger(pub: Path | None = None, domains: Path | None = None, queue: dict | None = None
                       ) -> dict[str, dict]:
    """result record id -> label, only for results that are not plain Machine-generated (so the ledger keeps
    its existing versions for everything that is)."""
    out = {}
    for slug, L in snapshot(pub, domains, queue).items():
        for opp_slug, lab in L["items"].items():
            if lab["name"] != GENERATED or lab.get("pending_since"):
                out[result_id(slug, opp_slug)] = lab
    return out


def write(pub: Path | None = None, domains: Path | None = None, queue: dict | None = None) -> dict:
    """labels.json beside each library's opportunities.json, and labels-summary.json (definitions and counts)."""
    pub = pub or PUB
    snap = snapshot(pub, domains, queue)
    for slug, d in _libs(pub):
        (d / "labels.json").write_text(json.dumps(snap[slug], ensure_ascii=False, sort_keys=True) + "\n")
    total: dict[str, dict[str, int]] = {}
    pending = 0
    for L in snap.values():
        for kind, c in L["counts"].items():
            for name, n in c.items():
                total.setdefault(kind, {})[name] = total.setdefault(kind, {}).get(name, 0) + n
        pending += sum(1 for x in L["items"].values() if x.get("pending_since"))
    # One small file the pages read to badge and filter results by slug (slugs are unique across libraries):
    # slug -> [label index into names, date the label was set or null, date queued for review or null]
    idx = {opp: [NAMES.index(x["name"]), x.get("since"), x.get("pending_since")]
           for L in snap.values() for opp, x in L["items"].items()}
    (pub / "labels-index.json").write_text(json.dumps({"names": list(NAMES), "definitions": [DEFINITIONS[n] for n in NAMES], "pending_note": PENDING_NOTE,
                    "items": dict(sorted(idx.items()))},
                                                       ensure_ascii=False, separators=(",", ":")) + "\n")
    (pub / "labels-summary.json").write_text(json.dumps(
        {"names": list(NAMES), "definitions": DEFINITIONS, "pending_note": PENDING_NOTE, "counts": total,
         "pending": pending, "validated": 0}, ensure_ascii=False, sort_keys=True, indent=1) + "\n")
    return {"libraries": len(snap), "counts": total, "pending": pending}


def queue_add(kind: str, pub: Path | None = None, domains: Path | None = None, today: str | None = None,
              path: Path | None = None) -> int:
    """Queue every machine-only result of one kind that is not queued yet, dated today. Returns how many."""
    pub, path = pub or PUB, path or QUEUE
    today = today or dt.date.today().isoformat()
    items = load_queue(path)
    added = 0
    for slug, L in snapshot(pub, domains, items).items():
        for opp_slug, lab in L["items"].items():
            gap_kind = None
            card = _read(dict(_libs(pub))[slug] / "opportunity" / f"{opp_slug}.json") or {}
            gap_kind = KIND_OF.get(str(card.get("gap_type")))
            rid = result_id(slug, opp_slug)
            if gap_kind == kind and lab["name"] in (GENERATED, CHECKED) and rid not in items:
                items[rid] = {"queued": today, "reason": f"not reviewed by a person: {kind}, queued for a person to audit"}
                added += 1
    if added:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"note": "Items queued for a hand audit (written by backend/app/provenance/labels.py "
                                            "queue; an item leaves the queue's effect once it is audited).",
                                    "items": dict(sorted(items.items()))}, indent=1, ensure_ascii=False) + "\n")
    return added


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verification labels")
    ap.add_argument("cmd", nargs="?", default="counts", choices=["counts", "write", "queue"])
    ap.add_argument("--kind", choices=[k for k in KINDS if k != "finding"])
    a = ap.parse_args(argv)
    if a.cmd == "write":
        print(json.dumps(write(), indent=1))
    elif a.cmd == "queue":
        if not a.kind:
            ap.error("queue needs --kind")
        print(f"queued {queue_add(a.kind)} {a.kind} item(s)")
    else:
        print(json.dumps({lib: L["counts"] for lib, L in snapshot().items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
