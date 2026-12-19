#!/usr/bin/env python3
"""Read-only git & runtime snapshot generator for safe context handoffs.

Standard library only. Redacts common secret patterns from output.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SECRET_RE = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{16,}"
    r"|xox[bpas]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9_-]{20,}"
    r"|AKIA[0-9A-Z]{16}|://[^/\s:@]+:[^/\s@]+@)"
)


def _redact(text):
    return SECRET_RE.sub("<REDACTED>", text)


def _git(root, *args):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return (proc.returncode == 0, _redact(proc.stdout.strip()))


def snapshot(root):
    root = Path(root)
    is_git, inside = _git(root, "rev-parse", "--is-inside-work-tree")
    if not is_git or inside != "true":
        return {"is_git": False, "root": str(root), "note": "Not a git repository — use the Non-Git Handoff template."}
    _, branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    _, sha = _git(root, "rev-parse", "--short", "HEAD")
    _, status = _git(root, "status", "-s", "-u")
    _, stashes = _git(root, "stash", "list")
    _, worktrees = _git(root, "worktree", "list")
    _, commits = _git(root, "log", "-n", "5", "--oneline")
    return {
        "is_git": True,
        "root": str(root),
        "branch": branch,
        "head_sha": sha,
        "dirty_files": status.splitlines() if status else [],
        "stashes": stashes.splitlines() if stashes else [],
        "worktrees": worktrees.splitlines() if worktrees else [],
        "recent_commits": commits.splitlines() if commits else [],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="repository directory")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    data = snapshot(args.root)
    if args.as_json:
        print(json.dumps(data, indent=2))
        return 0
    if not data["is_git"]:
        print(data["note"])
        return 0
    print(f"## Verified Git Snapshot (`{data['branch']}` @ `{data['head_sha']}`)")
    print(f"- **Dirty / untracked:** {len(data['dirty_files'])} item(s)")
    for line in data["dirty_files"][:20]:
        print(f"  - `{line}`")
    if data["stashes"]:
        print(f"- **Stashes:** {len(data['stashes'])}")
        for s in data["stashes"][:5]:
            print(f"  - `{s}`")
    if len(data["worktrees"]) > 1:
        print(f"- **Worktrees:** {len(data['worktrees'])}")
        for wt in data["worktrees"]:
            print(f"  - `{wt}`")
    if data["recent_commits"]:
        print("- **Recent commits:**")
        for c in data["recent_commits"]:
            print(f"  - `{c}`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
