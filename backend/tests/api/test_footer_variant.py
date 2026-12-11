"""Source-level guard (needs no build)."""
from pathlib import Path


def test_footer_variant_is_never_chosen_by_a_not_found_address():
    """The not-found page is prerendered once but shown at any address, so choosing the footer's compact or full
    variant from the address gave different server and client HTML there (React error 418 on /gap/no-such-gap/)."""
    src = (Path(__file__).resolve().parents[3] / "frontend/app/components/FooterLibs.tsx").read_text()
    line = next(l for l in src.splitlines() if l.startswith("const COMPACT"))
    assert "404" not in line and "not-found" not in line, line
