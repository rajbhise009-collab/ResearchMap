"""Scoring for amendment 1 of docs/haiku-ab-preregistration.md (items 2, 3, 6).

  .venv/bin/python tools/qa/haiku_ab_amend1.py      # free: reads the collected A/B results

Inputs (written by tools/qa/haiku_ab.py --pay): data/qa/haiku/ab_plan.json and
data/qa/haiku/ab_results.jsonl. Outputs:
  data/qa/haiku/amend1_scores.json        every amended metric and bar (met / not met)
  docs/runs/haiku-ab-disagreements.md     20 Haiku-vs-Gemini disagreements (item 2)
  docs/runs/haiku-ab-blind-rating.md      40 blind items, model hidden (item 6c)
  data/qa/haiku/blind_key.json            the answer key (not to be opened before ratings)

Prints only file names and item counts: no metric, no verdict (the verdict
waits for the owner's blind ratings; amendment 1, item 7).
No API calls. Pure code; every function takes its inputs as arguments so the
tests run on synthetic data.
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

OUT = REPO / "data" / "qa" / "haiku"
SEED = 20261220
NOTE_QUOTE = "the quoted sentence was not found in the paper text"
LIST_FIELDS = ("claims", "limitations", "future_work", "methodologies")

# amendment 1, item 6a: "not reported" cue patterns (fixed in the amendment)
NR_CUES = {
    "population": r"participants|subjects|sample of|adults|children|students|patients",
    "sample_size": r"\bn\s*=\s*\d|\d+\s+(participants|subjects|students|adults|children|patients)",
    "design": r"random|experiment|cohort|cross-sectional|meta-analy|longitudinal|survey|trial",
    "follow_up": r"follow-up|followed up|weeks later|months later|years later",
    "exposure_or_intervention": r"condition|manipulat|intervention|exposed|treatment|task",
    "outcome_definition": r"outcome|dependent variable|measured|performance on",
    "measurement": r"scale|questionnaire|measured (with|using|by)|inventory|task",
    "datasets": r"dataset|data set|database|panel|registry",
    "result_direction": r"significant|no effect|did not|increase|decrease|reduc|improv",
    "data_availability": r"data (are|is) available|osf\.io|open data|available (on|upon) request|repository",
    "code_availability": r"code (is|are) available|github|software is available|scripts",
    "preregistration": r"pre-?regist|registered report|clinicaltrials\.gov|aspredicted",
}
_NUM = re.compile(r"\d+(?:\.\d+)?")
_TOK = re.compile(r"[a-z0-9]+")


# ------------------------------------------------------------------ helpers

def _toks(s) -> set:
    return set(_TOK.findall(str(s or "").lower()))


def jaccard(a, b) -> float:
    x, y = _toks(a), _toks(b)
    return len(x & y) / len(x | y) if x | y else 1.0


def greedy_match(xs: list[str], ys: list[str], thr: float = 0.5) -> list[tuple[int, int]]:
    pairs = sorted(((jaccard(x, y), i, j) for i, x in enumerate(xs) for j, y in enumerate(ys)), reverse=True)
    ui, uj, out = set(), set(), []
    for s, i, j in pairs:
        if s < thr:
            break
        if i in ui or j in uj:
            continue
        ui.add(i)
        uj.add(j)
        out.append((i, j))
    return out


def item_text(field: str, it: dict) -> str:
    return f"{it.get('name', '')} {it.get('description', '')}" if field == "methodologies" else it.get("text", "")


def _rate(n: int, d: int):
    return n / d if d else None


def _json_or_none(t):
    from backend.app.studydesign.extract import _json
    try:
        d = _json(t) if t else None
    except (json.JSONDecodeError, ValueError):
        return None
    return d if isinstance(d, dict) else None


# ------------------------------------------------------------------ set A: Haiku extraction per paper

def haiku_extraction(rs: list[dict], raw: dict[str, str]) -> dict | None:
    """The paper's Haiku extraction exactly as the original scorer builds it:
    every chunk parsed and paper_id-checked, merged, validated, compound-split.
    None if any chunk is missing or invalid."""
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction.parse import enforce_compound_splitting
    from backend.app.models import PaperExtraction
    pid = rs[0]["paper_id"]
    parts = []
    for r in sorted(rs, key=lambda r: (r.get("chunk") or [0])[0]):
        try:
            d = json.loads(raw.get(r["key"]) or "")
        except json.JSONDecodeError:
            return None
        if not isinstance(d, dict) or d.get("paper_id") != pid:
            return None
        parts.append(d)
    merged = A.merge_extractions(parts) if len(parts) > 1 else parts[0]
    merged["extractor"], merged["extracted_at"] = A.cache_model_id(), "2026-12-19T00:00:00+00:00"
    try:
        return enforce_compound_splitting(PaperExtraction.model_validate(merged)).model_dump(mode="json")
    except Exception:
        return None


def gemini_extraction(r: dict, repo: Path) -> dict:
    g = json.loads((repo / r["gemini_file"]).read_text())
    return g.get("extraction", g)


def by_paper(plan: dict, set_name: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in plan["reqs"]:
        if r["set"] == set_name:
            out.setdefault(r["paper_id"], []).append(r)
    return out


# ------------------------------------------------------------------ set B: per-field views for both arms

def haiku_fields(r: dict, raw_text: str | None) -> dict | None:
    """Haiku's raw answer per field (before code nulls anything), plus the
    validated result. None if the answer is not a JSON object."""
    from backend.app.extraction import anthropic_client as A
    from backend.app.studydesign import extract as SD
    d = _json_or_none(raw_text)
    if d is None:
        return None
    val = SD.validate(raw_text or "", paper_id=r["paper_id"], text=r["text"], source=r["src"], model=A.cache_model_id())
    out = {}
    for f in SD.FIELDS:
        item = d.get(f) if isinstance(d.get(f), dict) else {}
        v, s = item.get("value", SD.NOT_REPORTED), str(item.get("source_sentence") or SD.NOT_REPORTED)
        attempted = not (v in (None, "", SD.NOT_REPORTED, []) or s == SD.NOT_REPORTED)
        fv = val.fields[f]
        out[f] = {"attempted": attempted, "value": v if attempted else None, "sentence": s if attempted else None,
                  "reported": fv.status == "reported", "note": fv.note,
                  "final_value": fv.value if fv.status == "reported" else None}
    return out


def gemini_fields(r: dict, repo: Path) -> dict:
    from backend.app.studydesign import extract as SD
    g = json.loads((repo / r["gemini_file"]).read_text())["fields"]
    out = {}
    for f in SD.FIELDS:
        x = g.get(f, {})
        rep = x.get("status") == "reported"
        out[f] = {"attempted": rep or bool(x.get("note")), "value": x.get("value") if rep else None,
                  "sentence": x.get("source_sentence") if rep else None, "reported": rep, "note": x.get("note"),
                  "final_value": x.get("value") if rep else None}
    return out


def det_checks(field: str, fv: dict, text: str) -> dict:
    """Amendment 1, item 6a, for one field of one paper. Returns which checks
    failed. Gemini's stored rejections are read from its notes (its raw value
    and quote were not kept)."""
    from backend.app.studydesign import extract as SD
    fails = {"quote": False, "numbers": False, "value": False, "nr_flag": False}
    if not fv["attempted"]:
        fails["nr_flag"] = bool(re.search(NR_CUES[field], text or "", re.I))
        return fails
    if fv["value"] is None:                 # Gemini: rejected by code, only the note survives
        note = fv.get("note") or ""
        fails["quote" if note == NOTE_QUOTE else "value"] = True
        return fails
    v, s = fv["value"], fv["sentence"] or ""
    fails["quote"] = not SD._quoted(s, text or "")
    vs = json.dumps(v) if isinstance(v, (list, dict)) else str(v)
    sent_nums = set(_NUM.findall(s))
    fails["numbers"] = any(n not in sent_nums for n in _NUM.findall(vs))
    if field == "design":
        fails["value"] = str(v).lower() not in SD.DESIGNS
    elif field == "result_direction":
        fails["value"] = str(v).lower() not in SD.DIRECTIONS
    elif field == "sample_size":
        ok = (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, str) and v.isdigit())
        fails["value"] = not ok or int(v) <= 0
    elif field == "datasets":
        fails["value"] = not (isinstance(v, list) and all(isinstance(x, str) for x in v))
    return fails


# ------------------------------------------------------------------ item 2

def item2(plan: dict, raw: dict, repo: Path) -> dict:
    from backend.app.studydesign import extract as SD
    per_field_a = {f: [] for f in LIST_FIELDS}
    a_unmatched = []
    for pid, rs in sorted(by_paper(plan, "A").items()):
        h = haiku_extraction(rs, raw)
        g = gemini_extraction(rs[0], repo)
        for f in LIST_FIELDS:
            hx = [item_text(f, i) for i in (h or {}).get(f) or []]
            gx = [item_text(f, i) for i in g.get(f) or []]
            m = greedy_match(hx, gx)
            per_field_a[f].append(1.0 if not hx and not gx else 2 * len(m) / (len(hx) + len(gx)))
            mh, mg = {i for i, _ in m}, {j for _, j in m}
            for i, t in enumerate(hx):
                if i not in mh:
                    a_unmatched.append({"paper_id": pid, "field": f, "haiku": t,
                                        "gemini": "(no Gemini item matched)"})
            for j, t in enumerate(gx):
                if j not in mg:
                    a_unmatched.append({"paper_id": pid, "field": f, "haiku": "(no Haiku item matched)", "gemini": t})
    status = {f: [] for f in SD.FIELDS}
    value = {f: [] for f in SD.FIELDS}
    b_dis = []
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        hf = haiku_fields(r, raw.get(r["key"]))
        gf = gemini_fields(r, repo)
        for f in SD.FIELDS:
            h = (hf or {}).get(f) or {"reported": False, "final_value": None, "sentence": None}
            g = gf[f]
            same_status = h["reported"] == g["reported"]
            status[f].append(same_status)
            same_value = None
            if h["reported"] and g["reported"]:
                hv, gv = str(h["final_value"]), str(g["final_value"])
                same_value = (hv.lower() == gv.lower() if f in ("design", "result_direction", "sample_size")
                              else jaccard(hv, gv) >= 0.5)
                value[f].append(same_value)
            if not same_status or same_value is False:
                b_dis.append({"paper_id": r["paper_id"], "field": f,
                              "haiku": h["final_value"] if h["reported"] else "not reported",
                              "haiku_sentence": h.get("sentence") if h["reported"] else None,
                              "gemini": g["final_value"] if g["reported"] else "not reported",
                              "gemini_sentence": g["sentence"] if g["reported"] else None})
    fields = {}
    for f, xs in per_field_a.items():
        fields[f"A.{f}"] = sum(xs) / len(xs) if xs else None
    for f in SD.FIELDS:
        fields[f"B.{f}.status"] = sum(status[f]) / len(status[f]) if status[f] else None
        fields[f"B.{f}.value"] = sum(value[f]) / len(value[f]) if value[f] else None   # None = n/a
    scored = {k: v for k, v in fields.items() if v is not None}
    met = all(v >= 0.80 for v in scored.values())
    rng = random.Random(SEED)
    pick = rng.sample(b_dis, min(20, len(b_dis)))
    if len(pick) < 20:
        pick += rng.sample(a_unmatched, min(20 - len(pick), len(a_unmatched)))
    return {"per_field": fields, "n_value_pairs": {f: len(value[f]) for f in SD.FIELDS},
            "bar": "every scored field >= 0.80", "met": met, "disagreements": pick,
            "n_disagreements_total": {"B": len(b_dis), "A_unmatched_items": len(a_unmatched)}}


# ------------------------------------------------------------------ item 3

def correct_verdict(audit: str, rel: str | None) -> bool:
    if rel is None:
        return False
    return (rel == "contradicts") if audit in ("genuine", "duplicate") else (rel != "contradicts")


def item3(plan: dict, raw: dict) -> dict:
    from backend.app.relationships.contradiction import parse_verdict
    t = {"haiku": {"correct": 0, "genuine_missed": 0, "invalid": 0},
         "gemini": {"correct": 0, "genuine_missed": 0, "invalid": 0}}
    by_audit = {a: {"haiku": 0, "gemini": 0, "n": 0} for a in ("genuine", "artifact", "duplicate")}
    n = 0
    for r in (r for r in plan["reqs"] if r["set"] == "C"):
        n += 1
        v = parse_verdict(raw.get(r["key"]) or "")
        h_rel = v.relationship if v else None
        if v is None:
            t["haiku"]["invalid"] += 1
        by_audit[r["audit"]]["n"] += 1
        for who, rel in (("haiku", h_rel), ("gemini", r["gemini"])):
            ok = correct_verdict(r["audit"], rel)
            t[who]["correct"] += ok
            by_audit[r["audit"]][who] += ok
            if r["audit"] == "genuine" and not ok:
                t[who]["genuine_missed"] += 1
    met = (t["haiku"]["correct"] >= t["gemini"]["correct"]
           and t["haiku"]["genuine_missed"] <= t["gemini"]["genuine_missed"])
    return {"pairs": n, "tally": t, "by_audit": by_audit,
            "bar": "haiku correct >= gemini correct AND haiku genuine missed <= gemini", "met": met}


# ------------------------------------------------------------------ item 6a

def item6a(plan: dict, raw: dict, repo: Path) -> dict:
    from backend.app.studydesign import extract as SD
    agg = {who: {f: {"errors": 0, "items": 0, "quote": 0, "numbers": 0, "value": 0, "nr_flag": 0,
                     "attempted": 0, "not_reported": 0, "invalid_output": 0} for f in SD.FIELDS}
           for who in ("haiku", "gemini")}
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        hf = haiku_fields(r, raw.get(r["key"]))
        gf = gemini_fields(r, repo)
        for who, fs in (("haiku", hf), ("gemini", gf)):
            for f in SD.FIELDS:
                a = agg[who][f]
                a["items"] += 1
                if fs is None:                      # invalid output counts as an error on every field
                    a["errors"] += 1
                    a["invalid_output"] += 1
                    continue
                fv = fs[f]
                a["attempted" if fv["attempted"] else "not_reported"] += 1
                fails = det_checks(f, fv, r["text"])
                for k, bad in fails.items():
                    a[k] += bad
                a["errors"] += any(fails.values())
    # set A: numbers in claims must appear in the paper's input text
    claims = {who: {"errors": 0, "items": 0, "invalid_output": 0} for who in ("haiku", "gemini")}
    for pid, rs in by_paper(plan, "A").items():
        src = "\n".join(r["prompt"] for r in rs)
        year = re.search(r"\b(19|20)\d\d\b", src)
        year = year.group(0) if year else ""
        src_nums = set(_NUM.findall(src))
        h = haiku_extraction(rs, raw)
        for who, ext in (("haiku", h), ("gemini", gemini_extraction(rs[0], repo))):
            if ext is None:
                claims[who]["invalid_output"] += 1
                continue
            for c in ext.get("claims") or []:
                nums = [x for x in _NUM.findall(c.get("text", "")) if x != year]
                if not nums:
                    continue
                claims[who]["items"] += 1
                claims[who]["errors"] += any(x not in src_nums for x in nums)
    rates = {}
    for f in SD.FIELDS:
        rates[f"B.{f}"] = {w: _rate(agg[w][f]["errors"], agg[w][f]["items"]) for w in ("haiku", "gemini")}
    rates["A.claims_numbers"] = {w: _rate(claims[w]["errors"], claims[w]["items"]) for w in ("haiku", "gemini")}
    per_field_met = {k: (v["haiku"] is not None and v["gemini"] is not None and v["haiku"] <= v["gemini"])
                     for k, v in rates.items()}
    return {"rates": rates, "detail": agg, "claims": claims, "per_field_met": per_field_met,
            "effect_size_consistency": "not applicable: this run produced no effect-size outputs",
            "bar": "on every field, haiku error rate <= gemini error rate", "met": all(per_field_met.values())}


# ------------------------------------------------------------------ item 6b

def scope_label(ext: dict) -> str:
    scopes = {lim.get("source_scope") for lim in ext.get("limitations") or []}
    if not scopes:
        return "none"
    own, prior = "this_work" in scopes, "prior_work" in scopes
    return "both" if own and prior else "own" if own else "prior" if prior else "none"


def item6b(plan: dict, raw: dict, repo: Path, labels_csv: Path) -> dict:
    if not labels_csv.exists():
        return {"available": False, "reason": f"{labels_csv} not found"}
    rows = list(csv.DictReader(labels_csv.open()))
    papers = by_paper(plan, "A")
    by_wid = {pid.split(":")[-1]: rs for pid, rs in papers.items()}
    res = {w: {"scope": [0, 0], "has_limitation": [0, 0], "has_future_work": [0, 0], "invalid": 0}
           for w in ("haiku", "gemini")}
    n = 0
    for row in rows:
        wid = row["openalex_id"].rsplit("/", 1)[-1]
        rs = by_wid.get(wid)
        if not rs:
            continue
        n += 1
        for who, ext in (("haiku", haiku_extraction(rs, raw)), ("gemini", gemini_extraction(rs[0], repo))):
            if ext is None:
                res[who]["invalid"] += 1
                ext = {}
            gold_scope = (row.get("limitation_scope") or "").strip()
            if gold_scope in ("prior", "own", "both", "none"):
                res[who]["scope"][1] += 1
                res[who]["scope"][0] += scope_label(ext) == gold_scope if ext else False
            for col, f in (("has_limitation", "limitations"), ("has_future_work", "future_work")):
                gold = (row.get(col) or "").strip().lower()
                # has_future_work is labelled none / implied / explicit: implied or explicit counts as yes
                gold = {"explicit": "yes", "implied": "yes", "none": "no"}.get(gold, gold)
                if gold in ("yes", "no"):
                    res[who][col][1] += 1
                    res[who][col][0] += ((gold == "yes") == bool(ext.get(f))) if ext else False
    acc = {w: {k: _rate(*v) for k, v in d.items() if k != "invalid"} | {"invalid": d["invalid"]} for w, d in res.items()}
    return {"available": True, "papers_in_set_a": n, "counts": res, "accuracy": acc,
            "earlier_gemini_scope_agreement": "73% (22/30), PROGRESS.md:2861, different subset",
            "on_domain": "not scorable: extraction outputs no domain judgement", "bar": "reported only"}


# ------------------------------------------------------------------ item 6c

def blind_items(plan: dict, raw: dict, repo: Path, per_model: int = 20) -> tuple[list[dict], list[dict]]:
    """40 reported set-B fields (20 per model), stratified round-robin across
    the 12 fields, shuffled; returns (sheet rows without model, key rows)."""
    from backend.app.studydesign import extract as SD
    titles = {}
    pools = {w: {f: [] for f in SD.FIELDS} for w in ("haiku", "gemini")}
    for r in (r for r in plan["reqs"] if r["set"] == "B"):
        m = re.search(r"Paper title:\s*(.+)", r["prompt"])
        titles[r["paper_id"]] = m.group(1).strip() if m else r["paper_id"]
        hf = haiku_fields(r, raw.get(r["key"])) or {}
        gf = gemini_fields(r, repo)
        for who, fs in (("haiku", hf), ("gemini", gf)):
            for f, fv in fs.items():
                if fv["reported"]:
                    pools[who][f].append({"paper_id": r["paper_id"], "field": f, "value": fv["final_value"],
                                          "sentence": fv["sentence"]})
    rng = random.Random(SEED)
    chosen = []
    for who in ("haiku", "gemini"):
        pool = {f: sorted(v, key=lambda x: (x["paper_id"], x["field"])) for f, v in pools[who].items()}
        for v in pool.values():
            rng.shuffle(v)
        got = []
        while len(got) < per_model and any(pool.values()):
            for f in SD.FIELDS:
                if pool[f] and len(got) < per_model:
                    got.append({**pool[f].pop(), "model": who})
        chosen += got
    for who in ("haiku", "gemini"):
        n = sum(c["model"] == who for c in chosen)
        if n < per_model:
            raise ValueError(f"blind sheet refused: only {n} reported items for one model (need {per_model} per model)")
    rng.shuffle(chosen)
    sheet, key = [], []
    for i, it in enumerate(chosen, 1):
        sheet.append({"n": i, "paper_id": it["paper_id"], "title": titles.get(it["paper_id"], ""),
                      "field": it["field"], "value": it["value"], "sentence": it["sentence"]})
        key.append({"n": i, "model": it["model"], "paper_id": it["paper_id"], "field": it["field"]})
    return sheet, key


def _cell(x) -> str:
    s = json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else str(x if x is not None else "")
    return s.replace("|", "\\|").replace("\n", " ")


def write_blind(sheet: list[dict], key: list[dict], md: Path, key_path: Path) -> None:
    L = ["# A/B test — blind rating sheet (amendment 1, item 6c)", "",
         "40 extracted study-design fields, 20 from each model, model hidden and order shuffled. For each row, check the "
         "value against its source sentence (and the paper, if needed) and put an x in one column: **correct** "
         "(right and complete), **partly** (right but incomplete or imprecise), **wrong**. The answer key is kept "
         "separately and is not opened until rating is finished.", "",
         "| # | paper | field | extracted value | source sentence | correct | partly | wrong |",
         "|--:|:--|:--|:--|:--|:-:|:-:|:-:|"]
    for s in sheet:
        L.append(f"| {s['n']} | {_cell(s['title'])} ({s['paper_id']}) | {s['field']} | {_cell(s['value'])} | "
                 f"{_cell(s['sentence'])} |  |  |  |")
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text("\n".join(L) + "\n")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"seed": SEED, "key": key}, indent=1) + "\n")


def write_disagreements(items: list[dict], md: Path) -> None:
    L = ["# Haiku A/B — 20 Haiku-vs-Gemini disagreements (amendment 1, item 2)", "",
         "Seeded sample of fields where the two models disagree (status or value), each with its source sentence, "
         "for the owner to judge. Set B (study design) first; set A items (no source-sentence field) only if B had "
         "fewer than 20.", "",
         "| # | paper | field | Haiku | Haiku source sentence | Gemini | Gemini source sentence | who is right? |",
         "|--:|:--|:--|:--|:--|:--|:--|:--|"]
    for i, d in enumerate(items, 1):
        L.append(f"| {i} | {d['paper_id']} | {d['field']} | {_cell(d.get('haiku'))} | {_cell(d.get('haiku_sentence'))} | "
                 f"{_cell(d.get('gemini'))} | {_cell(d.get('gemini_sentence'))} |  |")
    md.write_text("\n".join(L) + "\n")


# ------------------------------------------------------------------ run

def score_all(plan: dict, raw: dict, repo: Path, labels_csv: Path) -> dict:
    i2, i3, i6a = item2(plan, raw, repo), item3(plan, raw), item6a(plan, raw, repo)
    return {"item2": i2, "item3": i3, "item6a": i6a, "item6b": item6b(plan, raw, repo, labels_csv),
            "item6c": {"status": "pending owner ratings",
                       "bar": "haiku >= 80% fully correct (>=16/20) AND haiku wrong <= gemini wrong"},
            "verdict": "withheld until the owner's blind ratings are in (amendment 1, item 7)",
            "bars_known_so_far": {"item2": i2["met"], "item3": i3["met"], "item6a": i6a["met"]}}


def main() -> int:
    import importlib.util
    spec = importlib.util.spec_from_file_location("haiku_ab", Path(__file__).with_name("haiku_ab.py"))
    H = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(H)
    plan = json.loads((OUT / "ab_plan.json").read_text())
    raw = H.load_raw(OUT / "ab_results.jsonl", OUT / "ab_results_B2.jsonl")
    res = score_all(plan, raw, REPO, REPO / "scratch" / "corpus_review.csv")
    write_disagreements(res["item2"].pop("disagreements"), REPO / "docs" / "runs" / "haiku-ab-disagreements.md")
    sheet, key = blind_items(plan, raw, REPO)
    write_blind(sheet, key, REPO / "docs" / "runs" / "haiku-ab-blind-rating.md", OUT / "blind_key.json")
    (OUT / "amend1_scores.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(f"wrote data/qa/haiku/amend1_scores.json, docs/runs/haiku-ab-disagreements.md, "
          f"docs/runs/haiku-ab-blind-rating.md ({len(sheet)} items), data/qa/haiku/blind_key.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# ------------------------------------------------------------------ item 6c scoring (amendment 4)

def score_blind(ratings: str, key: list[dict], schema_items: list[int]) -> dict:
    """Amendment 4: ratings 'nX' (X in C/P/W) joined to the key. Bars unchanged:
    haiku fully correct >= 16/20 AND haiku wrong <= gemini wrong. The schema-vs-
    model split of non-correct items is reported only."""
    r = {int(t[:-1]): t[-1].upper() for t in ratings.split()}
    if sorted(r) != sorted(k["n"] for k in key) or set(r.values()) - set("CPW"):
        raise ValueError("ratings do not match the sheet")
    out = {w: {"C": 0, "P": 0, "W": 0, "n": 0, "not_correct_schema": 0, "not_correct_model": 0, "items": {}}
           for w in ("haiku", "gemini")}
    for k in key:
        o, v = out[k["model"]], r[k["n"]]
        o[v] += 1
        o["n"] += 1
        o["items"][k["n"]] = f"{k['field']}:{v}"
        if v != "C":
            o["not_correct_schema" if k["n"] in schema_items else "not_correct_model"] += 1
    h, g = out["haiku"], out["gemini"]
    return {"per_model": out, "bar_correct": h["C"] >= 16, "bar_wrong": h["W"] <= g["W"],
            "met": h["C"] >= 16 and h["W"] <= g["W"], "label": "single AI rater, not human-validated"}
