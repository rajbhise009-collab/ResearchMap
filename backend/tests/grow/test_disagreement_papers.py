"""The paid command for the disagreement papers: hard cap, resumable, nothing paid twice, one read for two libraries."""
import json

import pytest

from backend.app.extraction import anthropic_client as A
from backend.app.extraction import anthropic_money as M
from backend.app.studydesign import v3
from tools.launch import disagreement_papers as D

TEXT = "We randomly assigned 40 adults to two groups. " * 40


def _req(n, src="abstract", slugs=("lib",)):
    return {"key": f"SD|W{n}|{src}", "paper_id": f"openalex:W{n}", "wid": f"W{n}", "slugs": list(slugs), "src": src,
            "text": TEXT, "prompt": "p" * 6600}


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setenv("RM_ANTHROPIC_LEDGER_PATH", str(tmp_path / "ledger.json"))
    monkeypatch.setattr(D, "STATE", tmp_path / "state")
    monkeypatch.setattr(D.SDS, "SD_DIR", tmp_path / "sd")
    monkeypatch.setattr(D.SDS, "REPO", tmp_path)
    monkeypatch.setattr(A, "preflight_formats", lambda c, s: {k: (None, None) for k in s})
    w = {"sent": [], "running": False, "fail": set(), "reqs": [], "out": 1000}
    monkeypatch.setattr(D, "requests", lambda: w["reqs"])
    monkeypatch.setattr(D, "count_tokens", lambda reqs, sdk, schema: [r.update(tokens=2000) for r in reqs])
    ans = {f: {"value": "not reported", "source_sentence": "not reported"} for f in v3.FIELDS}
    ans["sample_size"] = {"value": 40, "source_sentence": "We randomly assigned 40 adults to two groups."}

    class HB:
        def __init__(self, **k):
            self._schema = k["schema"]

        def _client(self):
            return None

        def submit(self, reqs, display_name):
            w["sent"].append(sorted(reqs))
            return f"b{len(w['sent'])}"

        def poll(self, bid):
            return type("J", (), {"done": not w["running"], "bid": bid})()

        def results_with_usage(self, job, key_of=None):
            return {k: (json.dumps(ans), {"input_tokens": 2000, "output_tokens": w["out"]})
                    for k in w["sent"][int(job.bid[1:]) - 1] if k not in w["fail"]}

    monkeypatch.setattr(A, "AnthropicBatchClient", HB)
    return w


def test_reads_each_paper_once_and_stores_it_for_both_libraries(world, tmp_path):
    world["reqs"] = [_req(1, slugs=("a", "b")), _req(2)]
    D.pay(0.95, "r")
    D.pay(0.95, "r")
    assert world["sent"] == [["SD|W1|abstract", "SD|W2|abstract"]]
    assert len(json.loads((tmp_path / "ledger.json").read_text())["entries"]) == 2
    for lib in ("a", "b"):
        d = json.loads((tmp_path / "sd" / lib / "W1.json").read_text())
        assert d["fields"]["sample_size"]["value"] == 40 and d["input_source"] == "abstract"


def test_a_running_batch_is_collected_later_never_sent_again(world):
    world["reqs"], world["running"] = [_req(1)], True
    D.pay(0.95, "r", wait=False)
    D.pay(0.95, "r", wait=False)
    assert len(world["sent"]) == 1 and D.stage_spent() == 0
    world["running"] = False
    D.pay(0.95, "r")
    assert len(world["sent"]) == 1 and D.stage_spent() > 0


def test_a_failed_request_is_sent_again(world):
    world["reqs"], world["fail"] = [_req(1), _req(2)], {"SD|W2|abstract"}
    D.pay(0.95, "r")
    world["fail"] = set()
    D.pay(0.95, "r")
    assert world["sent"][1] == ["SD|W2|abstract"]


def test_the_cap_holds_across_slices_and_runs(world):
    world["reqs"], world["out"] = [_req(n) for n in range(400)], 2250           # every answer as long as the padding allows
    cap = 0.05
    st = D.pay(cap, "r")
    assert 0 < D.stage_spent() <= cap and "cap" in st["stopped"]
    n = len(world["sent"])
    D.pay(cap, "r")
    assert len(world["sent"]) == n and D.stage_spent() <= cap


def test_the_owner_cap_cannot_be_raised():
    with pytest.raises(SystemExit, match="0.95"):
        D.main(["--pay", "--cap-usd", "2"])


def test_a_different_document_is_refused():
    a = " ".join(f"word{chr(97 + i % 26)}{chr(97 + i // 26)}xx" for i in range(60))
    assert D.is_the_paper("Ego depletion replication project\n" + a, "Ego Depletion Replication Project", "")
    assert not D.is_the_paper("Subscribe to our journal. Cookies policy and terms." * 50, "Ego Depletion Replication Project", a)


def test_references_are_dropped_but_the_paper_is_kept():
    body = "Results. " * 500
    assert D.trim_references(body + "\nReferences\nSmith 1999. " * 1 + "x " * 300).strip() == body.strip()
    assert D.trim_references("Intro\nReferences\n" + body) == "Intro\nReferences\n" + body


