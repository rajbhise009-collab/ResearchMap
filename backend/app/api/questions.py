"""Question records, registry v1: a stable id and a page for every open
question, disagreement and limitation the site has listed, with a dated
history.

  python -m backend.app.api.questions              # update registry + history, write the snapshot
  python -m backend.app.api.questions --backfill   # one-off: rebuild history from git (dated by commit)

Stable id: "Q" + 7 base-32 characters of a hash of what the record is about
(an open question's future-work item; a disagreement's two papers and two
claims; a library's limitation category), so it never changes when results
are re-ranked or renamed. Ids are never reassigned or deleted.

History (data/questions/history.jsonl) is append-only, one dated event per
line, each linked to its papers: first listed, evidence added or changed,
audited (a disagreement's verdict, set by a person), status changed (from
the retirement registry), listed again, and corrections or retractions of
its papers (Crossref events, OpenAlex flags). The registry
(data/questions/registry.json) holds each record's last seen state, so a
later run appends only what changed.

Related questions are proposals only (shared papers; for open questions,
close future-work text by embedding). They are shown as "possibly related"
and never merge records. Deterministic; no LLM call.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from backend.app.config import REPO_ROOT

DIR = REPO_ROOT / "data" / "questions"
PUB = REPO_ROOT / "frontend" / "public" / "data"
DOMAINS = REPO_ROOT / "data" / "domains"
KINDS = {"unfollowed_future_work": "open question", "disagreement": "disagreement",
         "unaddressed_limitation": "limitation"}
RELATED_MIN_COSINE = 0.85
EVENT_ORDER = {"first listed": 0, "listed again": 1, "evidence added": 2, "evidence changed": 3, "audited": 4,
               "label": 5, "queued for review": 6, "status changed": 7, "no longer listed": 8}
RELATED_MAX = 4


def qid(anchor: str) -> str:
    return "Q" + base64.b32encode(hashlib.sha1(anchor.encode()).digest()).decode()[:7]


def _libs(pub: Path) -> list[tuple[str, str]]:
    libs = json.loads((pub / "libraries.json").read_text())["libraries"]
    return [(l["slug"], "" if l["snapshot_path"] == "/data" else l["snapshot_path"].removeprefix("/data/"))
            for l in libs]


def anchor_of(lib: str, card: dict) -> str | None:
    kind = card.get("gap_type")
    slug = card.get("slug") or ""
    if kind == "unfollowed_future_work":
        m = re.search(r"-orphan-openalex-(w\d+)-(f\d+)$", slug)
        return f"fw:openalex:{m.group(1).upper()}:{m.group(2)}" if m else None
    if kind == "disagreement":
        a, b = card.get("a_paper_id"), card.get("b_paper_id")
        if not (a and b):
            return None
        texts = hashlib.sha1(f"{card.get('a_text')}|{card.get('b_text')}".encode()).hexdigest()[:12]
        return f"dis:{lib}:{a}|{b}|{texts}"
    if kind == "unaddressed_limitation":
        m = re.search(r"-persist-(.+)$", slug)
        return f"lim:{lib}:{m.group(1)}" if m else None
    return None


def _full_title(consumer: dict) -> dict:
    """`title_full` (the whole title) only where the short one was cut."""
    f = consumer.get("headline_full")
    return {"title_full": f} if f and f != consumer.get("headline") else {}


TITLE_FIELDS = ("title", "title_full", "title_by", "paper_words")


def _written_title(consumer: dict) -> dict:
    """Who wrote the title and the sentence it was written from, where the title is not the paper's own words."""
    return {k: consumer[k] for k in ("title_by", "paper_words") if consumer.get(k)}


def _left(prev: dict, page: dict | None) -> dict:
    """The state of a record that left the lists: as it last was, with the written title its kept page shows."""
    if not (page or {}).get("title_by"):
        return {**prev, "listed": False}
    old = {k: v for k, v in prev.items() if k not in TITLE_FIELDS}
    return {**old, **{k: page[k] for k in TITLE_FIELDS if page.get(k)}, "listed": False}


