"""Terrain maps: one per library, drawn from the library's own papers.

  python -m tools.terrain.build_terrain            # every library
  python -m tools.terrain.build_terrain --check    # exit 1 if the committed files are out of date

Each dot is a paper, placed by how similar its wording is to the others (TF-IDF
over the title, abstract and extracted claims). Contours show where papers
cluster; marks (open questions, disagreements, recurring limits, methods that
might transfer) sit at the papers that produced them. Region labels are each
cluster's top terms, made by code. No API calls, no spend.

THE MAP DOES NOT RESHUFFLE. The first build lays the library out with a seeded
t-SNE and writes every paper's position to data/terrain/<slug>.json (committed).
After that, positions are never recomputed: a paper added later is placed at the
weighted mean of its most similar existing papers, plus a small deterministic
offset, and every existing paper (retired ones too) keeps its place. Contours,
region labels and marks are redrawn from those fixed positions.

Reads frontend/public/data (libraries.json, <library>/papers.json,
<library>/paper/<wid>.json, questions/, opportunity/). Writes
frontend/public/data/terrain/<slug>.json (what the site draws; no pipeline or
money keys, see backend/tests/api/test_public_surface.py) and
data/terrain/<slug>.json (the fixed positions).

Build-time only (scipy, scikit-learn, scikit-image). Nothing here is imported by
the site, the daily health check or any API.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend" / "public" / "data"
POS_DIR = ROOT / "data" / "terrain"
OUT_DIR = PUBLIC / "terrain"

W, H = 1000, 620
SEED = 7
LEVELS = (.06, .12, .2, .29, .39, .5, .62, .75, .88)
STRIDE = 3            # keep every 3rd contour vertex
JITTER = (6.0, 14.0)  # a new paper's offset from its neighbours' mean, in map units
K_NEIGHBOURS = 3
CAPTION = ("Each dot is one paper. Nearby papers use similar words in their title, abstract and extracted claims. "
           "A paper added later is placed beside its most similar neighbours, and papers already on the map never move.")


# ---- text ---------------------------------------------------------------------

def _library_dir(lib: dict) -> Path:
    sp = lib["snapshot_path"]
    return PUBLIC if sp == "/data" else PUBLIC / sp.removeprefix("/data/")


def library_texts(lib: dict) -> dict[str, str]:
    """wid -> the words that place the paper: title, abstract, extracted claims."""
    d = _library_dir(lib)
    out: dict[str, str] = {}
    for it in json.loads((d / "papers.json").read_text())["items"]:
        wid = it["wid"]
        parts = [it.get("title") or ""]
        f = d / "paper" / f"{wid}.json"
        if f.exists():
            p = json.loads(f.read_text())
            parts.append(p.get("abstract") or "")
            parts += [c.get("text", "") for c in p.get("claims", [])]
        out[wid] = " ".join(x for x in parts if x)
    return out


# ---- layout -------------------------------------------------------------------

def _vectorize(texts: list[str]):
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2 if len(texts) >= 12 else 1,
                        max_df=0.6 if len(texts) >= 12 else 1.0, sublinear_tf=True)
    return v, v.fit_transform(texts)


def first_layout(texts: dict[str, str]) -> dict[str, list[float]]:
    """The one-time layout: TF-IDF, SVD, seeded t-SNE, fitted into the field. Leans right so the
    home page's headline sits on open ground; the library page crops to the papers."""
    from sklearn.decomposition import TruncatedSVD
    from sklearn.manifold import TSNE
    wids = sorted(texts)
    _, X = _vectorize([texts[w] for w in wids])
    if len(wids) < 6 or X.shape[1] < 4:
        # too little to learn a layout from (a brand-new or tiny library): a fixed ring by paper id, replaced
        # by nothing later (positions are never recomputed), so it is only ever used for the first few papers
        out = {}
        for i, w in enumerate(wids):
            ang = 2 * math.pi * i / max(len(wids), 1)
            out[w] = [round(W * 0.72 + 120 * math.cos(ang), 1), round(H * 0.5 + 120 * math.sin(ang), 1)]
        return out
    k = max(2, min(40, X.shape[0] - 1, X.shape[1] - 1))
    Z = TruncatedSVD(n_components=k, random_state=SEED).fit_transform(X)
    perp = max(2.0, min(14.0, (len(wids) - 1) / 3))
    Y = TSNE(2, perplexity=perp, init="pca", random_state=SEED).fit_transform(Z)
    Y = (Y - Y.min(0)) / np.maximum(Y.max(0) - Y.min(0), 1e-9)
    return {w: [round(float(W * (0.52 + 0.42 * y[0])), 1), round(float(H * (0.12 + 0.76 * y[1])), 1)] for w, y in zip(wids, Y)}


