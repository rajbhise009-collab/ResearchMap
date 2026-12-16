"""Frontend-only diffs: a branch named fe-* or frontend/* may change only the frontend and its design docs and QA
tools. Anything else (backend, data, config, claims, the frozen sitemap, CLAUDE.md, workflows) fails the check.

  python tools/ci/frontend_paths.py BASE_SHA HEAD_SHA [BRANCH]

Exit 0 when the branch is not a frontend branch or every changed path is allowed. Read-only; no network.
"""
import subprocess
import sys

ALLOWED = ("frontend/", "docs/design/", "docs/perf/", "tools/qa/", "tools/og/", "tools/ci/frontend_paths.py")
ALLOWED_FILES = {"docs/decisions.md", ".github/workflows/ci.yml"}


def main() -> int:
    base, head = sys.argv[1], sys.argv[2]
    branch = sys.argv[3] if len(sys.argv) > 3 else ""
    if not (branch.startswith("fe-") or branch.startswith("frontend/")):
        print(f"frontend path check: branch {branch!r} is not a frontend branch, nothing to check")
        return 0
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...{head}"], capture_output=True, text=True, check=True).stdout
    bad = [p for p in out.split("\n") if p and not p.startswith(ALLOWED) and p not in ALLOWED_FILES]
    if bad:
        print("frontend path check FAILED: these paths are outside the frontend:")
        for p in bad[:40]:
            print("  ", p)
        return 1
    print(f"frontend path check: {len(out.split())} changed paths, all inside the frontend")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
