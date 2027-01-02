"""Application claims guard (tools/claims/guard.py): until 2027-05-31 nothing
a reviewer could check on research-map.com may break, disappear or
become untrue. The repo keeps only URLs and expected text."""
from __future__ import annotations

import http.server
import importlib.util
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "grow"))


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


g = _load(REPO / "tools" / "claims" / "guard.py", "claims_guard")

PAGE = """<html><head><title>t</title><script>var x="Diet and all-cause mortality (1 papers)"</script></head>
<body><main id="m" class="doc wide"><h1>Find research questions</h1>
<p>Language-model reliability (<!-- -->113<!-- --> papers)</p>
<p>Diet and all-cause mortality ( 107 papers)</p><p>It is &quot;not&quot; validated.</p>
<p>1,204 claims</p></main></body></html>"""


# ---- expectations ---------------------------------------------------------

def test_parse_every_kind():
    assert g.parse_expect("text: Hello") == g.Expect("text", "Hello")
    assert g.parse_expect("Hello there") == g.Expect("text", "Hello there")
    assert g.parse_expect("element: main.doc").kind == "element"
    e = g.parse_expect("count >= 1,000: {n} claims")
    assert (e.kind, e.minimum, e.arg) == ("count", 1000, "{n} claims")
    e = g.parse_expect("total >= 5: json libraries[*].slug")
    assert (e.kind, e.minimum, e.json_path) == ("total", 5, "libraries[*].slug")
    for bad in ("", "count >= 3: no placeholder", "count > 3: {n}", "element: div > p"):
        with pytest.raises(ValueError):
            g.parse_expect(bad)


def test_text_is_whitespace_and_bracket_flexible_and_ignores_scripts():
    assert g.evaluate(g.parse_expect("text: Language-model reliability (113 papers)"), PAGE)[0]
    assert g.evaluate(g.parse_expect('It is "not" validated.'), PAGE)[0]        # entities decoded
    ok, why = g.evaluate(g.parse_expect("text: It is validated."), PAGE)
    assert not ok and "not found" in why
    # text inside <script> is not visible text
    assert not g.evaluate(g.parse_expect("count >= 1: Diet and all-cause mortality ({n} papers)"),
                          PAGE.replace("( 107 papers)", ""))[0]


def test_elements():
    for sel in ("main", "#m", ".doc", "main.wide", "h1"):
        assert g.evaluate(g.parse_expect(f"element: {sel}"), PAGE)[0], sel
    assert not g.evaluate(g.parse_expect("element: nav"), PAGE)[0]
    assert not g.evaluate(g.parse_expect("element: main.narrow"), PAGE)[0]


def test_counts_may_grow_never_shrink_or_vanish():
    e = g.parse_expect("count >= 113: Language-model reliability ({n} papers)")
    assert g.evaluate(e, PAGE)[0]
    assert g.evaluate(e, PAGE.replace("113", "140"))[0]                          # grew: fine
    ok, why = g.evaluate(e, PAGE.replace("113", "112"))
    assert not ok and "112" in why                                              # shrank
    ok, why = g.evaluate(e, PAGE.replace("Language-model reliability", "Something else"))
    assert not ok and "vanished" in why                                         # gone
    assert g.evaluate(g.parse_expect("count >= 1200: {n} claims"), PAGE)[0]      # 1,204


def test_totals_add_up_every_match():
    e = g.parse_expect("total >= 220: ({n} papers)")
    ok, why = g.evaluate(e, PAGE)
    assert ok and "220" in why                                                  # 113 + 107
    assert not g.evaluate(g.parse_expect("total >= 221: ({n} papers)"), PAGE)[0]


def test_json_paths():
    body = json.dumps({"libraries": [{"slug": "a", "papers": 3, "b": None}, {"slug": "b", "papers": 4, "b": "x"}]})
    assert g.evaluate(g.parse_expect("total >= 7: json libraries[*].papers"), body)[0]
    assert not g.evaluate(g.parse_expect("total >= 8: json libraries[*].papers"), body)[0]
    assert g.evaluate(g.parse_expect("count >= 3: json libraries[0].papers"), body)[0]
    assert g.evaluate(g.parse_expect("total >= 2: json libraries[*].slug"), body)[0]      # counted
    assert g.evaluate(g.parse_expect("total >= 2: json libraries[*].b"), body)[0]         # empty values counted
    ok, why = g.evaluate(g.parse_expect("total >= 1: json libraries[*].gone"), body)
    assert not ok and "vanished" in why
    assert not g.evaluate(g.parse_expect("total >= 1: json x"), "<html>")[0]


