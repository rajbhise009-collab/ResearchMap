"""/papers/ shows every paper on the site by default. These run on the published data files and the page's source (no
build): the same merge rule in both, a small first piece, and a full list per library that needs no JavaScript."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
APP, DATA = ROOT / "frontend/app", ROOT / "frontend/public"


def _lists():
    libs = json.loads((DATA / "data/libraries.json").read_text())["libraries"]
    return {l["slug"]: json.loads((DATA / l["snapshot_path"].lstrip("/") / "papers.json").read_text())["items"] for l in libs}


def test_every_paper_has_what_the_combined_list_needs():
    """One row per paper (by wid); a paper in two libraries must be the same paper in both."""
    seen: dict[str, dict] = {}
    for slug, items in _lists().items():
        assert len({p["wid"] for p in items}) == len(items), slug
        for p in items:
            other = seen.setdefault(p["wid"], p)
            assert other["paper_id"] == p["paper_id"], p["wid"]
            assert isinstance(p["abstract_only"], bool)
    assert len(seen) >= 5000


def test_the_page_starts_with_every_library_and_a_small_first_piece():
    page = (APP / "papers/page.tsx").read_text()
    assert "libs.map((l) => ({ slug: l.slug, items: readFromLibrary" in page and "mergePapers(lists)" in page and ".slice(0, FIRST_ROWS)" in page
    client = (APP / "papers/PapersPageClient.tsx").read_text()
    assert "libParam()" in client and "LIBRARY_KEY" not in client and "useLibraryData" not in client  # not a remembered library
    for key in ('q.get("src")', 'q.get("sort")', 'remember("lib"'):
        assert key in client, key


def test_each_library_has_a_full_list_that_needs_no_javascript():
    src = (APP / "papers/[slug]/page.tsx").read_text()
    assert "generateStaticParams" in src and '"use client"' not in src
    assert "items.map((p) =>" in src and "<LibraryNote note={lib.not_advice_note} />" in src
    assert "href={`/papers/${l.slug}/`}" in (APP / "papers/page.tsx").read_text()
