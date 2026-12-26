"""tools/live-check.py against a local mock HTTP server: a healthy site
passes (analytics 404 is only a warning); a missing security header, a
foreign canonical host, or a broken og:image each fail. The old
*.vercel.app host passes when it redirects to the site or serves it with
the site's canonical host, and fails when it claims its own."""

from __future__ import annotations

import importlib.util
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("live_check", REPO / "tools" / "live-check.py")
live_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(live_check)

SEC = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin",
       "Permissions-Policy": "camera=()", "X-Frame-Options": "DENY"}


def _site(base: str, *, drop_header=None, canon_host=None, og_status=200):
    ch = canon_host or base

    def page(path):
        return (f'<html><head><link rel="canonical" href="{ch}{path}"/>'
                f'<meta property="og:url" content="{ch}{path}"/>'
                f'<meta property="og:image" content="{base}/og/default.png"/></head></html>')
    routes = {
        "/": (200, page("/")),
        "/gap/x/": (200, page("/gap/x/")),
        "/sitemap.xml": (200, f"<urlset><url><loc>{base}/</loc></url><url><loc>{base}/gap/x/</loc></url></urlset>"),
        "/robots.txt": (200, f"User-Agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\nSitemap: {base}/sitemap-main.xml\n"),
        "/sitemap-main.xml": (200, f"<urlset><url><loc>{base}/</loc></url></urlset>"),
        "/og/default.png": (og_status, "png"),
    }
    headers = {k: v for k, v in SEC.items() if k != drop_header}
    return routes, headers


@pytest.fixture
def server():
    state = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            status, body = state["routes"].get(self.path, (404, "not found"))
            self.send_response(status)
            for k, v in state["headers"].items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield base, state
    srv.shutdown()


def _run(base, state, **kw):
    state["routes"], state["headers"] = _site(base, **kw)
    code = live_check.main([base, "--vercel-host", ""])
    return code, list(live_check.results)


def test_healthy_site_passes_with_analytics_warning(server):
    base, state = server
    code, res = _run(base, state)
    assert code == 0, res
    assert ("WARN", "analytics script (/_vercel/insights/script.js)") in [(s, l) for s, l, _ in res]
    assert all(s != "FAIL" for s, _, _ in res)


def test_missing_security_header_fails(server):
    base, state = server
    code, res = _run(base, state, drop_header="X-Frame-Options")
    assert code == 1
    assert any(s == "FAIL" and "security headers" in l for s, l, _ in res)


def test_foreign_canonical_host_fails(server):
    base, state = server
    code, res = _run(base, state, canon_host="https://researchmap-one.vercel.app")
    assert code == 1
    assert any(s == "FAIL" and "canonical" in l for s, l, _ in res)


def test_broken_og_image_fails(server):
    base, state = server
    code, res = _run(base, state, og_status=404)
    assert code == 1
    assert any(s == "FAIL" and "og:image" in l for s, l, _ in res)



def test_fetch_follows_308_on_any_python(server):
    """Python 3.9's urllib does not follow 308; live-check follows it itself."""
    base, state = server
    state["routes"], state["headers"] = _site(base)
    state["routes"]["/old"] = (308, "")
    state["headers"] = {**state["headers"], "Location": base + "/"}  # used only by the 308
    status, _, _, final = live_check.fetch(base + "/old")
    assert status == 200 and final.rstrip("/") == base


@pytest.fixture
def vercel_server():
    """A second host standing in for the old *.vercel.app address."""
    state = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            status, body, extra = state["route"]
            self.send_response(status)
            for k, v in extra.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"127.0.0.1:{srv.server_address[1]}", state
    srv.shutdown()


def _vercel_row(base, state, vhost):
    state["routes"], state["headers"] = _site(base)
    code = live_check.main([base, "--vercel-host", vhost])
    row = [(s, l, d) for s, l, d in live_check.results if "vercel.app" in l]
    return code, row


def test_old_vercel_host_serving_the_site_with_the_domains_canonical_passes(server, vercel_server):
    base, state = server
    vhost, vstate = vercel_server
    vstate["route"] = (200, f'<html><head><link rel="canonical" href="{base}/"/></head></html>', {})
    code, row = _vercel_row(base, state, vhost)
    assert code == 0 and row and row[0][0] == "PASS", row


