"""The pre-push hook refuses branches this machine marks local-only, however they are pushed."""
import os
import stat
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[2] / ".githooks" / "pre-push"


def run(cwd, *cmd, ok=True):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "PY": "/usr/bin/true"}
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if ok:
        assert r.returncode == 0, r.stderr
    return r


@pytest.fixture
def repo(tmp_path):
    run(tmp_path, "git", "init", "-q", "--bare", "-b", "main", "remote.git")
    run(tmp_path, "git", "clone", "-q", str(tmp_path / "remote.git"), "work")
    w = tmp_path / "work"
    true = tmp_path / "true"          # stands in for python: this test is about the branch rule only
    true.write_text("#!/bin/sh\nexit 0\n")
    true.chmod(true.stat().st_mode | stat.S_IEXEC)
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "pre-push").write_text(HOOK.read_text().replace('PY="${PY:-$ROOT/.venv/bin/python}"', f'PY="{true}"'))
    (hooks / "pre-push").chmod(0o755)
    (w / "a.txt").write_text("a")
    run(w, "git", "checkout", "-q", "-B", "main")
    run(w, "git", "add", ".")
    run(w, "git", "commit", "-qm", "one")
    run(w, "git", "push", "-q", "origin", "main")
    run(w, "git", "config", "core.hooksPath", str(hooks))
    run(w, "git", "checkout", "-qb", "secret-work")
    (w / "secret.txt").write_text("s")
    run(w, "git", "add", ".")
    run(w, "git", "commit", "-qm", "secret")
    run(w, "git", "config", "--add", "researchmap.localonly", "secret-work")
    return w


@pytest.mark.parametrize("refspec", [["secret-work"], ["secret-work:harmless"], ["--all"], ["HEAD:main"]])
def test_local_only_branch_is_refused(repo, refspec):
    r = run(repo, "git", "push", *(refspec if refspec == ["--all"] else ["origin", *refspec]), ok=False)
    assert r.returncode != 0 and "local-only" in r.stderr


def test_merged_or_copied_work_is_refused(repo):
    run(repo, "git", "checkout", "-q", "main")
    run(repo, "git", "merge", "-q", "--no-ff", "-m", "merge", "secret-work")
    assert run(repo, "git", "push", "origin", "main", ok=False).returncode != 0
    run(repo, "git", "checkout", "-qb", "copy", "origin/main")
    run(repo, "git", "checkout", "-q", "secret-work", "--", "secret.txt")
    run(repo, "git", "commit", "-qm", "copied by hand")
    assert "local-only" in run(repo, "git", "push", "origin", "copy", ok=False).stderr


@pytest.mark.parametrize("refspec", ["secret-work", "backup", "derived"])
def test_a_second_local_branch_does_not_hide_it(repo, refspec):
    run(repo, "git", "branch", "backup")                 # the same commits under another name
    run(repo, "git", "checkout", "-qb", "derived")       # and more work on top of them
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "more")
    assert "local-only" in run(repo, "git", "push", "origin", refspec, ok=False).stderr


def test_a_copy_under_another_name_is_refused(repo):
    run(repo, "git", "checkout", "-qb", "copy", "origin/main")
    (repo / "renamed.txt").write_text("s")               # the content of secret.txt
    run(repo, "git", "add", ".")
    run(repo, "git", "commit", "-qm", "renamed")
    assert "local-only" in run(repo, "git", "push", "origin", "copy", ok=False).stderr


def test_other_work_still_pushes(repo):
    run(repo, "git", "checkout", "-q", "main")
    (repo / "b.txt").write_text("b")
    run(repo, "git", "add", "b.txt")
    run(repo, "git", "commit", "-qm", "two")
    run(repo, "git", "push", "origin", "main")
    # and after the local-only branch takes in the new main
    run(repo, "git", "checkout", "-q", "secret-work")
    run(repo, "git", "merge", "-q", "-m", "sync", "main")
    run(repo, "git", "checkout", "-q", "main")
    (repo / "c.txt").write_text("c")
    run(repo, "git", "add", "c.txt")
    run(repo, "git", "commit", "-qm", "three")
    run(repo, "git", "push", "origin", "main")


def test_the_hook_does_not_hand_its_repository_to_the_tests(repo, tmp_path):
    """From a linked worktree git sets GIT_DIR for the hook; a test suite inheriting it would commit to the real repo."""
    seen = tmp_path / "seen"
    (tmp_path / "true").write_text(f"#!/bin/sh\necho \"dir=$GIT_DIR\" >> '{seen}'\n")
    run(repo, "git", "worktree", "add", "-q", "-b", "side", str(tmp_path / "side"), "origin/main")
    side = tmp_path / "side"
    (side / "d.txt").write_text("d")
    run(side, "git", "add", ".")
    run(side, "git", "commit", "-qm", "side")
    run(side, "git", "push", "origin", "side")
    assert seen.read_text().split() and set(seen.read_text().split()) == {"dir="}