def _papers(card: dict) -> list[str]:
    ids = set(card.get("supporting_paper_ids") or [])
    ids |= {x for x in (card.get("a_paper_id"), card.get("b_paper_id")) if x}
    ids |= {p.get("paper_id") for p in card.get("supporting_papers") or [] if isinstance(p, dict) and p.get("paper_id")}
    ids |= {t.get("paper_id") for t in card.get("evidence_trail") or [] if t.get("paper_id")}
    return sorted(i.rsplit(":", 1)[-1].upper() for i in ids if i)


def _verdict(card: dict) -> str | None:
    return card.get("verdict") or (card.get("consumer") or {}).get("verdict")


def snapshot_state(read) -> dict[str, dict]:
    """anchor -> state, from a snapshot. `read(relpath)` returns parsed JSON
    or None (the working tree, or a git commit)."""
    out: dict[str, dict] = {}
    libs = read("libraries.json")
    if not libs:
        return out
    for slug, sub in [(l["slug"], "" if l["snapshot_path"] == "/data" else l["snapshot_path"].removeprefix("/data/"))
                      for l in libs["libraries"]]:
        base = f"{sub}/" if sub else ""
        opps = read(f"{base}opportunities.json") or {}
        for it in opps.get("items", []):
            if it.get("gap_type") not in KINDS:
                continue
            card = read(f"{base}opportunity/{it['slug']}.json") or {**it}
            a = anchor_of(slug, {**card, "slug": it["slug"], "gap_type": it["gap_type"]})
            if not a:
                continue
            out[a] = {"library": slug, "kind": KINDS[it["gap_type"]], "slug": it["slug"],
                      "title": (card.get("consumer") or it.get("consumer") or {}).get("headline") or card.get("title"),
                      **_full_title(card.get("consumer") or it.get("consumer") or {}),
                      **_written_title(card.get("consumer") or it.get("consumer") or {}),
                      "papers": _papers(card), "verdict": _verdict(card) if it["gap_type"] == "disagreement" else None,
                      **_checked(card.get("audit"))}
    return out


def _checked(audit: dict | None) -> dict:
    """What the AI check was read against and why it ended as it did, when that is on record."""
    a = audit if isinstance(audit, dict) else {}
    if not a.get("checked_against"):
        return {}
    return {"checked_against": a["checked_against"], "check_reason": a.get("recheck_reason") or a.get("reason") or ""}


def _check_detail(cur: dict) -> str:
    read = {"full text": "both papers' full text", "full text of one paper": "one paper's full text and the other's abstract",
            "abstracts": "both abstracts"}.get(cur.get("checked_against"))
    return f"Audit verdict: {cur['verdict']}." + (f" Checked by AI against {read}: {cur['check_reason']}" if read else "")


def _working_reader(pub: Path):
    def read(rel: str):
        p = pub / rel
        return json.loads(p.read_text()) if p.exists() else None
    return read


# ---------------------------------------------------------------------------
# events
# ---------------------------------------------------------------------------

DEFAULT_LABEL = "Machine-generated"


def _label_event(prev: dict | None, cur: dict) -> list[dict]:
    """A label change, with the reason. A state with no label recorded counts as Machine-generated, so a first
    label that is the default says nothing."""
    before = (prev or {}).get("label") or DEFAULT_LABEL
    after = cur.get("label") or DEFAULT_LABEL
    out = []
    if before != after:
        why = cur.get("label_why") or ""
        out.append({"event": "label", "detail": f"Label: {before} → {after}. {why}".strip(), "paper_ids": cur["papers"]})
    if cur.get("pending_since") and cur.get("pending_since") != (prev or {}).get("pending_since"):
        out.append({"event": "queued for review", "detail": f"Queued for a person to audit on {cur['pending_since']}; "
                    "not yet read by a person.", "paper_ids": cur["papers"]})
    return out