# ---- the private list and what reaches the repo ----------------------------

PRIVATE = """# notes
| claim | URL | expected |
|---|---|---|
| PRIVATE WORDING read by X Org | https://www.research-map.com/about/ | text: It is not validated. |
| 500+ papers \\| five libraries | https://research-map.com/about/ | total >= 500: ({n} papers) |
| half row | https://www.research-map.com/ | |
| Library page | https://www.research-map.com/library/?lib=ml-fairness | element: main |
"""


def test_only_url_and_expected_text_reach_the_repo():
    rows = g.parse_private_md(PRIVATE)
    assert [r["claim"] for r in rows] == ["PRIVATE WORDING read by X Org", "500+ papers | five libraries",
                                         "Library page"]
    repo = g.to_repo(rows)
    assert [c["url"] for c in repo["claims"]] == ["/about/", "/about/", "/library/?lib=ml-fairness"]
    assert all(set(c) == {"id", "url", "expect"} for c in repo["claims"])
    assert "X Org" not in json.dumps(repo) and "five libraries" not in json.dumps(repo)
    with pytest.raises(ValueError):
        g.to_repo([{"claim": "x", "url": "https://example.com/", "expect": "text: a"}])
    with pytest.raises(ValueError):
        g.to_repo([{"claim": "x", "url": "/", "expect": "count >= 3: nothing"}])


def test_the_committed_claims_file_holds_no_claim_wording():
    data = json.loads((REPO / "config" / "application-claims.json").read_text())
    claims = g.load_claims()
    assert claims and set(data) == {"note", "claims"}
    for c in claims:
        assert set(c) == {"id", "url", "expect"} and c["url"].startswith("/")
    low = json.dumps(claims).lower()
    for word in ("universit", "college", "admission", "applicant", "ucas", "common app", "essay", "personal statement"):
        assert word not in low, word


def test_sync_check_reports_a_stale_repo_file(tmp_path, monkeypatch):
    p = tmp_path / "claims.md"
    p.write_text(PRIVATE)
    monkeypatch.setattr(g, "CONFIG", tmp_path / "out.json")
    assert g.main(["sync", "--private", str(p), "--check"]) == 1
    assert g.main(["sync", "--private", str(p)]) == 0
    assert g.main(["sync", "--private", str(p), "--check"]) == 0
    assert "X Org" not in (tmp_path / "out.json").read_text()
    assert g.main(["sync", "--private", str(tmp_path / "missing.md")]) == 2


# ---- against a server -------------------------------------------------------

class _H(http.server.BaseHTTPRequestHandler):
    routes: dict = {}

    def do_GET(self):  # noqa: N802
        st, body, loc = self.routes.get(self.path, (404, "nope", ""))
        self.send_response(st)
        if loc:
            self.send_header("Location", loc)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    yield base
    srv.shutdown()


def test_claims_against_a_server(server, monkeypatch):
    _H.routes = {"/about/": (200, PAGE, ""), "/data/f.json": (200, json.dumps({"n": [1, 2]}), "")}
    claims = [{"id": "c01", "url": "/about/", "expect": "count >= 100: Language-model reliability ({n} papers)"},
              {"id": "c02", "url": "https://www.research-map.com/data/f.json", "expect": "total >= 3: json n[*]"},
              {"id": "c03", "url": "/gone/", "expect": "text: anything"}]
    res = g.check_claims(server, claims)
    assert [r["ok"] for r in res] == [True, True, False]
    assert "did not load" in res[2]["detail"] and "404" in res[2]["detail"]


def test_frozen_urls_resolve_200_or_one_redirect_to_the_canonical_host(server):
    _H.routes = {"/a/": (200, "ok", ""), "/b": (308, "", "/b/"), "/b/": (200, "ok", ""),
                 "/c/": (308, "", "/d/"), "/d/": (308, "", "/a/"),
                 "/e/": (301, "", "https://elsewhere.example/e/")}
    ok = lambda p: g.check_url("https://www.research-map.com" + p, server)[0]  # noqa: E731
    assert ok("/a/") and ok("/b")
    assert not ok("/c/")                         # two redirects
    assert not ok("/e/")                         # another host
    assert not ok("/missing/")
    res = g.check_sitemap(server, ["https://www.research-map.com/a/", "https://www.research-map.com/missing/"])
    assert [r["ok"] for r in res] == [True, False]