def test_real_sizes_are_counted_and_a_long_paper_is_cut_below_the_price_step():
    class Sdk:
        class messages:  # noqa: N801
            @staticmethod
            def count_tokens(**p):
                return type("C", (), {"input_tokens": len(p["messages"][0]["content"])})()   # one token a character: dense text
    r = {"wid": "W1", "text": "x" * 250_000, "prompt": "head " + "x" * 250_000, "src": "fulltext"}
    D.count_tokens([r], Sdk, {"type": "object"})
    assert r["tokens"] <= A.CHUNK_LIMIT_TOKENS and r["prompt"] == "head " + r["text"]


@pytest.fixture
def local_site():
    import http.server
    import threading
    hits = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            hits.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_port, hits
    srv.shutdown()


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "[::1]", "169.254.169.254", "10.0.0.5", "\u24db\u24de\u24d2\u24d0\u24db\u24d7\u24de\u24e2\u24e3"])
def test_a_private_address_is_never_connected_to(local_site, host):
    import httpx
    port, hits = local_site
    with D.public_client(timeout=3) as c, pytest.raises((httpx.TransportError, httpx.InvalidURL)):
        c.get(f"http://{host}:{port}/x.pdf")
    assert hits == []


def test_the_address_checked_is_the_address_connected_to(local_site, monkeypatch):
    """A name that answers public first and private later (DNS rebinding) is looked up once, and that answer is used."""
    import httpcore
    import httpx
    import socket
    port, hits = local_site
    answers, opened = [["93.184.215.14"], ["127.0.0.1"]], []
    monkeypatch.setattr(socket, "getaddrinfo", lambda h, p, *a, **k: [(2, 1, 6, "", (x, p)) for x in answers.pop(0)])

    def connect(self, host, port, **k):
        opened.append(host)
        raise httpcore.ConnectError("test stops here")
    monkeypatch.setattr(httpcore.SyncBackend, "connect_tcp", connect)
    with D.public_client(timeout=3) as c, pytest.raises(httpx.ConnectError):
        c.get(f"http://rebind.test:{port}/x.pdf")
    assert opened == ["93.184.215.14"] and hits == []


def _client(serve):
    import httpx
    return httpx.Client(transport=httpx.MockTransport(serve))


def test_downloads_are_bounded(monkeypatch):
    import httpx
    big = b"<html>" + b"a" * 5_000_000

    def serve(req):
        p = req.url.path
        if p == "/loop":
            return httpx.Response(302, headers={"location": "/loop"})
        if p == "/zip":
            return httpx.Response(200, headers={"content-encoding": "gzip"}, stream=httpx.ByteStream(b"x"))
        return httpx.Response(200, stream=httpx.ByteStream(big if p == "/page" else b"%PDF" + b"0" * 2000))
    with _client(serve) as c:
        assert D._get(c, "https://x.test/loop") is None                      # endless redirects
        assert D._get(c, "https://x.test/zip") is None                       # compressed although asked not to
        assert D._get(c, "https://x.test/pdf", limit=1000) is None           # over the size limit
        assert D._get(c, "https://x.test/pdf")[1][:4] == b"%PDF"
        assert D._get(c, "https://x.test/page", limit=len(big)) is not None  # a page is not a PDF: only its head is needed


def test_the_pdf_link_is_read_from_the_page_head_quickly():
    import time as T
    assert D._pdf_link('<head><META content="/a.pdf" NAME="citation_pdf_url"></head>') == "/a.pdf"
    t0 = T.time()
    assert D._pdf_link("<meta" * 400_000) is None
    assert T.time() - t0 < 3


def test_a_wrong_pubmed_central_link_never_stores_another_paper(monkeypatch):
    from backend.app.ingestion import fulltext, oa_fulltext
    stored = []
    monkeypatch.setattr(fulltext, "store_fulltext", lambda pid, text: stored.append(pid))
    monkeypatch.setattr(fulltext, "load_cached_fulltext", lambda pid: None)
    monkeypatch.setattr(oa_fulltext, "_epmc_fulltext", lambda doi, client: None)
    monkeypatch.setattr(D, "_pmc_text", lambda rec, client: "Another article about soil bacteria. " * 300)
    got = D.fetch_one("W1", {"title": "Ego depletion replication project", "doi": "10.1/x", "abstract": ""}, {}, None)
    assert not got["ok"] and "a different document" in got["why"] and stored == []


def test_only_a_real_pubmed_central_address_gives_an_article_number(monkeypatch):
    asked = []
    monkeypatch.setattr(D, "_get", lambda c, url: asked.append(url))
    for u in ("https://evil.test/ncbi.nlm.nih.gov/articles/PMC1", "https://ncbi.nlm.nih.gov.evil.test/articles/PMC1"):
        D._pmc_text({"locations": [{"landing_page_url": u}]}, None)
    assert asked == []
    D._pmc_text({"locations": [{"landing_page_url": "https://www.ncbi.nlm.nih.gov/pmc/articles/7012345"}]}, None)
    assert len(asked) == 1 and "id=7012345&" in asked[0]
