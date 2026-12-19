"""The repo must never read, set or name the generic Anthropic key variable.

Setting it on this machine would switch Claude Code itself to API billing.
ResearchMap reads only RESEARCHMAP_ANTHROPIC_KEY. This test scans every
tracked and untracked-but-not-ignored file (code, .env.example, CI
workflows, Vercel config, docs) and fails on any occurrence outside the
explicit allowlist below.

The needle is assembled at runtime so this file never contains it.

ALLOWLIST — defensive sites only, each naming the variable in order to
BLOCK or SCRUB it, never to read it for a credential. Owner to confirm
(2026-12-19); removing them would weaken a guard:
  .claude/hooks/guard.py   asks before any command that sets it inline
  tools/grow/run_weekly.py scrubs it from gate subprocesses and redacts it
"""
from __future__ import annotations

import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NEEDLE = "ANTHROPIC" + "_" + "API" + "_" + "KEY"

ALLOWED = {
    ".claude/hooks/guard.py": "GEMINI_API_KEY|OPENALEX_API_KEY|",
    "tools/grow/run_weekly.py": "SECRET_ENV = (",
}


def _files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                         cwd=REPO, capture_output=True, check=True).stdout
    return [f for f in out.decode().split("\0") if f]


def test_generic_anthropic_key_variable_never_appears():
    hits = []
    for rel in _files():
        p = REPO / rel
        if not p.is_file():
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        if NEEDLE not in text:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if NEEDLE in line and not (rel in ALLOWED and ALLOWED[rel] in line):
                hits.append(f"{rel}:{n}")
    assert not hits, f"{NEEDLE} must not appear (use RESEARCHMAP_ANTHROPIC_KEY): {hits}"


def test_allowlist_sites_are_still_defensive():
    """Each allowlisted file names the variable exactly once, on its guard line."""
    for rel, marker in ALLOWED.items():
        lines = [ln for ln in (REPO / rel).read_text().splitlines() if NEEDLE in ln]
        assert len(lines) == 1 and marker in lines[0], (rel, len(lines))


def test_anthropic_client_never_builds_a_zero_arg_sdk_client(monkeypatch):
    """The provider passes the ResearchMap key explicitly and refuses when it
    is unset, so the SDK can never fall back to another credential."""
    from backend.app.extraction import anthropic_client as A
    import pytest
    monkeypatch.delenv("RESEARCHMAP_ANTHROPIC_KEY", raising=False)
    with pytest.raises(A.AnthropicKeyMissing):
        A.make_sdk_client()
    src = (REPO / "backend/app/extraction/anthropic_client.py").read_text()
    assert "anthropic.Anthropic(api_key=get_key()" in src
    assert "anthropic.Anthropic()" not in src
