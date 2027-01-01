"""What the page-view counter is told (frontend/lib/action-events.ts): never what somebody typed, never an email address, never
which paper or question an action was about. Every action is used on the built site (frontend/out) in a browser, with a stand-in
for the counter's script that treats addresses the way the real one does: it reports location.href unless told otherwise."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from backend.tests.api.test_page_address import _clean, _page, site  # noqa: F401  (site is a fixture)

REPO = Path(__file__).resolve().parents[3]
FRONTEND = REPO / "frontend"
ON = bool(json.loads((FRONTEND / "site.config.json").read_text()).get("actionEvents"))
OUT = FRONTEND / "out"
ACTIONS = {"next_step_clicked", "library_opened", "question_opened", "source_paper_clicked", "search_used", "idea_check_used", "exported",
           "shared", "updates_form_sent"}
KINDS = {"home", "paper", "question", "topic", "library", "idea check", "questions", "papers", "explore", "results", "saved", "updates", "other"}


@pytest.fixture(scope="module")
def module_js():
    if not shutil.which("node") or not (FRONTEND / "node_modules" / "typescript").exists():
        pytest.skip("needs node and the frontend's TypeScript compiler")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(FRONTEND / "node_modules" / ".bin" / "tsc"), "lib/action-events.ts", "--outDir", tmp, "--module", "commonjs", "--target", "es2020",
                        "--skipLibCheck"], cwd=FRONTEND, check=True, capture_output=True, timeout=180)
        js = (Path(tmp) / "action-events.js").read_text()
        return js.replace('require("./page-address")', "{ SLUG: /^[a-z0-9-]{1,60}$/ }")


def test_every_action_is_counted_by_name_only(site, module_js):
    br, base = site
    ctx, pg, sent = _page(br, base, None if ON else module_js)      # switched on, the site listens by itself
    record = json.loads((OUT / "data" / "questions" / "index.json").read_text())["items"][0]["qid"]

    def visit(path):
        sent.append({"type": "visit"})
        pg.goto(base + path, wait_until="networkidle")
        for _ in range(100):                                              # the counter and the listener are up
            if sent and sent[-1]["type"] == "pageview":
                break
            pg.wait_for_timeout(50)
        pg.wait_for_timeout(300)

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
    # last: the form leaves for the mailing service, which cannot be reached from here
    visit(f"/topics/{topic}/")
    pg.fill(".updates-form input[type=email]", "kowalczyk@example.test")
    act("updates_form_sent", lambda: pg.locator(".updates-form button").click())
    ctx.close()

    sent = [e for e in sent if e["type"] != "visit"]
    events = [e for e in sent if e["type"] == "event"]
    assert {e["payload"]["name"] for e in events} == ACTIONS
    for e in events:
        assert set(e["payload"]) == {"name", "data"} and set(e["payload"]["data"]) <= {"page", "library"}, e      # two facts at most
        assert e["payload"]["data"]["page"] in KINDS
        assert e["url"] == f"{base}/", e                                  # no page address: not which paper, not which question
    assert next(e for e in events if e["payload"]["name"] == "library_opened")["payload"]["data"]["library"]
    _clean(sent)


def test_the_switch_the_site_and_the_privacy_page_agree(site):
    """Off: nothing but page views, and the privacy page promises no more. On: it says what is counted."""
    br, base = site
    ctx, pg, sent = _page(br, base, None)
    pg.goto(base + "/library/", wait_until="networkidle")
    pg.wait_for_timeout(800)
    pg.locator("main a[href^='/library/']").first.click()
    pg.wait_for_timeout(600)
    ctx.close()
    assert any(e["type"] == "event" for e in sent) == ON
    assert ("A few actions, through the same service." in (OUT / "privacy" / "index.html").read_text()) == ON
