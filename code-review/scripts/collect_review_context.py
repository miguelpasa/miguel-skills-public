#!/usr/bin/env python3
"""Read-only review context and blast-radius collector.

Supports working-tree diffs, --base <ref>, --range A..B, and optional --pr <N>
(via gh/glab if installed). Standard library only.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SYMBOL_PATTERNS = [
    re.compile(r"^\+\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\("),
    re.compile(r"^\+\s*(?:export\s+)?(?:default\s+)?class\s+([A-Za-z_]\w*)"),
    re.compile(r"^\+\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_]\w*)\s*="),
    re.compile(r"^\+\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\("),
    re.compile(r"^\+\s*func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\("),
]
INSTRUCTION_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md", "CONTRIBUTING.md"]


def _git(root, *args):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def _diff_text(root, base=None, rev_range=None, pr=None):
    if pr:
        if shutil.which("gh"):
            p = subprocess.run(["gh", "pr", "diff", str(pr)], cwd=root, capture_output=True, text=True)
            if p.returncode == 0:
                return f"pr:{pr} (gh)", p.stdout
        if shutil.which("glab"):
            p = subprocess.run(["glab", "mr", "diff", str(pr)], cwd=root, capture_output=True, text=True)
            if p.returncode == 0:
                return f"mr:{pr} (glab)", p.stdout
        raise RuntimeError(f"Could not fetch PR/MR {pr} via gh or glab")
    if rev_range:
        return f"range:{rev_range}", _git(root, "diff", rev_range)
    if base:
        out = _git(root, "diff", "--merge-base", base)
        if not out:
            out = _git(root, "diff", f"{base}...HEAD")
        return f"base:{base}", out
    return "working-tree", _git(root, "diff", "HEAD")


def _extract_files_and_symbols(diff_text):
    files = []
    symbols = set()
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            files.append(line[6:])
        elif line.startswith("+") and not line.startswith("+++"):
            for pat in SYMBOL_PATTERNS:
                m = pat.match(line)
                if m and len(m.group(1)) > 2:
                    symbols.add(m.group(1))
    return sorted(set(files)), sorted(symbols)


def _find_callers(root, symbols, changed_files, max_hits=6):
    callers = {}
    changed = set(changed_files)
    for sym in symbols[:25]:
        out = _git(root, "grep", "-n", "-w", sym)
        hits = []
        for line in out.splitlines():
            parts = line.split(":", 2)
            if len(parts) < 3:
                continue
            fpath = parts[0]
            if fpath not in changed:
                hits.append(f"{fpath}:{parts[1]}")
            if len(hits) >= max_hits:
                break
        if hits:
            callers[sym] = hits
    return callers


def collect(root, base=None, rev_range=None, pr=None):
    root = Path(root)
    mode, diff = _diff_text(root, base=base, rev_range=rev_range, pr=pr)
    changed, symbols = _extract_files_and_symbols(diff)
    untracked = []
    if mode == "working-tree":
        untracked = [p for p in _git(root, "ls-files", "--others", "--exclude-standard").splitlines() if p]
    docs = [d for d in INSTRUCTION_FILES if (root / d).is_file()]
    lines_added = sum(1 for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    lines_removed = sum(1 for ln in diff.splitlines() if ln.startswith("-") and not ln.startswith("---"))
    return {
        "mode": mode,
        "changed_files": changed,
        "untracked_files": untracked,
        "lines_added": lines_added,
        "lines_removed": lines_removed,
        "touched_symbols": symbols,
        "external_callers": _find_callers(root, symbols, changed),
        "instruction_files": docs,
        "suggest_parallel_subagents": (len(changed) + len(untracked) >= 6) or (lines_added + lines_removed >= 250),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="repository directory")
    parser.add_argument("--base", help="base ref for merge-base diff (e.g. main)")
    parser.add_argument("--range", dest="rev_range", help="explicit commit range A..B")
    parser.add_argument("--pr", help="remote PR/MR number (uses gh or glab)")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    try:
        res = collect(args.root, base=args.base, rev_range=args.rev_range, pr=args.pr)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Mode: {res['mode']} | +{res['lines_added']} / -{res['lines_removed']} across {len(res['changed_files'])} changed, {len(res['untracked_files'])} untracked")
        if res["changed_files"]:
            print("Changed:", ", ".join(res["changed_files"][:30]))
        if res["untracked_files"]:
            print("Untracked:", ", ".join(res["untracked_files"][:20]))
        if res["instruction_files"]:
            print("Repo instructions:", ", ".join(res["instruction_files"]))
        if res["external_callers"]:
            print("External caller hints (Axis B blast radius):")
            for sym, hits in res["external_callers"].items():
                print(f"  {sym}: {', '.join(hits)}")
        print(f"Parallel 3-axis subagents recommended: {'yes' if res['suggest_parallel_subagents'] else 'no (small diff — review directly)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