def diff_events(date: str, prev: dict | None, cur: dict | None, *, source: str) -> list[dict]:
    """Events for one record between two states (None = not listed)."""
    ev = []
    if prev is None and cur is not None:
        ev.append({"event": "first listed", "detail": f"Listed in {cur['library']} as {cur['kind']}.",
                   "paper_ids": cur["papers"]})
        if cur.get("verdict") and cur["verdict"] != "unaudited":
            ev.append({"event": "audited", "detail": _check_detail(cur), "paper_ids": cur["papers"]})
        ev += _label_event(None, cur)
    elif prev is not None and cur is not None:
        if not prev.get("listed", True):
            ev.append({"event": "listed again", "detail": "Back in the library's results.", "paper_ids": cur["papers"]})
        added = sorted(set(cur["papers"]) - set(prev["papers"]))
        gone = sorted(set(prev["papers"]) - set(cur["papers"]))
        if added:
            ev.append({"event": "evidence added", "detail": f"{len(added)} more paper(s) now bear on it.",
                       "paper_ids": added})
        if gone:
            ev.append({"event": "evidence changed", "detail": f"{len(gone)} paper(s) no longer part of its evidence.",
                       "paper_ids": gone})
        if cur.get("verdict") not in (None, "unaudited") and (
                cur["verdict"] != prev.get("verdict") or cur.get("checked_against") != prev.get("checked_against")):
            ev.append({"event": "audited", "detail": _check_detail(cur), "paper_ids": cur["papers"]})
        ev += _label_event(prev, cur)
    elif prev is not None and prev.get("listed", True) and cur is None:
        ev.append({"event": "no longer listed", "detail": "Left the library's results.", "paper_ids": prev["papers"]})
    return [{"date": date, "source": source, **e} for e in ev]


def _commits(paths: list[str]) -> list[tuple[str, str]]:
    out = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "--first-parent", "--reverse", "--format=%H %cs",
                          "HEAD", "--", *paths], capture_output=True, text=True, check=True).stdout
    return [tuple(l.split()) for l in out.splitlines() if l.strip()]


