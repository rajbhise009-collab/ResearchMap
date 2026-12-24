"""Full text and study design for the papers behind the listed disagreements (owner decision 2026-12-24).

One resumable command, three steps. Only --pay spends money, and never more than --cap-usd in total.

  .venv/bin/python tools/launch/disagreement_papers.py --fetch      # free: download the free-to-read papers
  .venv/bin/python tools/launch/disagreement_papers.py --dry-run    # free: sizes and cost, writes docs/runs/disagreement-papers-dryrun.md
  .venv/bin/python tools/launch/disagreement_papers.py --pay        # paid: study design, prompt v3, for every paper

Study design is read with prompt v3 (backend/app/studydesign/v3.py) by Haiku 5.5 at medium effort, and every value passes
the validation gate before it is stored (tools/grow/bulk_studydesign.store). A paper whose free copy could not be downloaded
is read from its abstract and labelled so (input_source "abstract"). Claims are not re-extracted: what a library lists still
comes from the text it was first read from.

Money: the Anthropic rule (backend/app/extraction/anthropic_money.py) checks every batch, results go to the ledger once, and
the papers are sent in slices. Before each slice the money already recorded by this stage plus the slice's padded projection
must fit the cap; a slice that does not fit is not sent. Run the same command again to carry on: a batch already sent is
collected, never sent twice.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import getpass
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from backend.app.studydesign import v3  # noqa: E402
from tools.grow import bulk_studydesign as SDS  # noqa: E402

PUB = REPO / "frontend" / "public" / "data"
STATE = REPO / "data" / "bulk" / "disagreement-papers"
FETCH_LOG = REPO / "docs" / "launch" / "fulltext-fetch.json"
STAGE = "launch_studydesign"
MIN_CHARS = 5000
PAD_OUT = 1.5                       # on the measured output size
OUT_TOKENS = {"fulltext": 1700, "abstract": 1500}    # measured, test 3 (Haiku medium, study design), rounded up
CHARS_PER_TOKEN = 3.3               # low on purpose: over-counts the tokens of English text
MAX_TEXT_CHARS = 270_000            # about 82K tokens: under the 100K price step
SLICE = 75
PMC_TURN = threading.Lock()


# --- which papers -----------------------------------------------------------

def pairs() -> list[dict]:
    """The listed disagreements as published: [{lib, slug, wids}]."""
    out = []
    for f in sorted((PUB / "library").glob("*/opportunities.json")):
        for i in json.loads(f.read_text())["items"]:
            if i.get("verdict") == "genuine":
                out.append({"lib": f.parent.name, "slug": i["slug"],
                            "wids": [w.upper() for w in re.findall(r"openalex-(w\d+)", i["slug"])]})
    return out


def papers() -> dict[str, dict]:
    """{wid: {libs, entry}} for every paper in a listed disagreement."""
    from backend.app.grow import core
    libs: dict[str, set] = {}
    for p in pairs():
        for w in p["wids"]:
            libs.setdefault(w, set()).add(p["lib"])
    out: dict[str, dict] = {}
    for lib in sorted({x for s in libs.values() for x in s}):
        _pre, entries, _ = core._library(lib)
        for e in entries:
            if e["wid"] in libs and lib in libs[e["wid"]]:
                out.setdefault(e["wid"], {"libs": [], "entry": e})["libs"].append(lib)
    missing = set(libs) - set(out)
    if missing:
        raise SystemExit(f"papers in a disagreement but not in their library: {sorted(missing)}")
    return out


# --- free downloads ---------------------------------------------------------

def _pid(wid: str) -> str:
    return f"openalex:{wid}"


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (s or "").lower())}


def is_the_paper(text: str, title: str, abstract: str) -> bool:
    """The downloaded text is this paper: most of its title's words near the start, or most of its abstract's words anywhere."""
    t, a = _words(title), _words(abstract)
    head, whole = _words(text[:8000]), _words(text)
    return bool((t and len(t & head) / len(t) >= 0.7) or (len(a) >= 30 and len(a & whole) / len(a) >= 0.85))


def trim_references(text: str) -> str:
    """Drop the reference list (last heading in the final 60% of the text)."""
    cut = None
    for m in re.finditer(r"\n\s*(?:\d+\.?\s*)?(references|bibliography|literature cited|works cited)\s*\n", text, re.I):
        if m.start() > 0.4 * len(text):
            cut = m.start()
    return text[:cut] if cut else text


def _candidates(rec: dict) -> list[str]:
    urls: list[str] = []
    locs = [rec.get("best_oa_location"), rec.get("primary_location"), *(rec.get("locations") or [])]
    for l in locs:
        for k in ("pdf_url",):
            u = (l or {}).get(k)
            if u and u not in urls:
                urls.append(u)
    pages = [(l or {}).get("landing_page_url") for l in locs if (l or {}).get("is_oa")]
    return urls + [u for u in dict.fromkeys(pages) if u and u not in urls]


def public_client(**kw):
    """An httpx client that connects only to public addresses. The check is on the address the socket is opened to: the name is
    looked up once, every address found must be public, and that address (not the name) is connected to. It holds for every
    redirect, and no proxy setting is read."""
    import ipaddress
    import socket

    import httpcore
    import httpx

    class PublicOnly(httpcore.SyncBackend):
        def connect_tcp(self, host, port, **k):
            try:
                found = [i[4][0].split("%")[0] for i in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
            except (OSError, UnicodeError) as ex:
                raise httpcore.ConnectError(f"no such host: {host}") from ex
            if not found or any(not ipaddress.ip_address(a).is_global for a in found):
                raise httpcore.ConnectError(f"refused: {host} is not a public address")
            found.sort(key=lambda a: ":" in a)          # IPv4 first
            return super().connect_tcp(found[0], port, **k)

        def connect_unix_socket(self, *a, **k):
            raise httpcore.ConnectError("refused: not a public address")

    tr = httpx.HTTPTransport()
    tr._pool._network_backend = PublicOnly()            # httpx has no public option for it; the tests fail if this stops working
    return httpx.Client(transport=tr, trust_env=False, follow_redirects=True, **kw)


PAGE_LIMIT = 300_000            # a landing page: its meta tags are at the top


def _get(client, url: str, seconds: float = 30, limit: int = 40_000_000, hops: int = 6):
    """(final url, body) or None. One time limit for all redirects, whose bodies are never read; the body is asked for
    uncompressed and refused if it is not, so the size limit counts real bytes; anything that is not a PDF is read only as far
    as its head."""
    from urllib.parse import urljoin
    t0 = time.time()
    for _ in range(hops):
        with client.stream("GET", url, follow_redirects=False, headers={"Accept-Encoding": "identity"}) as r:
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                url = urljoin(str(r.url), r.headers["location"])
                if time.time() - t0 > seconds:
                    return None
                continue
            if r.status_code != 200 or r.headers.get("content-encoding", "identity").lower() != "identity":
                return None
            parts, size, pdf = [], 0, None
            for part in r.iter_raw():
                parts.append(part)
                size += len(part)
                if pdf is None and size >= 4:
                    pdf = b"".join(parts)[:4] == b"%PDF"
                if time.time() - t0 > seconds or size > limit:
                    return None
                if pdf is False and size > PAGE_LIMIT and "xml" not in r.headers.get("content-type", ""):
                    break
            return str(r.url), b"".join(parts)
    return None


def _pdf_link(page: str) -> str | None:
    """The page's citation_pdf_url meta tag, read by an HTML parser."""
    from html.parser import HTMLParser

    class Meta(HTMLParser):
        found = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "meta" and not self.found and (a.get("name") or "").lower() == "citation_pdf_url":
                self.found = a.get("content")
    m = Meta()
    m.feed(page[:PAGE_LIMIT])
    return m.found


