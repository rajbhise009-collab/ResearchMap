"""The page-view counter is never told the words in an address (frontend/lib/page-address.ts). Opens old ?q= and shared #q=
links on the built site (frontend/out) in a browser, with a stand-in for the counter's script that, like the real one, reports
location.href unless told otherwise."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from backend.tests.api.test_query_privacy import _free_port

REPO = Path(__file__).resolve().parents[3]
FRONTEND = REPO / "frontend"
OUT = FRONTEND / "out"
TYPED = ["zzqsecret", "kowalczyk"]
# Stands where the counter's script would: counts the page once its filter is set, and sends the way the real one does. What it
# sends goes to a small server of our own, not to an intercepted request: a click that opens another page must still be counted.
STAND_IN = """(() => { let before; const post = (e) => { e = before(e); if (e) fetch('SINK', { method: 'POST', mode: 'no-cors', keepalive: true, body: JSON.stringify(e) }); };
  window.va = (kind, x) => { if (kind === 'beforeSend') { before = x; post({ type: 'pageview', url: location.href }); }
    else if (kind === 'event') post({ type: 'event', url: location.href, payload: { name: x.name, data: x.data } }); }; })();"""


@pytest.fixture(scope="module")
def site():
    if not (OUT / "index.html").exists():
        pytest.skip("no production build (frontend/out); run `npm run build` first")
    sync = pytest.importorskip("playwright.sync_api")
    port = _free_port()
    srv = subprocess.Popen([sys.executable, str(REPO / "tools" / "qa" / "serve.py"), str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    for _ in range(40):
        try:
            urllib.request.urlopen(base + "/robots.txt", timeout=1)
            break
        except OSError:
            time.sleep(0.25)
    try:
        with sync.sync_playwright() as p:
            try:
                br = p.chromium.launch(args=["--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"])      # nothing leaves this machine
            except Exception as e:  # noqa: BLE001
                if "Executable doesn't exist" in str(e):
                    pytest.skip("Playwright's Chromium is not installed")
                raise
            yield br, base
            br.close()
    finally:
        srv.terminate()


def _page(br, base, listen_js: str | None):
    """A page whose counter is the stand-in, and the list of everything it is sent."""
    sent: list[dict] = []

    class Sink(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()

        def log_message(self, *a):
            pass
    sink = ThreadingHTTPServer(("127.0.0.1", 0), Sink)
    threading.Thread(target=sink.serve_forever, daemon=True).start()
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.on("close", lambda _: sink.shutdown())
    ctx.add_init_script("window.print = () => {};" + STAND_IN.replace("SINK", f"http://127.0.0.1:{sink.server_port}/"))
    if listen_js:
        ctx.add_init_script("(() => { const exports = {};" + listen_js + ";addEventListener('DOMContentLoaded', () => exports.listen((name, data) => window.va('event', { name, data }))); })();")
    return ctx, ctx.new_page(), sent


def _clean(sent):
    blob = json.dumps(sent).lower()
    assert not [w for w in [*TYPED, "@", "%40"] if w in blob], blob[:600]


@pytest.mark.parametrize("path, counted", [
    ("/?lib=ml-fairness&q=zzqsecret", "/?lib=ml-fairness"), ("/?lib=ml-fairness#q=zzqsecret", "/?lib=ml-fairness"),
    ("/papers/?q=zzqsecret&x=kowalczyk%40example.test", "/papers/"), ("/?lib=zzqsecret%20words", "/")])
def test_a_page_view_never_carries_words_from_an_address(site, path, counted):
    br, base = site
    ctx, pg, sent = _page(br, base, None)
    pg.goto(base + path, wait_until="networkidle")
    for _ in range(60):
        if sent:
            break
        pg.wait_for_timeout(50)
    ctx.close()
    assert sent and sent[0]["type"] == "pageview" and sent[0]["url"] == base + counted
    _clean(sent)