def test_old_vercel_host_redirecting_to_the_domain_passes(server, vercel_server):
    base, state = server
    vhost, vstate = vercel_server
    vstate["route"] = (308, "", {"Location": base + "/"})
    code, row = _vercel_row(base, state, vhost)
    assert code == 0 and row and row[0][0] == "PASS", row


def test_old_vercel_host_claiming_its_own_canonical_fails(server, vercel_server):
    base, state = server
    vhost, vstate = vercel_server
    vstate["route"] = (200, f'<html><head><link rel="canonical" href="http://{vhost}/"/></head></html>', {})
    code, row = _vercel_row(base, state, vhost)
    assert code == 1 and row and row[0][0] == "FAIL", row


def test_default_base_is_the_configured_site(monkeypatch):
    """No base given: the site in frontend/site.config.json, unless
    NEXT_PUBLIC_SITE_URL overrides it."""
    import json
    cfg = json.loads((REPO / "frontend" / "site.config.json").read_text())
    monkeypatch.delenv("NEXT_PUBLIC_SITE_URL", raising=False)
    assert live_check._site_defaults()[0] == cfg["siteUrl"].rstrip("/")
    monkeypatch.setenv("NEXT_PUBLIC_SITE_URL", "https://example.org/")
    assert live_check._site_defaults()[0] == "https://example.org"


def test_unpaywall_contact_is_the_site_contact_address(tmp_path, monkeypatch):
    """Outside services that ask for a contact get the site's public
    address (frontend/site.config.json contactEmail), never a personal one;
    an unset address raises instead of guessing."""
    import json
    from backend.app import config
    assert config.site_contact_email() == json.loads(config.SITE_CONFIG.read_text())["contactEmail"]
    p = tmp_path / "site.config.json"
    p.write_text(json.dumps({"contactEmail": ""}))
    monkeypatch.setattr(config, "SITE_CONFIG", p)
    with pytest.raises(RuntimeError):
        config.site_contact_email()
    for f in ("backend/app/corpus/multi_domain.py", "backend/app/corpus/recover_oa_fulltext.py"):
        src = (config.REPO_ROOT / f).read_text()
        assert "gmail.com" not in src and "site_contact_email()" in src, f


@pytest.mark.parametrize("path,body,label", [
    ("/sitemap-main.xml", None, "sitemap-main.xml served, hosts match"),
    ("/robots.txt", "User-Agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n", "robots.txt names both sitemaps"),
])
def test_losing_a_sitemap_fails(server, path, body, label):
    base, state = server
    state["routes"], state["headers"] = _site(base)
    state["routes"][path] = (404, "") if body is None else (200, body.format(base=base))
    assert live_check.main([base, "--vercel-host", ""]) == 1
    assert "FAIL" in [s for s, l, _ in live_check.results if l == label]


@pytest.mark.parametrize("live,want", [(True, "FAIL"), (False, "WARN")])
def test_a_site_hidden_from_search_fails_when_it_is_the_live_one(server, monkeypatch, live, want):
    base, state = server
    monkeypatch.setattr(live_check, "is_live", lambda *a: live)
    state["routes"], state["headers"] = _site(base)
    state["headers"]["X-Robots-Tag"] = "noindex"
    state["routes"]["/robots.txt"] = (200, f"User-Agent: *\nDisallow: /\n\nSitemap: {base}/sitemap.xml\nSitemap: {base}/sitemap-main.xml\n")
    assert live_check.main([base, "--vercel-host", ""]) == (1 if live else 0)
    got = {l: s for s, l, _ in live_check.results}
    assert got["robots.txt allows indexing"] == want and got["home may be indexed"] == want


def test_which_site_is_the_live_one():
    www = "https://www.research-map.com"
    assert live_check.is_live(www, www)
    assert not live_check.is_live("https://preview.vercel.app", www)
    assert not live_check.is_live("http://127.0.0.1:8797", "http://127.0.0.1:8797")      # as the offline weekly test sets it