def _from_url(url: str, client) -> str | None:
    """Text of a PDF at url, or of the PDF a landing page names in its citation_pdf_url tag."""
    from urllib.parse import urljoin

    import httpx

    from backend.app.ingestion.fulltext import _pdf_bytes_to_text
    try:
        for step in range(2):
            if not (got := _get(client, url)):
                return None
            if got[1][:4] == b"%PDF":
                return _pdf_bytes_to_text(got[1])
            link = _pdf_link(got[1].decode("utf-8", "replace")) if step == 0 else None
            if not link:
                return None
            url = urljoin(got[0], link)
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        return None
    return None


def _pmc_text(rec: dict, client) -> str | None:
    """Full text from PubMed Central's own service for programs (E-utilities). It returns the body only where that is allowed."""
    import httpx

    from backend.app.ingestion.oa_fulltext import _jats_body_text
    pid = next((m.group(1) for l in rec.get("locations") or [] for u in ((l or {}).get("landing_page_url"), (l or {}).get("pdf_url"))
                if u and "ncbi.nlm.nih.gov" in u and (m := re.search(r"(?:PMC|articles/)(\d+)", u))), None)
    if not pid:
        return None
    try:
        with PMC_TURN:                              # at most three requests a second, as the service asks
            time.sleep(0.4)
            got = _get(client, f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pid}&rettype=xml")
    except httpx.HTTPError:
        return None
    if not got:
        return None
    xml = got[1].decode("utf-8", "replace")
    return None if "<!ENTITY" in xml else _jats_body_text(xml)