def _offset(wid: str) -> tuple[float, float]:
    """A deterministic small offset from the paper id alone (never random per run)."""
    h = hashlib.sha1(wid.encode()).digest()
    ang = int.from_bytes(h[:4], "big") / 2**32 * 2 * math.pi
    rad = JITTER[0] + (JITTER[1] - JITTER[0]) * int.from_bytes(h[4:8], "big") / 2**32
    return rad * math.cos(ang), rad * math.sin(ang)


def place_new(texts: dict[str, str], fixed: dict[str, list[float]]) -> dict[str, list[float]]:
    """Positions for papers not yet on the map: the similarity-weighted mean of their nearest
    existing papers plus a deterministic offset. Existing positions are returned untouched."""
    out = {w: list(p) for w, p in fixed.items()}
    new = sorted(w for w in texts if w not in fixed)
    if not new:
        return out
    placed = sorted(w for w in texts if w in fixed)
    if not placed:
        return {**out, **first_layout({w: texts[w] for w in new})}
    _, X = _vectorize([texts[w] for w in placed + new])
    from sklearn.metrics.pairwise import cosine_similarity
    S = cosine_similarity(X[len(placed):], X[:len(placed)])
    pos = np.array([fixed[w] for w in placed])
    for i, wid in enumerate(new):
        order = np.argsort(-S[i], kind="stable")[:K_NEIGHBOURS]
        wts = np.maximum(S[i][order], 0.0)
        centre = pos[order].T @ wts / wts.sum() if wts.sum() > 0 else pos.mean(0)
        dx, dy = _offset(wid)
        out[wid] = [round(float(min(max(centre[0] + dx, 12), W - 12)), 1),
                    round(float(min(max(centre[1] + dy, 12), H - 12)), 1)]
    return out


# ---- contours, regions, marks -------------------------------------------------

def _smooth_path(pts: list[tuple[int, int]], closed: bool) -> str:
    """Quadratic curves through the midpoints of a polyline, integer coordinates."""
    n = len(pts)
    mid = lambda a, b: (round((a[0] + b[0]) / 2), round((a[1] + b[1]) / 2))
    if closed:
        start = mid(pts[-1], pts[0])
        d = [f"M{start[0]} {start[1]}"]
        for i in range(n):
            m = mid(pts[i], pts[(i + 1) % n])
            d.append(f"Q{pts[i][0]} {pts[i][1]} {m[0]} {m[1]}")
        d.append("Z")
    else:
        d = [f"M{pts[0][0]} {pts[0][1]}"]
        for i in range(1, n - 1):
            m = mid(pts[i], pts[i + 1])
            d.append(f"Q{pts[i][0]} {pts[i][1]} {m[0]} {m[1]}")
        d.append(f"L{pts[-1][0]} {pts[-1][1]}")
    return "".join(d)


def contours(pos: np.ndarray) -> list[dict]:
    from scipy.stats import gaussian_kde
    from skimage import measure
    out: list[dict] = []
    if len(pos) < 4:
        return out
    try:
        kde = gaussian_kde(pos.T, bw_method=0.16)
    except np.linalg.LinAlgError:
        return out
    gx, gy = np.mgrid[0:W:4, 0:H:4]
    z = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
    z /= z.max()
    for i, lv in enumerate(LEVELS):
        for c in measure.find_contours(z, lv):
            if len(c) < 12:
                continue
            closed = bool(np.allclose(c[0], c[-1]))
            body = c[:-1] if closed else c
            pts = [(int(round(float(p[0]) * 4)), int(round(float(p[1]) * 4))) for p in body[::STRIDE]]
            if len(pts) >= 4:
                out.append({"level": i, "d": _smooth_path(pts, closed)})
    return out


