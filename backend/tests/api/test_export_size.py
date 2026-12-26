"""The published site stays small enough for the host's free plan, costs few requests per visit, and builds on main only.

Reads frontend/out (skips without a build, except on the workflow runner, where a skip fails: backend/tests/conftest.py)
and frontend/vercel.json, the file the host uses."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
FE = REPO / "frontend"
OUT = FE / "out"
LIMIT_BYTES = 1_200_000_000
WHOLE_PAGES = ("paper", "q", "gap")          # opened by a plain visit: frontend/lib/wholePages.ts
built = pytest.mark.skipif(not (OUT / "index.html").exists(), reason="frontend not built")


def problems(out: Path, limit: int = LIMIT_BYTES) -> list[str]:
    files = [p for p in out.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    found = [] if total <= limit else [f"the export is {total / 1e6:.0f} MB, over the {limit / 1e6:.0f} MB limit"]
    spare = [p for p in files if p.suffix == ".txt" and p.relative_to(out).parts[0] in WHOLE_PAGES]
    if spare:
        found.append(f"{len(spare)} page-data files nothing asks for, e.g. {spare[0].relative_to(out)}")
    return found


def test_the_rule_catches_a_large_export_and_leftover_page_data(tmp_path):
    (tmp_path / "paper" / "W1").mkdir(parents=True)
    (tmp_path / "paper" / "W1" / "index.html").write_text("x" * 90)
    (tmp_path / "index.txt").write_text("x" * 10)            # the other pages keep theirs
    assert problems(tmp_path, limit=100) == []
    assert "over the" in problems(tmp_path, limit=99)[0]
    (tmp_path / "paper" / "W1" / "__next._full.txt").write_text("")
    assert "page-data" in problems(tmp_path, limit=100)[0]


@built
def test_the_export_is_under_its_limit():
    assert not problems(OUT)


@built
def test_pages_that_change_in_place_keep_their_page_data():
    pages = [p for p in OUT.rglob("index.html") if p.relative_to(OUT).parts[0] not in (*WHOLE_PAGES, "404")]
    missing = [str(p.relative_to(OUT)) for p in pages if not p.with_suffix(".txt").exists()]
    assert len(pages) > 30 and not missing, missing[:5]


@built
def test_the_wording_is_not_copied_into_every_page():
    """The whole wording file, the footer and the 404 page come from shared scripts, not from each page's own data."""
    wording = json.loads((FE / "public" / "data" / "language.json").read_text())
    tells = [wording["build_library"]["title"], wording["search"]["hint"], "Nothing on the site has this address"]
    for kind in WHOLE_PAGES:
        page = next(p for p in sorted((OUT / kind).iterdir()) if (p / "index.html").exists())
        text = (page / "index.html").read_text()
        assert not [t for t in tells if t in text], page


def _rules() -> dict:
    return json.loads((FE / "vercel.json").read_text())


def _cache(path: str) -> str | None:
    """The Cache-Control the host sends for a path: the last rule that matches."""
    found = None
    for rule in _rules()["headers"]:
        if re.fullmatch(rule["source"], path):
            found = next((h["value"] for h in rule["headers"] if h["key"] == "Cache-Control"), found)
    return found


def test_only_main_is_built_by_the_host():
    assert _rules()["git"]["deploymentEnabled"] == {"**": False, "main": True}


def test_files_that_never_change_are_kept_and_pages_are_not():
    for path in ("/_next/static/chunks/a-1.js", "/_next/static/css/a.css", "/_next/static/media/a.woff2", "/prefetch.js"):
        assert "max-age=31536000" in _cache(path) and "immutable" in _cache(path), path
    assert "max-age=2592000" in _cache("/favicon.svg") and "max-age=2592000" in _cache("/icon-192.png")
    assert "max-age=3600" in _cache("/data/library/x/papers.json")
    for page in ("/", "/q/Q1/", "/paper/W1/", "/sitemap.xml", "/robots.txt", "/gaps/index.txt"):
        assert _cache(page) is None, page                    # a new release shows at once


@built
def test_every_page_asks_for_this_release_of_the_data():
    """Data files are kept for an hour, so their addresses must change with each release (lib/basePath.ts)."""
    home = (OUT / "index.html").read_text()
    version = re.search(r'src="/prefetch\.js\?v=([0-9a-f]{10})"', home)
    assert version
    assert any(version[1] in p.read_text() for p in (OUT / "_next" / "static" / "chunks").rglob("*.js"))


def test_the_default_label_in_the_code_is_the_one_in_the_file():
    """Paper pages show it without fetching the 26 KB label file (lib/labels.ts)."""
    index = json.loads((FE / "public" / "data" / "labels-index.json").read_text())
    code = (FE / "lib" / "labels.ts").read_text().split("export const FALLBACK", 1)[1].split("};", 1)[0]
    assert f'"{index["names"][0]}"' in code and f'"{index["definitions"][0]}"' in code