def fetch_one(wid: str, entry: dict, rec: dict, client, free: bool = True, seconds: float = 100) -> dict:
    """Free full text for one paper, kept only when it is this paper. Tries Europe PMC, arXiv, then open copies OpenAlex lists."""
    from backend.app.corpus.multi_domain import _arxiv_id_from_openalex_record
    from backend.app.ingestion.fulltext import load_cached_fulltext, store_fulltext
    from backend.app.ingestion.oa_fulltext import _epmc_fulltext
    title, abstract = entry.get("title") or "", entry.get("abstract") or ""
    if (t := load_cached_fulltext(_pid(wid))) and len(t) >= MIN_CHARS:
        return {"wid": wid, "ok": True, "via": "already downloaded", "chars": len(t)}
    if not free:
        return {"wid": wid, "ok": False, "why": "not free to read"}
    why, t0 = [], time.time()
    doi = (entry.get("doi") or "").replace("https://doi.org/", "")

    def keep(text: str | None, via: str, front: str = "") -> dict | None:
        if not text or len(text) < MIN_CHARS:
            why.append(f"{via}: no text")
            return None
        if not is_the_paper(front + text, title, abstract):
            why.append(f"{via}: a different document")
            return None
        store_fulltext(_pid(wid), text)
        return {"wid": wid, "ok": True, "via": via, "chars": len(text)}

    if doi and (r := keep(_epmc_fulltext(doi, client=client), "Europe PMC", front=title + "\n")):
        return r                    # looked up by DOI: the body XML does not repeat the title
    if (r := keep(_pmc_text(rec, client), "PubMed Central", front=title + "\n")):
        return r
    if (aid := _arxiv_id_from_openalex_record(rec)) and (r := keep(_from_url(f"https://arxiv.org/pdf/{aid}", client), "arXiv")):
        return r
    for u in _candidates(rec)[:6]:
        if time.time() - t0 > seconds:
            why.append("gave up after the time limit")
            break
        if (r := keep(_from_url(u, client), u.split("/")[2])):
            return r
    return {"wid": wid, "ok": False, "why": "; ".join(why)[:400] or "no open copy listed"}