def regions(texts: dict[str, str], pos: dict[str, list[float]], k: int = 6) -> list[dict]:
    from sklearn.cluster import KMeans
    wids = sorted(w for w in texts if w in pos)
    if len(wids) < 12:
        return []
    k = min(k, len(wids) // 8) or 1
    P = np.array([pos[w] for w in wids])
    km = KMeans(k, n_init=10, random_state=SEED).fit(P)
    v, X = _vectorize([texts[w] for w in wids])
    terms = np.array(v.get_feature_names_out())
    out = []
    for c in range(k):
        mask = km.labels_ == c
        top = np.asarray(X[mask].mean(0)).ravel().argsort()[::-1]
        words: list[str] = []
        for t in terms[top]:
            if not any(t in w or w in t for w in words):
                words.append(str(t))
            if len(words) == 2:
                break
        out.append({"x": round(float(P[mask, 0].mean())), "y": round(float(P[mask, 1].mean())), "label": " · ".join(words)})
    return out


KIND = {"open question": "open", "disagreement": "disagreement", "limitation": "limit"}
STATUS = {"genuine": "real", "artifact": "set-aside", "duplicate": "set-aside"}


def _title_fields(title: str, full: str | None = None) -> dict:
    """A mark's title, cut at a word boundary (with an ellipsis) when longer
    than 140 characters; `title_full` carries the whole title when cut."""
    from backend.app.api.contradiction_titles import shorten_clause
    whole = " ".join((full or title).split())
    short = shorten_clause(" ".join(title.split()), 140)
    return {"title": short, **({"title_full": whole} if whole != short else {})}


def mark_status(verdict: str | None) -> str:
    """The status of a disagreement mark, from the hand audit alone. A pair nobody has checked by hand (verdict
    "unaudited", missing or anything unknown) is "unchecked": never "set-aside" and never "real"."""
    return STATUS.get(verdict or "", "unchecked")


def marks(lib_slug: str, pos: dict[str, list[float]]) -> list[dict]:
    """Every listed mark, at the papers that produced it."""
    out: list[dict] = []
    idx = PUBLIC / "questions" / "index.json"
    for r in json.loads(idx.read_text())["items"] if idx.exists() else []:
        if r["library"] != lib_slug or r["status"] != "listed":
            continue
        rec = json.loads((PUBLIC / "questions" / f"{r['qid']}.json").read_text())
        pts = [pos[w] for w in rec["paper_ids"] if w in pos]
        if not pts:
            continue
        kind = KIND[r["kind"]]
        if kind == "disagreement":
            status = mark_status(r["verdict"])
            pts = pts[:2]
        else:
            status = "open" if kind == "open" else "limit"
            pts = pts[:1] if kind == "open" else pts[:3]
        out.append({"id": r["qid"], "kind": kind, "status": status, "href": f"/q/{r['qid']}/",
                    **_title_fields(r["title"], r.get("title_full")), "pts": [[round(x), round(y)] for x, y in pts]})
    # the strongest evidence first: confirmed disagreements, then the rest (stable order within each kind)
    rank = {"disagreement": 0, "open": 2, "limit": 3, "bridge": 4}
    out.sort(key=lambda m: (rank[m["kind"]] + (0 if m["status"] == "real" else 1 if m["kind"] == "disagreement" else 0), m["id"]))
    return out


def method_marks(lib: dict, pos: dict[str, list[float]]) -> list[dict]:
    """Methods that might transfer: a dashed bridge between the two papers (shown, unverified)."""
    d = _library_dir(lib)
    f = d / "opportunities.json"
    out: list[dict] = []
    for it in json.loads(f.read_text())["items"] if f.exists() else []:
        if it["gap_type"] != "method_transfer" or it.get("verdict"):
            continue
        det = d / "opportunity" / f"{it['slug']}.json"
        if not det.exists():
            continue
        j = json.loads(det.read_text())
        wids = [p["paper_id"].split(":")[-1] for p in j.get("supporting_papers", [])]
        pts = [pos[w] for w in wids if w in pos][:2]
        if len(pts) == 2:
            out.append({"id": it["slug"], "kind": "bridge", "status": "unchecked", "href": f"/gap/{it['slug']}/",
                        **_title_fields((it.get("consumer") or {}).get("headline") or "A method that might transfer",
                                        (it.get("consumer") or {}).get("headline_full")),
                        "pts": [[round(x), round(y)] for x, y in pts]})
    return out


# ---- one library --------------------------------------------------------------

def build_library(lib: dict) -> tuple[dict, dict]:
    slug = lib["slug"]
    texts = library_texts(lib)
    pf = POS_DIR / f"{slug}.json"
    saved = json.loads(pf.read_text()) if pf.exists() else {"papers": {}}
    fixed = {w: p for w, p in saved["papers"].items()}
    pos_all = place_new(texts, fixed) if fixed else first_layout(texts)
    # a paper that left the library keeps its place (retire, never remove)
    live = {w: pos_all[w] for w in texts}
    P = np.array(list(live.values()))
    x0, y0 = P.min(0); x1, y1 = P.max(0)
    pad = 40
    bbox = [int(max(0, x0 - pad)), int(max(0, y0 - pad)), int(min(W, x1 + pad)), int(min(H, y1 + pad))]
    site = {
        "slug": slug, "W": W, "H": H, "n": len(live), "bbox": bbox, "caption": CAPTION,
        "papers": [[w, round(p[0]), round(p[1])] for w, p in sorted(live.items())],
        "contours": contours(P), "regions": regions(texts, live),
        "marks": marks(slug, live) + method_marks(lib, live),
    }
    keep = {"slug": slug, "version": 1, "seed": SEED, "width": W, "height": H,
            "papers": {w: pos_all[w] for w in sorted(pos_all)}}
    return site, keep


def _tile_disagreement(status: str, px: float, py: float) -> str:
    """One end of a disagreement on a library tile. The shape follows the status (frontend/lib/status.ts), never
    the kind: real = filled diamond, set aside = hollow diamond, not yet checked = dashed circle. The two outline
    shapes are filled with the paper colour so they read on both grounds."""
    if status == "real":
        return f'<path d="M{px} {py - 6}l6 6-6 6-6-6z" fill="#F2643D" stroke="#0F2C3F" stroke-width="1.5"/>'
    if status == "set-aside":
        return f'<path d="M{px} {py - 6}l6 6-6 6-6-6z" fill="#EDF1EE" stroke="#0F2C3F" stroke-width="1.5"/>'
    if status == "unchecked":
        return (f'<circle cx="{px}" cy="{py}" r="5.5" fill="#EDF1EE" stroke="#0F2C3F" stroke-width="1.6" '
                'stroke-dasharray="2.4 2.4"/>')
    raise ValueError(f"a disagreement mark has no tile shape for status {status!r}")


def tile_svg(site: dict) -> str:
    """A small static picture of the map for library tiles (an <img>, so it adds nothing to a page's HTML).
    Colours work on both grounds: contour blue, mid-tone dots, marks with their own outlines."""
    x0, y0, x1, y1 = site["bbox"]
    paths = "".join(f'<path d="{c["d"]}"/>' for c in site["contours"] if c["level"] % 3 == 1)
    dots = "".join(f"M{x} {y}h.1" for _, x, y in site["papers"])
    marks = ""
    for m in site["marks"]:
        for i, (px, py) in enumerate(m["pts"][:2]):
            if m["kind"] == "open":
                marks += f'<circle cx="{px}" cy="{py}" r="5" fill="#FFD23F" stroke="#0F2C3F" stroke-width="1.6"/>'
            elif m["kind"] == "disagreement":
                marks += _tile_disagreement(m["status"], px, py)
            elif m["kind"] == "limit":
                marks += f'<path d="M{px} {py - 6}l6.5 11h-13z" fill="#C9B8FF" stroke="#0F2C3F" stroke-width="1.5"/>'
            else:
                marks += f'<circle cx="{px}" cy="{py}" r="4" fill="#3CC6B4" stroke="#0F2C3F" stroke-width="1.5"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" preserveAspectRatio="xMidYMid slice">'
            f'<g fill="none" stroke="#8FB3C7" stroke-opacity=".55" stroke-width="1">{paths}</g>'
            f'<path d="{dots}" stroke="#6F8FA3" stroke-width="3.4" stroke-linecap="round" fill="none"/>{marks}</svg>\n')


