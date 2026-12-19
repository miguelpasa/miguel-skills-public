#!/usr/bin/env python3
"""Deterministic repo-standards census, instruction-file linter, and drift checker.

Standard library only. Eliminates guessed counts when authoring AGENTS.md / CLAUDE.md.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target"}
INSTRUCTION_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md"]
PATH_REF_RE = re.compile(r"`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+/?)`")
CONVENTIONAL_COMMIT = re.compile(r"^(?:feat|fix|chore|docs|refactor|test|perf|ci|build|style|revert)(?:\([^)]+\))?!?:")
SHA_ANCHOR_RE = re.compile(r"Last verified against commit\s+`?([0-9a-f]{7,40})`?", re.I)


def _git(root, *args):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def _naming_style(stem):
    if "-" in stem and stem == stem.lower():
        return "kebab-case"
    if "_" in stem and stem == stem.lower():
        return "snake_case"
    if stem[:1].isupper() and any(c.islower() for c in stem):
        return "PascalCase"
    if stem[:1].islower() and any(c.isupper() for c in stem):
        return "camelCase"
    return "lowercase-single"


def census(root):
    root = Path(root)
    naming = Counter()
    colocated_tests = 0
    mirrored_tests = 0
    extensions = Counter()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        for fname in filenames:
            p = Path(fname)
            if p.suffix:
                extensions[p.suffix.lower()] += 1
            if p.suffix.lower() in {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java"}:
                naming[_naming_style(p.stem)] += 1
            is_test = bool(re.search(r"(?:^test_|\.(?:test|spec)\.|_test\.)", fname, re.I))
            if is_test:
                if rel_dir == "tests" or rel_dir.startswith("tests/") or "/__tests__" in rel_dir or rel_dir == "__tests__":
                    mirrored_tests += 1
                else:
                    colocated_tests += 1

    subjects = [ln.strip() for ln in _git(root, "log", "-n", "50", "--format=%s").splitlines() if ln.strip()]
    conv_count = sum(1 for s in subjects if CONVENTIONAL_COMMIT.match(s))

    manifests = {}
    pkg_json = root / "package.json"
    if pkg_json.is_file():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            manifests["npm_scripts"] = sorted((data.get("scripts") or {}).keys())
        except ValueError:
            manifests["npm_scripts"] = []
    if (root / "pyproject.toml").is_file():
        manifests["pyproject"] = True
    if (root / "Makefile").is_file():
        manifests["makefile"] = True

    return {
        "top_extensions": dict(extensions.most_common(8)),
        "file_naming": dict(naming.most_common()),
        "tests": {"mirrored": mirrored_tests, "colocated": colocated_tests},
        "commits_sampled": len(subjects),
        "conventional_commits": conv_count,
        "manifests": manifests,
    }


def lint_instruction_files(root):
    root = Path(root)
    findings = []
    anchors = {}
    for rel in INSTRUCTION_FILES:
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        line_count = len(text.splitlines())
        if line_count > 200:
            findings.append({"level": "warn", "file": rel, "kind": "length", "message": f"{line_count} lines (recommended <= 200)"})
        anchor = SHA_ANCHOR_RE.search(text)
        if anchor:
            sha = anchor.group(1)
            changed = [ln for ln in _git(root, "diff", "--name-only", f"{sha}..HEAD").splitlines() if ln]
            anchors[rel] = {"verified_sha": sha, "files_changed_since": len(changed)}
        for ref in sorted(set(PATH_REF_RE.findall(text))):
            if "*" in ref or "<" in ref or ref.startswith(("http://", "https://")):
                continue
            target = root / ref.rstrip("/")
            if not target.exists():
                findings.append({"level": "warn", "file": rel, "kind": "dead_path", "message": f"referenced path '{ref}' does not exist"})
    return {"instruction_findings": findings, "freshness_anchors": anchors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="repository directory")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.root)
    result = {
        "root": str(root),
        "census": census(root),
        **lint_instruction_files(root),
    }
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        c = result["census"]
        print(f"File naming: {c['file_naming']}")
        print(f"Tests: {c['tests']['mirrored']} mirrored, {c['tests']['colocated']} colocated")
        print(f"Commits: {c['conventional_commits']}/{c['commits_sampled']} conventional")
        if c["manifests"]:
            print(f"Manifests: {c['manifests']}")
        if result["freshness_anchors"]:
            print(f"Freshness anchors: {result['freshness_anchors']}")
        for f in result["instruction_findings"]:
            print(f"  {f['level'].upper():5} {f['file']} [{f['kind']}]: {f['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