def fetch() -> dict:
    import httpx

    from backend.app.ingestion.openalex import OpenAlexClient
    P = papers()
    recs: dict[str, dict] = {}
    with OpenAlexClient(page_size=50) as oa:
        ids = sorted(P)
        for k in range(0, len(ids), 50):
            for r in oa.raw_works(filter="openalex:" + "|".join(ids[k:k + 50]), limit=50, per_page=50,
                                  select="id,doi,open_access,best_oa_location,primary_location,locations"):
                recs[r["id"].rsplit("/", 1)[-1]] = r
    free = [w for w in P if ((recs.get(w) or {}).get("open_access") or {}).get("is_oa")]
    with public_client(timeout=httpx.Timeout(15, connect=6),
                       headers={"User-Agent": "Mozilla/5.0 (compatible; paper-reader/1.0)",
                               "Accept": "application/pdf,text/html;q=0.9,*/*;q=0.8"}) as c:
        with cf.ThreadPoolExecutor(20) as x:
            res = list(x.map(lambda w: fetch_one(w, P[w]["entry"], recs.get(w) or {}, c, w in set(free)), sorted(P)))
    out = {"date": dt.date.today().isoformat(), "papers": len(P), "free_to_read": len(free),
           "read_in_full": sum(r["ok"] for r in res), "free_but_not_downloaded": sorted(w for w in free for r in res if r["wid"] == w and not r["ok"]),
           "note": "Free copies only. A paper not downloaded is read from its abstract and labelled so. The text itself is not published.",
           "results": sorted(res, key=lambda r: r["wid"])}
    FETCH_LOG.parent.mkdir(parents=True, exist_ok=True)
    FETCH_LOG.write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- study design (paid) ----------------------------------------------------

def requests() -> list[dict]:
    """One request per paper, full text when we hold it. A paper in two libraries is read once and stored for both."""
    from backend.app.ingestion.fulltext import load_cached_fulltext
    out = []
    for wid, p in sorted(papers().items()):
        e = p["entry"]
        full = load_cached_fulltext(_pid(wid))
        src = "fulltext" if full and len(full) >= MIN_CHARS else "abstract"
        text = trim_references(full)[:MAX_TEXT_CHARS] if src == "fulltext" else (e.get("abstract") or "")
        if not text:
            continue
        out.append({"key": v3.cache_key(_pid(wid)) + f"|{src}", "paper_id": _pid(wid), "wid": wid, "slugs": p["libs"], "src": src,
                    "text": text, "prompt": v3.render(e.get("title") or "", text, src)})
    return out


def done(r: dict) -> bool:
    """Already stored with prompt v3 from at least as good a text, in every library the paper belongs to."""
    for s in r["slugs"]:
        f = SDS.SD_DIR / s / f"{r['wid']}.json"
        if not f.exists():
            return False
        d = json.loads(f.read_text())
        if d.get("prompt_hash") != v3.PROMPT_HASH or (r["src"] == "fulltext" and d.get("input_source") != "fulltext"):
            return False
    return True


def in_tokens(r: dict) -> int:
    """The API's own count when we have it (r["tokens"], set before anything is sent), else an estimate from the length."""
    return r.get("tokens") or int(len(r["prompt"]) / CHARS_PER_TOKEN) + 700


def cost_usd(r: dict, pad: float = PAD_OUT) -> float:
    from backend.app.extraction import anthropic_money as M
    return M.request_cost_usd(in_tokens(r), int(OUT_TOKENS[r["src"]] * pad))


def count_tokens(reqs: list[dict], sdk, schema: dict) -> None:
    """Real input sizes from the free token counter. A full text over the limit is cut to fit, so none reaches the 5x price step."""
    from backend.app.extraction import anthropic_client as A

    def one(r: dict) -> None:
        for _ in range(4):
            r["tokens"] = int(sdk.messages.count_tokens(**A.count_params(r["prompt"], schema)).input_tokens)
            if r["tokens"] <= A.CHUNK_LIMIT_TOKENS:
                return
            keep = int(len(r["text"]) * 0.95 * A.CHUNK_LIMIT_TOKENS / r["tokens"])
            r["prompt"] = r["prompt"].replace(r["text"], r["text"][:keep])
            r["text"] = r["text"][:keep]
        raise SystemExit(f"{r['wid']}: still over {A.CHUNK_LIMIT_TOKENS} tokens after cutting; nothing was sent")
    with cf.ThreadPoolExecutor(6) as x:
        list(x.map(one, reqs))


def stage_spent() -> float:
    from backend.app.extraction import anthropic_money as M
    return sum(float(e["cost_usd"]) for e in M._entries() if str(e.get("stage", "")).startswith(STAGE))


def _state(run: str) -> tuple[Path, dict]:
    p = STATE / f"{run}.json"
    return p, (json.loads(p.read_text()) if p.exists() else {"slices": []})


