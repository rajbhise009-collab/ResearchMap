"""Source-level guard (needs no build)."""
from pathlib import Path


def test_footer_variant_is_never_chosen_by_a_not_found_address():
    """The not-found page is prerendered once but shown at any address, so choosing the footer's compact or full
    variant from the address gave different server and client HTML there (React error 418 on /gap/no-such-gap/)."""
    src = (Path(__file__).resolve().parents[3] / "frontend/app/components/FooterLibs.tsx").read_text()
    line = next(l for l in src.splitlines() if l.startswith("const COMPACT"))
    assert "404" not in line and "not-found" not in line, line


COMPONENTS = Path(__file__).resolve().parents[3] / "frontend/app/components"


def test_support_lines_are_on_the_health_libraries_records_and_not_in_the_footer():
    """The "if you are struggling" sentences belong on the health libraries and their records, not in every footer."""
    assert "support" not in (COMPONENTS / "FooterLibs.tsx").read_text().split("export default")[1]
    app = COMPONENTS.parent
    for page in ("q/[id]/page.tsx", "gap/[slug]/GapDetailClient.tsx", "paper/[wid]/PaperDetailClient.tsx"):
        assert "<LibraryNote note=" in (app / page).read_text(), page
    assert "support-line" in (COMPONENTS / "LibraryNote.tsx").read_text()


def test_the_footer_does_not_follow_a_remembered_library_on_a_site_wide_page():
    """/papers/, /explore/ or a record said "113 papers on language-model reliability" after loading: only the pages that
    show a chosen library follow the choice."""
    src = (COMPONENTS / "FooterScope.tsx").read_text()
    assert "(library|gaps|matrix)" in src and "The whole site:" in src