# What --check compares. The positions, the papers on the map and the marks are exact (they are what the data decides).
# The contour lines and region labels are redrawn from those positions with floating-point maths (KDE, k-means,
# TF-IDF) that differs in the last decimals between operating systems and library versions, so they are redrawn on
# every weekly run and not compared byte for byte; the small tile picture is derived from the contours the same way.
_EXACT = ("slug", "W", "H", "n", "bbox", "caption", "papers", "marks")


def _same(path: Path, text: str, doc: dict | None) -> bool:
    if doc is None:                       # the tile svg: present is enough (derived from the contours)
        return True
    old = json.loads(path.read_text())
    new = json.loads(text)
    if "papers" in old and isinstance(old["papers"], dict):          # the fixed positions file: exact
        return old == new
    return all(old.get(k) == new.get(k) for k in _EXACT)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    libs = json.loads((PUBLIC / "libraries.json").read_text())["libraries"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    POS_DIR.mkdir(parents=True, exist_ok=True)
    stale = []
    for lib in libs:
        if not (_library_dir(lib) / "papers.json").exists() or not library_texts(lib):
            print(f"terrain {lib['slug']}: no papers yet, nothing to draw")
            continue
        site, keep = build_library(lib)
        for path, doc in ((OUT_DIR / f"{lib['slug']}.json", site), (POS_DIR / f"{lib['slug']}.json", keep),
                          (OUT_DIR / f"{lib['slug']}.svg", None)):
            text = tile_svg(site) if doc is None else json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n"
            if check:
                if not path.exists() or not _same(path, text, doc):
                    stale.append(str(path.relative_to(ROOT)))
            else:
                path.write_text(text)
        if not check:
            print(f"terrain {lib['slug']}: {site['n']} papers, {len(site['contours'])} contours, "
                  f"{len(site['marks'])} marks, {len(site['regions'])} regions")
    if stale:
        print("terrain out of date:", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