def _collect(hb, sl: dict, by_key: dict, save, wait: bool, run: str) -> bool:
    """Collect one sent slice: money to the ledger once, then the gated values to disk. False while it is still running."""
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    t0 = time.time()
    while not (job := hb.poll(sl["batch"])).done:
        if not wait or time.time() - t0 > 6 * 3600:
            return False
        print(f"  waiting for the batch ({int((time.time() - t0) / 60)} min)...", flush=True)
        time.sleep(45)
    ids = {A._custom_id(k): k for k in sl["keys"]}
    res = hb.results_with_usage(job, key_of=lambda c: ids.get(c, c))
    if not sl.get("recorded"):
        sl["billed_usd"] = M.record_batch(res, stage=STAGE, model=A.cache_model_id())
        sl["recorded"] = True
        save()
    kept = withheld = 0
    bad = []
    for k, (raw, _u) in res.items():
        r = by_key.get(k)
        if not r:
            continue
        for s in r["slugs"]:
            try:
                withheld += SDS.store({**r, "slug": s}, raw, run=run, model=A.cache_model_id())
                kept += 1
            except Exception as ex:  # noqa: BLE001  one unreadable answer never loses the others
                bad.append(f"{r['wid']}: {type(ex).__name__}")
    sl.update(stored=True, returned=len(res), answered=sorted(res), kept=kept, withheld=withheld, unreadable=bad)
    save()
    return True


def pay(cap: float, run: str, wait: bool = True) -> dict:
    from backend.app.extraction import anthropic_client as A
    from backend.app.extraction import anthropic_money as M
    sp, st = _state(run)
    STATE.mkdir(parents=True, exist_ok=True)

    def save() -> None:
        tmp = sp.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=1))
        tmp.replace(sp)

    reqs = requests()
    by_key = {r["key"]: r for r in reqs}
    hb = A.AnthropicBatchClient(schema=A.flat_answer_schema(v3.FIELDS), effort=SDS.CFG["effort"])
    for sl in st["slices"]:
        if not sl.get("stored") and not _collect(hb, sl, by_key, save, wait, run):
            print("A batch is still running. Run the same command again to collect it; nothing is paid twice.")
            return st
    # a request the API failed is not billed and may be sent again; one that was answered never is
    sent = {k for sl in st["slices"] for k in sl["answered"]}
    # full texts first, so the money goes to the papers read in full
    left = sorted((r for r in reqs if r["key"] not in sent and not done(r)), key=lambda r: (r["src"] != "fulltext", r["wid"]))
    if left and not st.get("preflight"):
        M.guard(0.01, pay=True, cap_inr=cap * 84)
        pf = A.preflight_formats(hb._client(), {"studydesign": hb._schema})
        if billed := {f"{STAGE}_preflight|{k}": ("", u) for k, (_e, u) in pf.items() if u}:
            M.record_batch(billed, stage=f"{STAGE}_preflight", model=A.cache_model_id(), price_mult=2.0)
        if bad := {k: e for k, (e, _u) in pf.items() if e}:
            raise SystemExit(f"The answer format was refused, nothing was sent: {bad}")
        st["preflight"] = True
        save()
    if left:
        print(f"Counting the real size of {len(left)} papers (free)...", flush=True)
        count_tokens(left, hb._client(), hb._schema)
        print(f"Counted: at most about ${sum(map(cost_usd, left)):.2f} for what is left.", flush=True)
    while left:
        batch, room = [], min(cap - stage_spent(), M.remaining_usd())
        for r in left[:SLICE]:
            if sum(map(cost_usd, batch)) + cost_usd(r) > room:
                break
            batch.append(r)
        if not batch:
            st["stopped"] = f"cap: ${stage_spent():.3f} spent of ${cap:.2f}; {len(left)} papers not sent"
            save()
            print("Stopped at the cap.", st["stopped"])
            break
        M.guard(sum(map(cost_usd, batch)), pay=True, cap_inr=cap * 84)
        sl = {"batch": hb.submit({r["key"]: r["prompt"] for r in batch}, display_name=f"{STAGE}-{run}-{len(st['slices']) + 1}"),
              "keys": [r["key"] for r in batch]}
        st["slices"].append(sl)
        save()
        left = left[len(batch):]
        print(f"Sent {len(batch)} papers, {len(left)} left. Spent so far: ${stage_spent():.3f} of ${cap:.2f}.", flush=True)
        if not _collect(hb, sl, by_key, save, wait, run):
            print("Still running. Run the same command again to carry on; nothing is paid twice.")
            return st
    return st


