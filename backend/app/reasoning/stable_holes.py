"""Stable method-transfer leads (owner-approved 2026-12-08; proposal:
docs/proposals/2026-12-08-stable-method-transfer-leads.md).

Before: every run re-clustered each library from scratch (k = round(sqrt n),
k-means seeded by position in the sorted paper list), and a lead existed
only if the new partition reproduced it. Half the new leads vanished within
a week with nothing about them having changed.

Now, per library, a registry (data/domains/<slug>/reasoning/
method_transfer_leads.json) carries the method forward between runs:

1. Clusters are warm-started from the previous run's clusters (the mean of
   each old cluster's papers), k changes only when sqrt(n) has moved a whole
   unit away from it, and new clusters keep the label of the old cluster
   they overlap most. New leads are discovered from these clusters and from
   a fresh clustering (the method used before) together.
2. An existing lead is judged on its own pair-level evidence, never on
   whether re-clustering reproduces it: both papers still in the library;
   a method claim of A still close (cosine >= threshold) to a claim of B;
   B still reports an own-work limitation; A's method still absent from B's
   nearest papers; the two papers still weakly linked (they do not cite each
   other, and share at most REASON_WEAK_BRIDGE_MAX_EDGES papers that both
   cite or are both cited by), and neither paper among the other's nearest
   papers. It leaves only when one of these
   stops holding, and the reason names which.
3. A new lead is a "candidate" (recorded here, never shown) until it is
   still there, on its own evidence, in the next run; then it is "listed".
   Only listed leads are exported and sent to the paid confirmation step.

A "run" is a change in the set of embedded papers (the input the clusters
are built from): exporting again with the same papers changes nothing, so
the registry advances once per weekly run that adds papers, and tests or
rebuilds never advance it. Deterministic; no LLM call (LLMs extract, code
reasons).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from backend.app.config import REPO_ROOT, get_settings
from backend.app.models.schemas import GapType, Opportunity
from backend.app.reasoning import scorers as S

DOMAINS = REPO_ROOT / "data" / "domains"
NEW_PER_RUN = 15          # new candidates admitted per run (the old per-library top 15)
SCHEMA = 1


def registry_path(slug: str, domains: Path | None = None) -> Path:
    return (domains or DOMAINS) / slug / "reasoning" / "method_transfer_leads.json"


def lead_id(a: str, b: str) -> str:
    return f"opp:hole:{a.split(':')[-1]}->{b.split(':')[-1]}"


def generation(corpus) -> str:
    return hashlib.sha1("\n".join(sorted(corpus.paper_vectors)).encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# clusters
# ---------------------------------------------------------------------------

def _kmeans_from(mat: np.ndarray, centers: np.ndarray, iters: int = 25) -> np.ndarray:
    centers = centers.copy()
    labels = np.full(len(mat), -1, dtype=int)
    for _ in range(iters):
        d = ((mat[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
        new = d.argmin(1)
        if (new == labels).all():
            break
        labels = new
        for c in range(len(centers)):
            pts = mat[labels == c]
            if len(pts):
                centers[c] = pts.mean(0)
    return labels


def choose_k(n: int, k_prev: int | None) -> int:
    """sqrt(n), but kept at the previous k until sqrt(n) is a whole unit away
    (hysteresis: one added paper never changes k)."""
    target = max(2, round(math.sqrt(n)))
    if k_prev is None or abs(math.sqrt(n) - k_prev) >= 1:
        return target
    return max(2, k_prev)


def warm_clusters(corpus, prev: dict[str, list[str]] | None) -> tuple[dict[str, int], int]:
    """paper -> cluster label, warm-started from `prev` ({label: [pids]})."""
    pids = sorted(corpus.paper_vectors)
    mat = np.stack([corpus.paper_vectors[p] for p in pids])
    idx = {p: i for i, p in enumerate(pids)}
    k_prev = len(prev) if prev else None
    k = min(choose_k(len(pids), k_prev), len(pids))
    seeds: list[tuple[int, np.ndarray]] = []          # (old label, centre)
    for lab in sorted(prev or {}, key=int):
        rows = [idx[p] for p in prev[lab] if p in idx]
        if rows:
            seeds.append((int(lab), mat[rows].mean(0)))
    if len(seeds) > k:                                # keep the k largest old clusters
        size = {int(lab): sum(p in idx for p in prev[lab]) for lab in prev}
        seeds = sorted(sorted(seeds, key=lambda s: (-size[s[0]], s[0]))[:k], key=lambda s: s[0])
    while len(seeds) < k:                             # farthest point from every centre so far
        if seeds:
            C = np.stack([c for _l, c in seeds])
            far = ((mat[:, None, :] - C[None, :, :]) ** 2).sum(-1).min(1)
        else:
            far = np.zeros(len(mat))
            far[0] = 1.0
        nxt = int(np.argmax(far))                     # ties: lowest index (sorted pid)
        seeds.append((-1, mat[nxt].copy()))
    labels = _kmeans_from(mat, np.stack([c for _l, c in seeds]))
    raw = {p: int(labels[i]) for i, p in enumerate(pids)}
    # labels: the old cluster each new one overlaps most keeps its label
    new_members: dict[int, set] = defaultdict(set)
    for p, c in raw.items():
        new_members[c].add(p)
    old_members = {int(lab): set(v) for lab, v in (prev or {}).items()}
    pairs = sorted(((len(new_members[c] & old_members[o]), c, o) for c in new_members for o in old_members),
                   key=lambda t: (-t[0], t[1], t[2]))
    rename, used = {}, set()
    for ov, c, o in pairs:
        if ov and c not in rename and o not in used:
            rename[c], used = o, used | {o}
    nxt_label = max([*old_members, -1]) + 1
    for c in sorted(new_members):
        if c not in rename:
            rename[c], nxt_label = nxt_label, nxt_label + 1
    return {p: rename[c] for p, c in raw.items()}, k


def _members(cluster: dict[str, int]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for p, c in sorted(cluster.items()):
        out[str(c)].append(p)
    return dict(sorted(out.items(), key=lambda kv: int(kv[0])))


# ---------------------------------------------------------------------------
# pair-level evidence
# ---------------------------------------------------------------------------

class _Ctx:
    """Per-run lookups shared by every pair check."""

    def __init__(self, corpus, k: int):
        s = get_settings()
        self.c, self.thr, self.max_edges = corpus, s.reason_method_addresses_threshold, s.reason_weak_bridge_max_edges
        self.pids = sorted(corpus.paper_vectors)
        M = np.stack([corpus.paper_vectors[p] for p in self.pids])
        M = M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12)
        self.sim = M @ M.T
        self.idx = {p: i for i, p in enumerate(self.pids)}
        self.m = max(1, round(len(self.pids) / max(1, k)) - 1)   # a neighbourhood ~ one cluster
        cvec = {cid: corpus.claim_vectors[i] for i, cid in enumerate(corpus.claim_ids)}
        self.method_claims: dict[str, list] = defaultdict(list)
        self.paper_claims: dict[str, list] = defaultdict(list)
        for pid, ext in corpus._loaded.extractions.items():
            for cl in ext.claims:
                if cl.id in cvec:
                    self.paper_claims[pid].append((cl.id, cvec[cl.id]))
                    if cl.type == "method":
                        self.method_claims[pid].append((cl.id, cvec[cl.id]))
        self.links: dict[str, set] = defaultdict(set)        # papers each paper cites or is cited by
        for f, t in corpus.citation_edges:
            self.links[f].add(t)
            self.links[t].add(f)
        self.lims: dict[str, list] = defaultdict(list)
        for lim, pid in corpus.own_limitations:
            self.lims[pid].append(lim)

    def near(self, p: str) -> list[str]:
        row = self.sim[self.idx[p]]
        order = sorted(range(len(self.pids)), key=lambda j: (-row[j], self.pids[j]))
        return [self.pids[j] for j in order if self.pids[j] != p][: self.m]

    def methods(self, p: str) -> list[str]:
        ext = self.c._loaded.extractions.get(p)
        return [m.name.strip() for m in (ext.methodologies if ext else [])]

    def check(self, a: str, b: str) -> tuple[dict | None, str, list[str]]:
        """(evidence, '' ) when the pair still holds; (None, reason, cause papers) otherwise."""
        A, B = a.split(":")[-1], b.split(":")[-1]
        for p, w in ((a, A), (b, B)):
            if p not in self.idx or p not in self.c._loaded.extractions:
                return None, f"paper {w} is no longer in the library (or has no claims read)", [w]
        if not self.lims.get(b):
            return None, f"{B} no longer reports a limitation of its own work", [B]
        best = None
        for _cm, vm in self.method_claims.get(a, []):
            for cid_b, vb in self.paper_claims.get(b, []):
                v = float(np.dot(vm, vb))
                if v >= self.thr and (best is None or v > best[0]):
                    best = (v, cid_b)
        if best is None:
            return None, (f"no method claim of {A} is close enough any more to {B}'s work "
                          f"(cosine below {self.thr})"), [A, B]
        na, nb = self.near(a), self.near(b)
        if a in nb or b in na:
            return None, f"{A} and {B} are now among each other's nearest papers: the same area, not a transfer", [A, B]
        near_methods = {m.lower() for p in [b, *nb] for m in self.methods(p)}
        absent = [m for m in self.methods(a) if m.lower() not in near_methods]
        if not absent:
            with_it = sorted({p.split(':')[-1] for p in nb
                              if {m.lower() for m in self.methods(p)} & {m.lower() for m in self.methods(a)}})
            return None, (f"{A}'s method is now used among {B}'s nearest papers"
                          + (f" ({', '.join(with_it[:3])})" if with_it else "")), [A, *with_it[:3]]
        if (a, b) in self.c.citation_edges or (b, a) in self.c.citation_edges:
            return None, f"{A} and {B} now cite each other directly", [A, B]
        shared = sorted((self.links[a] & self.links[b]) - {a, b})
        edges = len(shared)
        if edges > self.max_edges:
            return None, (f"{A} and {B} are now linked through {edges} papers they both cite or are both cited "
                          f"by (at most {self.max_edges} allowed)"), [A, B, *[x.split(':')[-1] for x in shared[:3]]]
        return {"sim": round(best[0], 4), "edges": edges, "methods": absent,
                "limitation": self.lims[b][0].id}, "", []


def _opportunity(lead: dict, ev: dict, ctx: _Ctx, cluster: dict[str, int]) -> Opportunity:
    a, b = lead["a"], lead["b"]
    A, B = a.split(":")[-1], b.split(":")[-1]
    lim = next(l for l in ctx.lims[b] if l.id == ev["limitation"])
    sim, edges, methods = ev["sim"], ev["edges"], ev["methods"]
    score = S._clamp01(0.6 * sim + 0.2 * (1.0 - S._saturating(edges, 2.0)) + 0.2 * S._saturating(len(methods), 3.0))
    ca, cb = cluster.get(a, "?"), cluster.get(b, "?")
    return Opportunity(
        id=lead_id(a, b), gap_type=GapType.METHOD_TRANSFER,
        title=f"Method transfer: '{methods[0]}' ({A}, cluster {ca}) may address an open limitation in {B} (cluster {cb})",
        score=score,
        component_scores={"semantic_similarity": round(sim, 4), "cross_citations_AB": float(edges),
                          "a_methods_absent_in_B": float(len(methods)), "score": round(score, 4)},
        explanation=(
            f"Paper {a} (cluster {ca}) has a method-type claim semantically close (cosine {sim:.3f}) to the work "
            f"of {b} (cluster {cb}), which reports an own-work limitation — yet the two papers are weakly "
            f"citation-linked ({edges} shared citation links, no direct citation) and {a}'s method(s) are absent "
            f"from {b}'s nearest papers. Method(s): {', '.join(methods[:3])}. B's limitation: \"{lim.text[:140]}\". "
            f"Held for {lead.get('runs', 1)} consecutive runs. SEMANTIC SHORTLIST (claim-embedding cosine), NOT an "
            f"LLM-confirmed 'addresses' verdict — a lead to check, not a finding."),
        supporting_paper_ids=[a, b],
        confidence=S._clamp01(0.15 + 0.3 * (sim - ctx.thr) / max(1e-6, 1 - ctx.thr)),
        evidence_trail=[a, b, lim.id],
    )


# ---------------------------------------------------------------------------
# one run
# ---------------------------------------------------------------------------

def seed(corpus, confirmed: set[str], *, today: str) -> dict:
    """First run of the registry: the clusters and leads the old method
    produced (so nothing on the site changes). Leads already published
    (confirmed) are listed; the rest are candidates."""
    from backend.app.reasoning.run_library_scorers import n_clusters_for
    pids = sorted(corpus.paper_vectors)
    k = n_clusters_for(len(corpus.papers))
    if len(pids) < k:
        return {"schema": SCHEMA, "gen": generation(corpus), "run": 1, "updated_on": today, "k": k,
                "clusters": {}, "leads": {}, "left": {}}
    labels = S._kmeans(np.stack([corpus.paper_vectors[p] for p in pids]), k)
    cluster = {p: int(labels[i]) for i, p in enumerate(pids)}
    ctx = _Ctx(corpus, k)
    leads = {}
    opps = sorted(S.holes_for_clusters(corpus, cluster), key=lambda o: o.score, reverse=True)[:NEW_PER_RUN]
    for o in opps:
        a, b = o.supporting_paper_ids
        ev, _why, _c = ctx.check(a, b)
        listed = o.id in confirmed
        leads[o.id] = {"a": a, "b": b, "status": "listed" if listed else "candidate", "first_run": 1,
                       "listed_run": 1 if listed else None, "runs": 2 if listed else 1,
                       "score": round(o.score, 4), "seeded": True,
                       "pair_evidence_holds": ev is not None}
    return {"schema": SCHEMA, "gen": generation(corpus), "run": 1, "updated_on": today, "k": k,
            "clusters": _members(cluster), "leads": leads, "left": {}}


def discover(corpus, warm: dict[str, int]) -> list[Opportunity]:
    """New-lead discovery, best first: the leads of the warm-started clusters
    and of a fresh clustering (k = round(sqrt n), the method used before),
    together. Discovery may still depend on a partition; what a lead needs to
    stay listed does not (it is judged on its own pair-level evidence)."""
    from backend.app.reasoning.run_library_scorers import n_clusters_for
    pids = sorted(corpus.paper_vectors)
    k = n_clusters_for(len(corpus.papers))
    fresh = []
    if len(pids) >= k:
        labels = S._kmeans(np.stack([corpus.paper_vectors[p] for p in pids]), k)
        fresh = S.holes_for_clusters(corpus, {p: int(labels[i]) for i, p in enumerate(pids)})
    best: dict[str, Opportunity] = {}
    for o in [*S.holes_for_clusters(corpus, warm), *fresh]:
        if o.id not in best or o.score > best[o.id].score:
            best[o.id] = o
    return sorted(best.values(), key=lambda o: (-o.score, o.id))


def step(prev: dict, corpus, *, today: str) -> dict:
    run = prev["run"] + 1
    cluster, k = warm_clusters(corpus, prev.get("clusters") or None)
    ctx = _Ctx(corpus, k)
    leads, left = {}, dict(prev.get("left") or {})
    dropped = 0
    for oid, L in sorted(prev.get("leads", {}).items()):
        ev, why, cause = ctx.check(L["a"], L["b"])
        if ev is None:
            if L["status"] == "listed":
                left[oid] = {"run": run, "date": today, "reason": why, "cause_paper_ids": cause}
            else:
                dropped += 1
            continue
        o = _opportunity(L, ev, ctx, cluster)
        nl = {**{k_: v for k_, v in L.items() if k_ != "pair_evidence_holds"},
              "runs": L["runs"] + 1, "score": round(o.score, 4)}
        nl.pop("seeded", None)
        if L["status"] == "candidate":
            nl.update(status="listed", listed_run=run)
        leads[oid] = nl
    found = discover(corpus, cluster)
    added = 0
    for o in found:
        if added >= NEW_PER_RUN:
            break
        if o.id in leads or o.id in left:
            continue
        a, b = o.supporting_paper_ids
        ev, _why, _c = ctx.check(a, b)
        if ev is None:
            continue
        leads[o.id] = {"a": a, "b": b, "status": "candidate", "first_run": run, "listed_run": None,
                       "runs": 1, "score": round(o.score, 4)}
        added += 1
    return {"schema": SCHEMA, "gen": generation(corpus), "run": run, "updated_on": today, "k": k,
            "clusters": _members(cluster), "leads": dict(sorted(leads.items())), "left": dict(sorted(left.items())),
            "last_step": {"new_candidates": added, "candidates_dropped": dropped,
                          "listed_left": sorted(set(left) - set(prev.get("left") or {}))}}


def _confirmed(slug: str, domains: Path | None) -> set[str]:
    p = (domains or DOMAINS) / slug / "reasoning" / "structural_hole_confirmations.json"
    return set(json.loads(p.read_text())) if p.exists() else set()


def update(slug: str, corpus, *, domains: Path | None = None, today: str | None = None,
           write: bool = True) -> dict:
    """The registry for this corpus: unchanged if the embedded papers are the
    same as last time; otherwise one step from the previous run (or the
    seed). Written only when it changed."""
    p = registry_path(slug, domains)
    prev = json.loads(p.read_text()) if p.exists() else None
    gen = generation(corpus)
    if prev and prev.get("gen") == gen:
        return prev
    today = today or dt.date.today().isoformat()
    cur = step(prev, corpus, today=today) if prev else seed(corpus, _confirmed(slug, domains), today=today)
    if write:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cur, indent=1) + "\n")
    return cur


def listed_opportunities(slug: str, corpus, *, domains: Path | None = None, state: dict | None = None,
                         write: bool = True) -> list[Opportunity]:
    """The listed leads as Opportunities, best first (what the export shows
    and the confirmation step looks at). Candidates are never returned."""
    st = state or update(slug, corpus, domains=domains, write=write)
    if not st.get("leads"):
        return []
    cluster = {p: int(lab) for lab, ps in st["clusters"].items() for p in ps}
    ctx = _Ctx(corpus, st["k"])
    out = []
    for oid, L in st["leads"].items():
        if L["status"] != "listed":
            continue
        ev, _why, _c = ctx.check(L["a"], L["b"])
        if ev is None:                    # a seeded lead the pair check would not keep: shown as before
            out.extend(o for o in S.holes_for_clusters(corpus, cluster) if o.id == oid)
            continue
        out.append(_opportunity(L, ev, ctx, cluster))
    out.sort(key=lambda o: (-o.score, o.id))
    return out


def left_reason(slug: str, item_slug: str, domains: Path | None = None) -> dict | None:
    """Why a listed lead left (for the retired page and the weekly Issue), by
    its site slug (opp-<slug>-hole-wA-wB)."""
    p = registry_path(slug, domains)
    if not p.exists():
        return None
    for oid, r in json.loads(p.read_text()).get("left", {}).items():
        a, b = oid.removeprefix("opp:hole:").split("->")
        if item_slug.endswith(f"-hole-{a.lower()}-{b.lower()}"):
            return r
    return None


__all__ = ["update", "listed_opportunities", "left_reason", "registry_path", "warm_clusters", "choose_k",
           "seed", "step", "generation"]