def test_check_opens_one_application_issue_and_closes_it_on_a_pass(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GROW_ISSUE_DIR", str(tmp_path))
    fx = tmp_path / "claims.json"
    fx.write_text(json.dumps({"note": "", "claims": [{"id": "c01", "url": "/about/", "expect": "text: It is"}]}))
    monkeypatch.setattr(g, "CONFIG", fx)
    sm = tmp_path / "sm.txt"
    sm.write_text("# frozen\nhttps://www.research-map.com/about/\n")
    monkeypatch.setattr(g, "SITEMAP_FIXTURE", sm)
    monkeypatch.setattr(g, "load_claims", lambda path=fx: json.loads(fx.read_text())["claims"])
    monkeypatch.setattr(g, "frozen_urls", lambda path=sm: ["https://www.research-map.com/about/"])
    _H.routes = {"/": (200, "home", ""), "/about/": (200, "<p>Gone</p>", "")}
    assert g.main(["check", server, "--issue", "--sitemap"]) == 1
    issue = json.loads((tmp_path / (g.ISSUE_TITLE.replace(" ", "-") + ".json")).read_text())
    assert issue["state"] == "open" and "application" in issue["labels"]
    assert g.main(["check", server, "--issue", "--sitemap"]) == 1
    issue = json.loads((tmp_path / (g.ISSUE_TITLE.replace(" ", "-") + ".json")).read_text())
    assert issue["updates"] == 2 and len(list(tmp_path.glob("Application*.json"))) == 1   # ONE Issue
    _H.routes["/about/"] = (200, "<p>It is</p>", "")
    assert g.main(["check", server, "--issue", "--sitemap", "--no-close"]) == 0
    assert json.loads((tmp_path / (g.ISSUE_TITLE.replace(" ", "-") + ".json")).read_text())["state"] == "open"
    assert g.main(["check", server, "--issue", "--sitemap"]) == 0
    assert json.loads((tmp_path / (g.ISSUE_TITLE.replace(" ", "-") + ".json")).read_text())["state"] == "closed"
    _H.routes.pop("/")                                       # site down: frozen URLs not hammered
    assert g.main(["check", server, "--sitemap"]) == 1


def test_the_frozen_urls_are_spread_over_the_week_and_none_is_left_out():
    urls = g.frozen_urls()
    parts = [g.todays(urls, d) for d in range(6)]
    assert sorted(u for p in parts for u in p) == sorted(urls) and max(map(len, parts)) <= len(urls) // 6 + 1
    assert g.todays(urls, 6) == urls


def test_while_its_issue_is_open_every_frozen_url_is_checked(server, monkeypatch, tmp_path):
    """Otherwise a day whose sixth is fine would close the Issue of a day whose sixth was not."""
    monkeypatch.setenv("GROW_ISSUE_DIR", str(tmp_path))
    asked = []
    monkeypatch.setattr(g, "check_sitemap", lambda base, urls, **k: asked.append(len(urls)) or [])
    monkeypatch.setattr(g.time, "gmtime", lambda *a: type("T", (), {"tm_wday": 2})())
    _H.routes["/"] = (200, "<p>home</p>", "")
    g.main(["check", server, "--sitemap", "--spread"])
    import issues
    issues.upsert(g.ISSUE_TITLE, "x", [])
    g.main(["check", server, "--sitemap", "--spread"])
    assert asked == [len(g.todays(g.frozen_urls(), 2)), len(g.frozen_urls())]


# ---- wiring ------------------------------------------------------------------

def test_daily_health_runs_the_guard_as_its_own_job():
    """Its own job: it runs whatever the site checks found, needs no browser,
    keeps its own Issue, and closes it on a pass (no --no-close)."""
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "daily-health.yml").read_text())
    job = wf["jobs"]["claims"]
    assert job["needs"] == "slot" and "health" not in str(job.get("needs"))
    assert job["if"] == "needs.slot.outputs.run == 'true'"
    run = " ".join(s.get("run") or "" for s in job["steps"])
    assert "tools/claims/guard.py check" in run and "--sitemap" in run and "--issue" in run
    assert "--no-close" not in run and "playwright" not in run
    assert wf["permissions"]["issues"] == "write"
    assert any("tools/grow/health.py" in (s.get("run") or "") for s in wf["jobs"]["health"]["steps"])