class _GitReader:
    """Batch reader for many commit:path blobs (git cat-file --batch)."""

    def __init__(self):
        self.p = subprocess.Popen(["git", "-C", str(REPO_ROOT), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE)

    def read(self, rev: str, rel: str):
        assert self.p.stdin and self.p.stdout
        self.p.stdin.write(f"{rev}:frontend/public/data/{rel}\n".encode())
        self.p.stdin.flush()
        head = self.p.stdout.readline().split()
        if len(head) < 3 or head[1] == b"missing":
            return None
        body = self.p.stdout.read(int(head[2]))
        self.p.stdout.read(1)
        try:
            return json.loads(body)
        except ValueError:
            return None

    def close(self):
        self.p.kill()


def backfill() -> tuple[dict, list[dict]]:
    """History from git: each commit that changed a library's results, in
    order, dated by its commit date. Returns (last states, events)."""
    g = _GitReader()
    commits = _commits(["frontend/public/data/opportunities.json", "frontend/public/data/library"])
    states: dict[str, dict] = {}
    events: list[dict] = []
    try:
        for rev, date in commits:
            cur = snapshot_state(lambda rel, rev=rev: g.read(rev, rel))
            if not cur:
                continue
            for a in sorted(set(states) | set(cur)):
                prev, now = states.get(a), cur.get(a)
                if now is None and (prev is None or not prev.get("listed", True)):
                    continue
                for e in diff_events(date, prev, now, source=f"commit {rev[:7]}"):
                    events.append({"anchor": a, **e})
                if a in cur:
                    states[a] = {**cur[a], "listed": True}
                elif a in states:
                    states[a] = {**states[a], "listed": False}
    finally:
        g.close()
    return states, events


def _retired_events(anchors: dict[str, dict]) -> list[dict]:
    """Status changes from the retirement registry (dated, with the papers that caused them)."""
    out = []
    by_slug = {s["slug"]: a for a, s in anchors.items()}
    for slug, sub in _libs(PUB):
        p = DOMAINS / slug / "reasoning" / "retired.json"
        if not p.exists():
            continue
        for item, r in (json.loads(p.read_text()).get("results") or {}).items():
            a = by_slug.get(item)
            if a:
                out.append({"anchor": a, "date": r.get("date"), "source": "retirement registry",
                            "event": "status changed", "detail": f"{r.get('status')}: {r.get('reason')}",
                            "paper_ids": [w.upper() for w in r.get("cause_paper_ids") or []]})
    return out


def _paper_events(anchors: dict[str, dict]) -> list[dict]:
    """Corrections and retractions of a record's papers."""
    from backend.app.corpus import retractions
    try:
        from backend.app.corpus import corrections
        corr = corrections.load()
    except ImportError:            # the corrections monitor is not on this branch yet
        corr = []
    rec = retractions.load()
    out = []
    for a, s in anchors.items():
        ps = set(s["papers"])
        for e in corr:
            if (e.get("wid") or "").upper() in ps:
                out.append({"anchor": a, "date": e.get("notice_date") or e.get("first_seen"), "source": "Crossref",
                            "event": e["update_type"], "detail": f"{e['update_type'].capitalize()} published for "
                            f"{e['wid']} (notice {e.get('notice_doi')}).", "paper_ids": [e["wid"].upper()]})
        for w in sorted(ps & set(rec.get("retracted", {}))):
            out.append({"anchor": a, "date": rec.get("checked_on"), "source": "OpenAlex",
                        "event": "retraction flag", "detail": f"OpenAlex marks {w} as retracted.", "paper_ids": [w]})
    return out


# ---------------------------------------------------------------------------
# registry + snapshot
# ---------------------------------------------------------------------------

def _load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _ekey(e: dict) -> tuple:
    return (e["qid"], e["date"] or "", e["event"], e["detail"], tuple(e.get("paper_ids") or []))


def update(*, d: Path | None = None, today: str | None = None, backfill_from_git: bool = False) -> dict:
    d = d or DIR
    d.mkdir(parents=True, exist_ok=True)
    today = today or dt.date.today().isoformat()
    reg_p, hist_p = d / "registry.json", d / "history.jsonl"
    reg = json.loads(reg_p.read_text()) if reg_p.exists() else {"records": {}}
    hist = _load_jsonl(hist_p)
    cur = snapshot_state(_working_reader(PUB))
    from backend.app.provenance import labels as _labels
    _snap = _labels.snapshot(PUB)
    for _a, _s in cur.items():
        _lab = (_snap.get(_s["library"]) or {}).get("items", {}).get(_s["slug"])
        if _lab:
            _s.update({"label": _lab["name"], "label_why": _lab["why"],
                       **({"label_since": _lab["since"]} if _lab.get("since") else {}),
                       **({"pending_since": _lab["pending_since"]} if _lab.get("pending_since") else {})})
    # retired pages: still a record (their pages stay), state "not listed"
    retired = {}
    for slug, sub in _libs(PUB):
        od = PUB / sub / "opportunity" if sub else PUB / "opportunity"
        for f in sorted(od.glob("*.json")) if od.exists() else []:
            c = json.loads(f.read_text())
            if c.get("status_change") and c.get("gap_type") in KINDS:
                a = anchor_of(slug, {**c, "slug": f.stem})
                if a and a not in cur:
                    retired[a] = {"library": slug, "kind": KINDS[c["gap_type"]], "slug": f.stem,
                                  "title": (c.get("consumer") or {}).get("headline") or c.get("title"),
                                  **_full_title(c.get("consumer") or {}),
                                  **_written_title(c.get("consumer") or {}),
                                  "papers": _papers(c), "verdict": _verdict(c), "listed": False}
    new_events: list[dict] = []
    if backfill_from_git and not hist:
        states, evs = backfill()
        for a, s in states.items():
            reg["records"].setdefault(a, {"qid": qid(a), "first_seen": None})["state"] = s
        new_events += [{**{k: v for k, v in e.items() if k != "anchor"}, "qid": qid(e["anchor"])} for e in evs]
    for a in sorted(set(cur) | set(retired) | set(reg["records"])):
        r = reg["records"].setdefault(a, {"qid": qid(a), "first_seen": None})
        prev = r.get("state")
        now = cur.get(a)
        if prev is None and now is None:
            r["state"] = retired.get(a)
            continue
        for e in diff_events(today, prev, now, source="weekly update"):
            new_events.append({"qid": r["qid"], **e})
        r["state"] = {**now, "listed": True} if now else (_left(prev, retired.get(a)) if prev else retired.get(a))
    anchors = {a: r["state"] for a, r in reg["records"].items() if r.get("state")}
    extra = [{**{k: v for k, v in e.items() if k != "anchor"}, "qid": qid(e["anchor"])}
             for e in _retired_events(anchors) + _paper_events(anchors)]
    seen = {_ekey(e) for e in hist}
    appended = []
    for e in sorted(new_events + extra, key=lambda e: (e["date"] or "", e["qid"], e["event"])):
        k = _ekey(e)
        if k not in seen:
            seen.add(k)
            appended.append(e)
    if appended:
        with hist_p.open("a") as fh:
            for e in appended:
                fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    hist = hist + appended
    for a, r in reg["records"].items():
        dates = [e["date"] for e in hist if e["qid"] == r["qid"] and e["event"] == "first listed" and e["date"]]
        r["first_seen"] = min(dates) if dates else r.get("first_seen") or today
    reg_p.write_text(json.dumps({"note": "Question records v1 (backend/app/api/questions.py). Ids are never "
                                         "reassigned or deleted.", "records": dict(sorted(reg["records"].items()))},
                                indent=1, ensure_ascii=False) + "\n")
    write_snapshot(reg, hist)
    prov = write_provenance(reg)
    return {"records": len(reg["records"]), "appended_events": len(appended), "events": len(hist),
            "provenance_files": prov}


def _related(reg: dict) -> dict[str, list[dict]]:
    """Proposals only: records sharing a paper; open questions with close text."""
    recs = {r["qid"]: r for r in reg["records"].values() if r.get("state")}
    by_paper: dict[str, set] = {}
    for q, r in recs.items():
        for w in r["state"]["papers"]:
            by_paper.setdefault(w, set()).add(q)
    out: dict[str, list[dict]] = {q: [] for q in recs}
    for q, r in recs.items():
        shared: dict[str, list] = {}
        for w in r["state"]["papers"]:
            for o in by_paper[w] - {q}:
                shared.setdefault(o, []).append(w)
        for o, ws in sorted(shared.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:RELATED_MAX]:
            out[q].append({"qid": o, "why": f"shares paper{'s' if len(ws) > 1 else ''} {', '.join(sorted(ws))}"})
    # open questions: future-work embeddings, cosine >= RELATED_MIN_COSINE (same library)
    for slug, _sub in _libs(PUB):
        p = DOMAINS / slug / "reasoning" / "fw_embeddings.json"
        if not p.exists():
            continue
        emb = {k.split("|")[0]: np.asarray(v, dtype=float) for k, v in json.loads(p.read_text()).items()}
        oq = [(r["qid"], a.removeprefix("fw:")) for a, r in reg["records"].items()
              if a.startswith("fw:") and r.get("state") and r["state"]["library"] == slug and a.removeprefix("fw:") in emb]
        for i, (q1, f1) in enumerate(oq):
            v1 = emb[f1] / max(np.linalg.norm(emb[f1]), 1e-12)
            cands = []
            for q2, f2 in oq:
                if q2 == q1:
                    continue
                v2 = emb[f2] / max(np.linalg.norm(emb[f2]), 1e-12)
                c = float(v1 @ v2)
                if c >= RELATED_MIN_COSINE:
                    cands.append((c, q2))
            have = {x["qid"] for x in out[q1]}
            for c, q2 in sorted(cands, reverse=True)[:RELATED_MAX]:
                if q2 not in have:
                    out[q1].append({"qid": q2, "why": "similar wording of the open question"})
    return out


def _label_doc(s: dict) -> dict:
    """The record's label as shown: name, why, and the dates that are recorded (never made up)."""
    from backend.app.provenance import labels as _labels
    return {"name": s.get("label") or DEFAULT_LABEL, "why": s.get("label_why") or _labels.DEFINITIONS[DEFAULT_LABEL],
            **({"since": s["label_since"]} if s.get("label_since") else {}),
            **({"pending_since": s["pending_since"]} if s.get("pending_since") else {})}


def write_snapshot(reg: dict, hist: list[dict]) -> None:
    qd = PUB / "questions"
    qd.mkdir(parents=True, exist_ok=True)
    rel = _related(reg)
    index = []
    for a, r in sorted(reg["records"].items(), key=lambda kv: kv[1]["qid"]):
        s = r.get("state")
        if not s:
            continue
        events = sorted((e for e in hist if e["qid"] == r["qid"]),
                        key=lambda e: (e["date"] or "", EVENT_ORDER.get(e["event"], 9), e["event"]))
        status = "listed" if s.get("listed", True) else "no longer listed"
        sub = dict(_libs(PUB)).get(s["library"])
        page = (PUB / sub / "opportunity" if sub else PUB / "opportunity") / f"{s['slug']}.json" \
            if sub is not None else None
        # results that left before pages were kept (2026-12-07) have no page; the record stands in
        has_page = bool(page and page.exists())
        doc = {"qid": r["qid"], "kind": s["kind"], "library": s["library"], "title": s["title"],
               **{k: s[k] for k in ("title_full", "title_by", "paper_words", "checked_against") if s.get(k)},
               "result_slug": s["slug"], "result_path": f"/gap/{s['slug']}/" if has_page else None,
               "status": status,
               "verdict": s.get("verdict"), "first_seen": r.get("first_seen"), "paper_ids": s["papers"],
               "label": _label_doc(s),
               "history": [{k: e[k] for k in ("date", "event", "detail", "paper_ids", "source") if k in e}
                           for e in events],
               "related_proposals": rel.get(r["qid"], []),
               "related_note": "Possibly related, proposed by code from shared papers or similar wording. "
                               "Records are never merged automatically."}
        (qd / f"{r['qid']}.json").write_text(json.dumps(doc, ensure_ascii=False))
        index.append({k: doc[k] for k in ("qid", "kind", "library", "title", "title_full", "title_by", "status", "verdict",
                                          "first_seen", "result_path") if k in doc}
                     | {"events": len(events), "label": doc["label"]["name"]})
    (qd / "index.json").write_text(json.dumps({"note": "Question records v1", "items": index}, ensure_ascii=False))
    # by result slug, so a result page can link to its record
    (qd / "by-result.json").write_text(json.dumps({d["result_path"]: d["qid"] for d in index if d["result_path"]},
                                                  ensure_ascii=False))


def write_provenance(reg: dict) -> int:
    """Per record, the provenance ledger's latest version for its result and
    for the claims on its evidence trail (data/provenance/ledger.jsonl, when
    present), for the record page's "How we know" panel."""
    led = REPO_ROOT / "data" / "provenance" / "ledger.jsonl"
    if not led.exists():
        return 0
    latest: dict[str, dict] = {}
    for line in led.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if r["id"] not in latest or r["version"] > latest[r["id"]]["version"]:
                latest[r["id"]] = r
    keep = ("id", "version", "made_by", "paper_id", "doi", "input_source", "model", "prompt_version",
            "extracted_at", "audit", "audit_verdict", "source_sentence", "recorded_at")
    out_dir = PUB / "questions" / "provenance"
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for r in reg["records"].values():
        s = r.get("state")
        if not s:
            continue
        res = latest.get(f"result:{s['library']}/{s['slug']}")
        items = [res] if res else []
        claims = (res or {}).get("claim_ids") or []
        items += [latest[f"claim:{c}"] for c in claims if f"claim:{c}" in latest]
        (out_dir / f"{r['qid']}.json").write_text(json.dumps(
            {"items": [{k: it.get(k) for k in keep if it.get(k) is not None} for it in items]}, ensure_ascii=False))
        n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Question records v1")
    ap.add_argument("--backfill", action="store_true", help="first run only: build history from git")
    a = ap.parse_args(argv)
    print(json.dumps(update(backfill_from_git=a.backfill)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
