"""Add, never remove (CLAUDE.md, until 2027-05-31): every URL in the frozen
December 2026 sitemap still exists in the build about to be published, and
every application claim (config/application-claims.json) still holds there.

Reads the static export (frontend/out) the way Vercel serves it (cleanUrls +
trailingSlash: /x/ is x/index.html). On the live site the same rule is
checked over HTTP: 200, or one redirect to the canonical host
(tools/claims/guard.py, daily health). Skips without a build, except on the
workflow runner (CI=1), where a skip fails (backend/tests/conftest.py)."""
from __future__ import annotations

import importlib.util
import sys
import urllib.parse
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "frontend" / "out"
FIXTURE = REPO / "backend" / "tests" / "fixtures" / "sitemap-2026-12.txt"

pytestmark = pytest.mark.skipif(not OUT.exists(), reason="needs a built static export (npm run build)")


def _guard():
    spec = importlib.util.spec_from_file_location("claims_guard_built", REPO / "tools" / "claims" / "guard.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def built_file(url: str) -> Path:
    return _guard().built_file(OUT, url)


def test_the_frozen_sitemap_is_intact():
    g = _guard()
    urls = g.frozen_urls(FIXTURE)
    assert len(urls) == 749 and len(set(urls)) == 749        # never remove a line
    assert all(u.startswith("https://www.research-map.com/") for u in urls)
    for must in ("/", "/about/", "/method/", "/gaps/", "/library/", "/papers/", "/findings/validation-v1/"):
        assert f"https://www.research-map.com{must}" in urls, must


def test_every_frozen_url_still_exists_in_the_build():
    missing = [u for u in _guard().frozen_urls(FIXTURE) if not built_file(u).is_file()]
    assert not missing, f"{len(missing)} frozen URLs are gone from the build, e.g. {missing[:5]}"


def test_the_build_keeps_its_sitemap_a_superset_of_the_frozen_one():
    import re
    sm = (OUT / "sitemap.xml").read_text()
    now = {urllib.parse.urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", sm)}
    frozen = {urllib.parse.urlparse(u).path for u in _guard().frozen_urls(FIXTURE)}
    assert not frozen - now, f"left the sitemap: {sorted(frozen - now)[:5]}"


def test_every_application_claim_holds_in_the_build():
    g = _guard()
    bad = []
    for c in g.load_claims():
        f = built_file(c["url"])
        if not f.is_file():
            bad.append(f"{c['id']} {c['url']}: page missing from the build")
            continue
        ok, why = g.evaluate(g.parse_expect(c["expect"]), f.read_text(errors="replace"))
        if not ok:
            bad.append(f"{c['id']} {c['url']} {c['expect']}: {why}")
    assert not bad, "\n".join(bad)
