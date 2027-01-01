"""What the page-view counter is told (frontend/lib/action-events.ts): never what somebody typed, never an email address, never
which paper or question an action was about. Every action is used on the built site (frontend/out) in a browser, with a stand-in
for the counter's script that treats addresses the way the real one does: it reports location.href unless told otherwise."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

from backend.tests.api.test_query_privacy import _free_port

REPO = Path(__file__).resolve().parents[3]
FRONTEND = REPO / "frontend"
OUT = FRONTEND / "out"
TYPED = ["zzqsecret", "kowalczyk"]
ACTIONS = {"next_step_clicked", "library_opened", "question_opened", "source_paper_clicked", "search_used", "idea_check_used", "exported",
           "shared", "updates_form_sent"}
KINDS = {"home", "paper", "question", "topic", "library", "idea check", "questions", "papers", "explore", "results", "saved", "updates", "other"}
STAND_IN = """(() => { let before = (e) => e; const post = (e) => { e = before(e); if (e) fetch('/_vercel/insights/' + e.type, { method: 'POST', keepalive: true, body: JSON.stringify(e) }); };
  window.va = (kind, x) => { if (kind === 'beforeSend') before = x; else if (kind === 'event') post({ type: 'event', url: location.href, payload: x }); };
  (window.vaq || []).forEach((a) => window.va(...a)); post({ type: 'pageview', url: location.href }); })();"""


@pytest.fixture(scope="module")
def module_js():
    if not shutil.which("node") or not (FRONTEND / "node_modules" / "typescript").exists():
        pytest.skip("needs node and the frontend's TypeScript compiler")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(FRONTEND / "node_modules" / ".bin" / "tsc"), "lib/action-events.ts", "--outDir", tmp, "--module", "commonjs", "--target", "es2020",
                        "--skipLibCheck"], cwd=FRONTEND, check=True, capture_output=True, timeout=180)
        return (Path(tmp) / "action-events.js").read_text()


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
                br = p.chromium.launch()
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
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.print = () => {};")
    if listen_js:
        ctx.add_init_script("(() => { const exports = {};" + listen_js + ";addEventListener('DOMContentLoaded', () => exports.listen((name, data) => window.va && window.va('event', { name, data }))); })();")

    def route(r):
        u = r.request.url
        if u.endswith("/_vercel/insights/script.js"):
            return r.fulfill(body=STAND_IN, content_type="text/javascript")
        if "/_vercel/insights/" in u:
            sent.append(json.loads(r.request.post_data))
            return r.fulfill(body="ok")
        return r.continue_() if u.startswith(base) else r.fulfill(body="ok", content_type="text/html")
    ctx.route("**/*", route)
    return ctx, ctx.new_page(), sent


def _clean(sent):
    blob = json.dumps(sent).lower()
    assert not [w for w in [*TYPED, "@", "%40"] if w in blob], blob[:600]


def test_every_action_is_counted_by_name_only(site, module_js):
    br, base = site
    ctx, pg, sent = _page(br, base, module_js)
    record = json.loads((OUT / "data" / "questions" / "index.json").read_text())["items"][0]["qid"]

    def visit(path):
        pg.goto(base + path, wait_until="networkidle")
        pg.wait_for_function("() => !!window.va")

    def act(name, do):
        n = len(sent)
        do()
        for _ in range(40):
            if len(sent) > n and any(e["type"] == "event" for e in sent[n:]):
                break
            pg.wait_for_timeout(50)
        got = [e["payload"]["name"] for e in sent[n:] if e["type"] == "event"]
        assert got == [name], (name, got, pg.url)

    topic = sorted(d.name for d in (OUT / "topics").iterdir() if d.is_dir())[0]
    visit(f"/topics/{topic}/")
    act("next_step_clicked", lambda: pg.locator(".first-step-go").click())
    visit(f"/topics/{topic}/")
    pg.fill(".updates-form input[type=email]", "kowalczyk@example.test")
    act("updates_form_sent", lambda: pg.locator(".updates-form button").click())
    visit(f"/q/{record}/")
    act("shared", lambda: pg.locator(".rec-actions [data-act=shared]").click())
    act("exported", lambda: pg.locator(".rec-actions [data-act=exported]").first.click())
    act("source_paper_clicked", lambda: pg.locator("main a[href*='doi.org/']").first.click(modifiers=["Alt"]))
    visit("/questions/")
    act("question_opened", lambda: pg.locator("main a[href^='/q/']").first.click())
    visit("/library/")
    act("library_opened", lambda: pg.locator("main a[href^='/library/']").first.click())
    visit("/?lib=ml-fairness")
    pg.fill("#ask-input", "zzqsecret parity")
    act("search_used", lambda: pg.press("#ask-input", "Enter"))
    visit("/briefs/")
    pg.fill("#idea-text", "Does zzqsecret training restore self-control after ego depletion, asks Kowalczyk")
    act("idea_check_used", lambda: pg.get_by_role("button", name="Check this idea").click())
    ctx.close()

    events = [e for e in sent if e["type"] == "event"]
    assert {e["payload"]["name"] for e in events} == ACTIONS
    for e in events:
        assert set(e["payload"]) == {"name", "data"} and set(e["payload"]["data"]) <= {"page", "library"}, e
        assert e["payload"]["data"]["page"] in KINDS
        assert e["url"] == f"{base}/", e                                  # no page address: not which paper, not which question
    assert next(e for e in events if e["payload"]["name"] == "library_opened")["payload"]["data"]["library"]
    _clean(sent)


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


def test_the_switch_the_site_and_the_privacy_page_agree(site):
    """Off: nothing but page views, and the privacy page promises no more. On: it says what is counted."""
    on = bool(json.loads((FRONTEND / "site.config.json").read_text()).get("actionEvents"))
    br, base = site
    ctx, pg, sent = _page(br, base, None)
    pg.goto(base + "/library/", wait_until="networkidle")
    pg.wait_for_function("() => !!window.va")
    pg.wait_for_timeout(800)
    pg.locator("main a[href^='/library/']").first.click()
    pg.wait_for_timeout(600)
    ctx.close()
    assert any(e["type"] == "event" for e in sent) == on
    assert ("A few actions, through the same service." in (OUT / "privacy" / "index.html").read_text()) == on