def test_weekly_grow_has_the_claims_publish_gate(monkeypatch):
    import run_weekly as rw
    seen = []

    def fake_sh(cmd, **kw):
        seen.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(rw, "sh", fake_sh)
    monkeypatch.setattr(rw, "_serve", lambda fn: fn("http://127.0.0.1:1"))   # browser gates only
    monkeypatch.setattr(rw, "browser_ok", lambda: True)
    monkeypatch.setattr(rw, "MOCK", False)
    res = rw.gates()
    names = [r["gate"] for r in res]
    assert rw.CLAIMS_GATE in names and all(r["ok"] for r in res)
    guard = next(c for c in seen if "tools/claims/guard.py" in c)
    assert guard[2] == "check-build" and "--issue" in guard and guard[3].endswith("frontend/out")
    # a failing guard fails the gate; a failed build never runs it
    monkeypatch.setattr(rw, "sh", lambda cmd, **kw: subprocess.CompletedProcess(
        cmd, 1 if "tools/claims/guard.py" in cmd else 0, "  FAIL  c01 /about/", ""))
    bad = next(r for r in rw.gates() if r["gate"] == rw.CLAIMS_GATE)
    assert not bad["ok"] and "FAIL  c01" in bad["tail"]
    assert not rw.claims_gate(False)["ok"]


def test_check_build_reads_the_static_export(tmp_path, monkeypatch):
    monkeypatch.setenv("GROW_ISSUE_DIR", str(tmp_path / "issues"))
    out = tmp_path / "out"
    (out / "about").mkdir(parents=True)
    (out / "index.html").write_text("<main>home</main>")
    (out / "about" / "index.html").write_text(PAGE)
    fx = tmp_path / "claims.json"
    fx.write_text(json.dumps({"note": "", "claims": [
        {"id": "c01", "url": "/about/", "expect": "total >= 220: ({n} papers)"},
        {"id": "c02", "url": "/", "expect": "element: main"}]}))
    monkeypatch.setattr(g, "load_claims", lambda path=fx: json.loads(fx.read_text())["claims"])
    urls = ["https://www.research-map.com/", "https://www.research-map.com/about/"]
    monkeypatch.setattr(g, "frozen_urls", lambda path=None: list(urls))
    assert g.main(["check-build", str(out), "--issue"]) == 0
    assert not (tmp_path / "issues").exists()                     # a pass opens nothing
    urls.append("https://www.research-map.com/paper/W1/")         # a frozen URL gone from the build
    assert g.main(["check-build", str(out), "--issue"]) == 1
    it = json.loads(next((tmp_path / "issues").glob("Application*.json")).read_text())
    assert it["state"] == "open" and "/paper/W1/" in it["body"] and "application" in it["labels"]
    urls.pop()
    (out / "about" / "index.html").write_text(PAGE.replace("107", "106"))     # a count shrank
    assert g.main(["check-build", str(out)]) == 1
    assert g.main(["check-build", str(tmp_path / "nothing")]) == 1


def test_the_issue_names_the_claim_that_fell_below_its_number(tmp_path, monkeypatch):
    """A headline total below a claimed number fails, and the Issue says
    which claim (cNN = row NN of the private list) and what it needs."""
    monkeypatch.setenv("GROW_ISSUE_DIR", str(tmp_path / "issues"))
    out = tmp_path / "out"
    (out / "about").mkdir(parents=True)
    (out / "index.html").write_text("<main>home</main>")
    (out / "about" / "index.html").write_text(PAGE.replace("( 107 papers)", "( 6 papers)"))   # 119 < 220
    claims = [{"id": "c01", "url": "/", "expect": "element: main"},
              {"id": "c02", "url": "/about/", "expect": "total >= 220: ({n} papers)"}]
    monkeypatch.setattr(g, "load_claims", lambda path=None: claims)
    monkeypatch.setattr(g, "frozen_urls", lambda path=None: [])
    assert g.main(["check-build", str(out), "--issue"]) == 1
    body = json.loads(next((tmp_path / "issues").glob("Application*.json")).read_text())["body"]
    head = body.split("**Application claims check failed**")[0]
    assert "row NN of the private list" in head and "c02  /about/  total >= 220" in head and "119" in head
    assert "c01" not in head