def dry_run(cap: float) -> dict:
    from backend.app.extraction import anthropic_money as M
    reqs = requests()
    todo = [r for r in reqs if not done(r)]
    ft = [r for r in todo if r["src"] == "fulltext"]
    d = {"papers": len(reqs), "to_read": len(todo), "full_text": len(ft), "abstract": len(todo) - len(ft),
         "expected_usd": round(sum(cost_usd(r, 1.0) for r in todo), 3), "padded_usd": round(sum(map(cost_usd, todo)), 3),
         "largest_tokens": max((int(len(r["prompt"]) / CHARS_PER_TOKEN) for r in todo), default=0),
         "cut_for_length": sorted(r["wid"] for r in ft if len(r["text"]) >= MAX_TEXT_CHARS),
         "remaining_usd": round(M.remaining_usd(), 3), "stage_spent_usd": round(stage_spent(), 3), "cap_usd": cap}
    d["fits"] = d["stage_spent_usd"] + d["padded_usd"] <= cap and d["padded_usd"] <= d["remaining_usd"]
    out = REPO / "docs" / "runs" / "disagreement-papers-dryrun.md"
    out.write_text(f"# Study design for the papers behind the disagreements: free dry run ({dt.date.today().isoformat()})\n\n"
                   f"{SDS.CFG['model']}, {SDS.CFG['effort']} effort, prompt v3 ({v3.PROMPT_HASH}), validation gate on. Tokens counted "
                   f"from the real texts ({CHARS_PER_TOKEN} characters a token, on the high side); output padded x{PAD_OUT}.\n\n"
                   "| | |\n|:--|--:|\n" + "".join(f"| {k.replace('_', ' ')} | {', '.join(v) or 'none' if isinstance(v, list) else v} |\n" for k, v in d.items()))
    return d


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--fetch", action="store_true")
    m.add_argument("--dry-run", action="store_true")
    m.add_argument("--pay", action="store_true")
    ap.add_argument("--cap-usd", type=float, default=0.95)
    ap.add_argument("--run", default="2026-12-24")
    ap.add_argument("--no-wait", action="store_true", help="send or collect, then return instead of waiting for the batch")
    a = ap.parse_args(argv)
    if not 0 < a.cap_usd <= 0.95:
        raise SystemExit("--cap-usd must be above 0 and at most 0.95 (owner's cap, 2026-12-24)")
    if a.fetch:
        d = fetch()
        print({k: (len(v) if isinstance(v, list) else v) for k, v in d.items() if k not in ("results", "note")})
        return 0
    d = dry_run(a.cap_usd)
    print(f"{d['to_read']} papers to read: {d['full_text']} in full, {d['abstract']} from the abstract. "
          f"Expected ${d['expected_usd']:.2f}, at most about ${d['padded_usd']:.2f}; cap ${a.cap_usd:.2f}; account has ${d['remaining_usd']:.2f}.")
    if a.dry_run or not d["to_read"]:
        return 0
    if not os.environ.get("RESEARCHMAP_ANTHROPIC_KEY"):
        os.environ["RESEARCHMAP_ANTHROPIC_KEY"] = getpass.getpass("Anthropic key (typing is hidden, it is not saved): ").strip()
    st = pay(a.cap_usd, a.run, wait=not a.no_wait)
    sl = st["slices"]
    print(f"DONE: {sum(s.get('returned', 0) for s in sl)} papers read, {sum(s.get('withheld', 0) for s in sl)} values withheld by the gate, "
          f"${stage_spent():.3f} spent of ${a.cap_usd:.2f}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
