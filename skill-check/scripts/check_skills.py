#!/usr/bin/env python3
"""Validate a folder of skills and keep their .skill packages current.

Standard library only. Add "skill-check: ignore" to a line to skip it.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
SKIP_DIRS = {"node_modules", "__pycache__", "venv"}
IGNORE = "skill-check: ignore"

SECRET = re.compile(
    r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{32,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY"
)
HOME_PATH = re.compile(r"((?<![\w.])(/Users/|/home/)|[A-Z]:\\Users\\)[A-Za-z0-9._-]+")
# `npx -y pkg`, `uvx pkg`, and the JSON / Python forms ["-y", "pkg"]
NPM = re.compile(r"""(?:\bnpx\s+(?:-y|--yes)\s+|["'](?:-y|--yes)["']\s*,\s*["'])(@?[a-z0-9][\w./-]*)""")
# uvx is only a command at the start of a line or code span; elsewhere it is prose.
PYPI = re.compile(
    r"""(?:(?:^\s*(?:\$\s+)?|`)uvx\s+|["']uvx["']\s*,\s*["']args["']\s*:\s*\[\s*["'])([A-Za-z0-9][\w.-]*)"""
)
LOCAL_REF = re.compile(r"(?:references|scripts|assets)/[\w./-]*\w")


def find_skills(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        if "SKILL.md" in files:
            dirs[:] = []
            yield Path(folder)


def skill_files(skill):
    for folder, dirs, files in os.walk(skill):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            if not name.startswith("."):
                yield Path(folder) / name


def frontmatter(text):
    """Top-level keys of the YAML header. Handles plain, quoted and block values."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not match:
        return None
    data, key = {}, None
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if top:
            key, value = top.group(1), top.group(2).strip()
            data[key] = "" if value in ("|", ">", "|-", ">-") else value.strip("\"'")
        elif key and line.startswith((" ", "\t")):
            data[key] = f"{data[key]} {line.strip()}".strip()
    return data


def check_header(skill, text, report):
    meta = frontmatter(text)
    if meta is None:
        report("error", "SKILL.md", "no frontmatter block")
        return
    for key in sorted(set(meta) - ALLOWED_KEYS):
        report("warn", "SKILL.md", f"unexpected frontmatter key '{key}'")
    name = meta.get("name", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        report("error", "SKILL.md", f"name '{name}' must be kebab-case, 64 characters at most")
    elif name != skill.name:
        # The Agent Skills spec requires this, and VS Code enforces it.
        report("error", "SKILL.md", f"name '{name}' differs from folder '{skill.name}'")
    description = meta.get("description", "")
    if not description:
        report("error", "SKILL.md", "missing description")
    elif len(description) > 1024:
        report("error", "SKILL.md", f"description is {len(description)} characters (limit 1024)")
    elif "<" in description or ">" in description:
        report("error", "SKILL.md", "description contains angle brackets")
    elif not re.search(r"\buse (this skill )?(when|whenever|before|after)\b", description, re.I):
        report("warn", "SKILL.md", "description does not say when to use the skill")


def lookup(kind, package):
    """Return a problem with a published package, or None."""
    if kind == "npm":
        url = f"https://registry.npmjs.org/{urllib.parse.quote(package, safe='@')}/latest"
    else:
        url = f"https://pypi.org/pypi/{urllib.parse.quote(package)}/json"
    request = urllib.request.Request(url, headers={"User-Agent": "skill-check"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return ("error", f"{kind} package '{package}' does not exist")
        return ("warn", f"could not check {kind} package '{package}' (HTTP {error.code})")
    except (OSError, ValueError):
        return ("warn", f"could not check {kind} package '{package}'")
    if kind == "npm" and data.get("deprecated"):
        return ("error", f"npm package '{package}' is deprecated: {data['deprecated']}")
    return None


def check_contents(skill, online, report, cache):
    for path in skill_files(skill):
        relative = path.relative_to(skill).as_posix()
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(lines, 1):
            where = f"{relative}:{number}"
            if SECRET.search(line):  # never skippable, and the value is never printed
                report("error", where, "looks like a secret or private key")
            if IGNORE in line:
                continue
            if HOME_PATH.search(line):
                report("warn", where, "hard-coded home directory path")
            if relative.endswith(".md"):
                for ref in LOCAL_REF.findall(line):
                    # Only references written as this skill's own files.
                    if f"`{ref}`" in line or f"({ref})" in line:
                        if not (skill / ref).exists() and not (path.parent / ref).exists():
                            report("error", where, f"refers to missing file '{ref}'")
            if not online:
                continue
            for kind, pattern in (("npm", NPM), ("PyPI", PYPI)):
                for package in pattern.findall(line):
                    if kind == "npm":  # drop a version suffix such as @latest
                        package = re.sub(r"(?<=.)@[^/]*$", "", package)
                    if (kind, package) not in cache:
                        cache[kind, package] = lookup(kind, package)
                    if cache[kind, package]:
                        level, message = cache[kind, package]
                        report(level, where, message)


def expected_package(skill):
    return {
        f"{skill.name}/{path.relative_to(skill).as_posix()}": path.read_bytes()
        for path in skill_files(skill)
    }


def package_state(skill):
    archive = skill.parent / f"{skill.name}.skill"
    if not archive.exists():
        return archive, "missing"
    try:
        with zipfile.ZipFile(archive) as zf:
            found = {n: zf.read(n) for n in zf.namelist() if not n.endswith("/")}
    except (zipfile.BadZipFile, OSError):
        return archive, "unreadable"
    return archive, "current" if found == expected_package(skill) else "stale"


def build_package(skill, archive):
    temporary = archive.with_suffix(".skill.tmp")
    with zipfile.ZipFile(temporary, "w") as zf:
        for name, content in sorted(expected_package(skill).items()):
            info = zipfile.ZipInfo(name)  # fixed date: same content, same bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, content)
    os.replace(temporary, archive)


def check_readme(root, skills):
    """In an installable collection, the README table and the folders must agree."""
    readme = root / "README.md"
    if not (readme.exists() and (root / "install.py").exists()):
        return []
    text = readme.read_text(encoding="utf-8", errors="replace")
    listed = set(re.findall(r"^\|\s*`([a-z0-9-]+)`\s*\|", text, re.MULTILINE))
    names = {skill.name for skill in skills}
    return [f"no table row for skill '{n}'" for n in sorted(names - listed)] + [
        f"table lists '{n}', which has no folder" for n in sorted(listed - names)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="folder that holds the skills")
    parser.add_argument("--online", action="store_true", help="check npm and PyPI packages")
    parser.add_argument("--package", action="store_true", help="rebuild .skill files")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    skills = list(find_skills(root))
    if not skills:
        print(f"No SKILL.md found under {root}", file=sys.stderr)
        return 2

    totals = {"error": 0, "warn": 0}
    cache = {}
    for skill in skills:
        findings = []

        def report(level, where, message):
            findings.append((level, where, message))

        text = (skill / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        check_header(skill, text, report)
        check_contents(skill, args.online, report, cache)

        note = ""
        archive, state = package_state(skill)
        if args.package and state != "current":
            if any(level == "error" for level, _, _ in findings):
                report("error", archive.name, "not packaged: fix the errors first")
            else:
                build_package(skill, archive)
                note = f"  (built {archive.name})"
        elif state in ("stale", "unreadable"):
            report("error", archive.name, f"package is {state}; rebuild with --package")
        elif state == "missing":
            note = "  (no .skill file)"

        print(f"{skill.relative_to(root).as_posix() or skill.name}{note}")
        for level, where, message in findings:
            totals[level] += 1
            print(f"  {level.upper():5} {where}: {message}")

    problems = check_readme(root, skills)
    if problems:
        print("README.md")
        for message in problems:
            totals["error"] += 1
            print(f"  ERROR {message}")

    for archive in sorted(root.glob("*.skill")):
        if not (root / archive.stem / "SKILL.md").exists():
            totals["warn"] += 1
            print(f"{archive.name}\n  WARN  no source folder for this package")

    print(f"\n{len(skills)} skills, {totals['error']} errors, {totals['warn']} warnings")
    return 1 if totals["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
