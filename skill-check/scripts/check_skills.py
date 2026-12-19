#!/usr/bin/env python3
"""Validate a folder of skills and keep their .skill packages current.

Standard library only. Add "skill-check: ignore" to a line to skip it.
"""

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
SKIP_DIRS = {"node_modules", "__pycache__", "venv"}
IGNORE = "skill-check: ignore"
MAX_SKILL_LINES = 300

SECRET = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{30,}"
    r"|github_pat_[A-Za-z0-9_]{30,}"
    r"|glpat-[A-Za-z0-9_-]{20,}"
    r"|xox[bpas]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{35}"
    r"|(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{32,}"
    r"|(?<![A-Za-z0-9])(?:sk|rk)_live_[A-Za-z0-9]{20,}"
    r"|npm_[A-Za-z0-9]{30,}"
    r"|pypi-[A-Za-z0-9_-]{30,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY"
    r"|://[^/\s:@]+:[^/\s@]+@"
)
HOME_PATH = re.compile(r"((?<![\w.])(?:/Users/|/home/)|[A-Za-z]:[/\\]Users[/\\])[A-Za-z0-9._-]+")
# `npx [-y|--yes] pkg[@ver]` and JSON/Python forms `["-y", "pkg[@ver]"]`
NPM = re.compile(
    r"""(?:\bnpx\s+(?:(?:-y|--yes)\s+)?|["'](?:-y|--yes)["']\s*,\s*["'])(@?[a-z0-9][\w./-]*(?:@[0-9A-Za-z._-]+)?)"""
)
# uvx is only a command at the start of a line or code span; elsewhere it is prose.
PYPI = re.compile(
    r"""(?:(?:^\s*(?:\$\s+)?|`)uvx\s+(?:--from\s+)?|["']uvx["']\s*,\s*["']args["']\s*:\s*\[\s*(?:["']--from["']\s*,\s*)?["'])([A-Za-z0-9][\w.-]*(?:==[0-9A-Za-z._+-]+)?)"""
)
MULTILINE_UVX = re.compile(
    r"""["']command["']\s*:\s*["']uvx["']\s*,\s*["']args["']\s*:\s*\[\s*(?:["']--from["']\s*,\s*)?["']([A-Za-z0-9][\w.-]*(?:==[0-9A-Za-z._+-]+)?)["']""",
    re.DOTALL,
)
RISKY_SHELL = re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh)\b", re.I)
LOCAL_REF = re.compile(r"(?<![/\w-])((?:references|scripts|assets)/[\w./-]*\w)")
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})")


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


def _strip_matching_quotes(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def frontmatter(text):
    """Top-level keys of the YAML header. Handles plain, quoted and block values."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not match:
        return None
    data, key = {}, None
    for line in match.group(1).splitlines():
        if line.strip().startswith("#"):
            continue
        top = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if top:
            key, value = top.group(1), top.group(2).strip()
            data[key] = "" if value in ("|", ">", "|-", ">-") else _strip_matching_quotes(value)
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
    compatibility = meta.get("compatibility", "")
    if len(compatibility) > 500:
        report("error", "SKILL.md", f"compatibility is {len(compatibility)} characters (limit 500)")
    line_count = len(text.splitlines())
    if line_count > MAX_SKILL_LINES:
        report(
            "warn",
            "SKILL.md",
            f"SKILL.md is {line_count} lines (recommended <= {MAX_SKILL_LINES}; move detail to references/)",
        )


def _split_npm_spec(package):
    """Split pkg@version into (name, version_or_none), keeping @scope intact."""
    at = package.rfind("@")
    if at > 0:
        name, version = package[:at], package[at + 1:]
        if version in ("latest", "next", "beta", "alpha"):
            return name, None
        return name, version
    return package, None


def _split_pypi_spec(package):
    if "==" in package:
        name, version = package.split("==", 1)
        return name, version
    return package, None


def lookup(kind, package):
    """Return a problem with a published package (and optional pinned version), or None."""
    if kind == "npm":
        name, version = _split_npm_spec(package)
        target = urllib.parse.quote(version, safe=".") if version else "latest"
        url = f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}/{target}"
    else:
        name, version = _split_pypi_spec(package)
        if version:
            url = f"https://pypi.org/pypi/{urllib.parse.quote(name)}/{urllib.parse.quote(version)}/json"
        else:
            url = f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json"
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


def _normalize_npm_match(raw):
    name, version = _split_npm_spec(raw)
    return f"{name}@{version}" if version else name


def _record_package(kind, package, where, report, cache):
    if (kind, package) not in cache:
        cache[kind, package] = lookup(kind, package)
    if cache[kind, package]:
        level, message = cache[kind, package]
        report(level, where, message)


def check_contents(skill, online, report, cache):
    for path in skill_files(skill):
        relative = path.relative_to(skill).as_posix()
        raw_bytes = path.read_bytes()
        try:
            full_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            report("warn", relative, "file is not valid UTF-8; scanning decoded text for secrets")
            full_text = raw_bytes.decode("utf-8", errors="replace")
        lines = full_text.splitlines()
        fence_char = None
        fence_len = 0
        for number, line in enumerate(lines, 1):
            where = f"{relative}:{number}"
            if SECRET.search(line):  # never skippable, and the value is never printed
                report("error", where, "looks like a secret or private key")
            fence_match = FENCE.match(line)
            if fence_match:
                marker = fence_match.group(2)
                if fence_char is None:
                    fence_char, fence_len = marker[0], len(marker)
                    continue
                if marker[0] == fence_char and len(marker) >= fence_len:
                    fence_char, fence_len = None, 0
                    continue
            if IGNORE in line:
                continue
            if HOME_PATH.search(line):
                report("warn", where, "hard-coded home directory path")
            if RISKY_SHELL.search(line):
                report("warn", where, "pipe-to-shell remote execution pattern detected")  # skill-check: ignore
            if relative.endswith(".md"):
                inline_spans = re.findall(r"`([^`]+)`", line)
                for ref in LOCAL_REF.findall(line):
                    # Check references in links, inline code spans, or fenced blocks.
                    if fence_char is not None or f"({ref})" in line or any(ref in span for span in inline_spans):
                        if not (skill / ref).is_file() and not (path.parent / ref).is_file():
                            report("error", where, f"refers to missing file '{ref}'")
            if not online:
                continue
            for package in NPM.findall(line):
                _record_package("npm", _normalize_npm_match(package), where, report, cache)
            for package in PYPI.findall(line):
                _record_package("PyPI", package, where, report, cache)

        if online:
            for match in MULTILINE_UVX.finditer(full_text):
                line_no = full_text.count("\n", 0, match.start()) + 1
                if IGNORE in lines[line_no - 1]:
                    continue
                _record_package("PyPI", match.group(1), f"{relative}:{line_no}", report, cache)


def normalized_bytes(path):
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    except UnicodeDecodeError:
        return raw


def expected_package(skill):
    return {
        f"{skill.name}/{path.relative_to(skill).as_posix()}": normalized_bytes(path)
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
    fd, tmp_name = tempfile.mkstemp(dir=archive.parent, suffix=".skill.tmp")
    os.close(fd)
    temporary = Path(tmp_name)
    try:
        with zipfile.ZipFile(temporary, "w") as zf:
            for name, content in sorted(expected_package(skill).items()):
                info = zipfile.ZipInfo(name)  # fixed date: same content, same bytes
                info.compress_type = zipfile.ZIP_DEFLATED
                is_script = "/scripts/" in name
                info.external_attr = (0o755 if is_script else 0o644) << 16
                zf.writestr(info, content)
        os.replace(temporary, archive)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise


def _readme_skill_names(text):
    """Extract backticked skill names from | Skill | tables, or all tables if none."""
    lines = text.splitlines()
    scoped = set()
    in_skill_table = False
    found_skill_header = False
    for line in lines:
        stripped = line.strip()
        if re.match(r"^\|\s*Skill\s*\|", stripped, re.I):
            found_skill_header = True
            in_skill_table = True
            continue
        if in_skill_table:
            if not stripped.startswith("|"):
                in_skill_table = False
                continue
            if re.match(r"^\|\s*[-:]+", stripped):
                continue
            row = re.match(r"^\|\s*`([a-z0-9-]+)`\s*\|", stripped)
            if row:
                scoped.add(row.group(1))
    if found_skill_header:
        return scoped
    return set(re.findall(r"^\|\s*`([a-z0-9-]+)`\s*\|", text, re.MULTILINE))


def check_readme(root, skills):
    """In an installable collection, the README table and the folders must agree."""
    readme = root / "README.md"
    if not (readme.exists() and (root / "install.py").exists()):
        return []
    text = readme.read_text(encoding="utf-8", errors="replace")
    listed = _readme_skill_names(text)
    names = {skill.name for skill in skills}
    return [f"no table row for skill '{n}'" for n in sorted(names - listed)] + [
        f"table lists '{n}', which has no folder" for n in sorted(listed - names)
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="folder that holds the skills")
    parser.add_argument("--online", action="store_true", help="check npm and PyPI packages")
    parser.add_argument("--package", action="store_true", help="rebuild .skill files")
    parser.add_argument("--dry-run", action="store_true", help="report packaging actions without writing")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON report")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    skills = list(find_skills(root))
    if not skills:
        if args.as_json:
            print(json.dumps({"skills": [], "errors": 0, "warnings": 0, "error": f"No SKILL.md found under {root}"}))
        else:
            print(f"No SKILL.md found under {root}", file=sys.stderr)
        return 2

    totals = {"error": 0, "warn": 0}
    cache = {}
    json_results = []
    tracks_packages = (root / "install.py").exists() and any(
        (root / a.stem / "SKILL.md").exists() for a in root.glob("*.skill")
    )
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
            elif args.dry_run:
                note = f"  (would build {archive.name})"
            else:
                build_package(skill, archive)
                note = f"  (built {archive.name})"
        elif state in ("stale", "unreadable"):
            report("error", archive.name, f"package is {state}; rebuild with --package")
        elif state == "missing":
            if tracks_packages:
                report("error", archive.name, "package is missing; build with --package")
            else:
                note = "  (no .skill file)"

        rel = skill.relative_to(root).as_posix()
        label = skill.name if rel == "." else rel
        for level, _, _ in findings:
            totals[level] += 1
        json_results.append({
            "skill": label,
            "package_state": state,
            "note": note.strip(),
            "findings": [{"level": lv, "where": wh, "message": msg} for lv, wh, msg in findings],
        })
        if not args.as_json:
            print(f"{label}{note}")
            for level, where, message in findings:
                print(f"  {level.upper():5} {where}: {message}")

    problems = check_readme(root, skills)
    if problems:
        totals["error"] += len(problems)
        if not args.as_json:
            print("README.md")
            for message in problems:
                print(f"  ERROR {message}")

    orphans = []
    for archive in sorted(root.glob("*.skill")):
        if not (root / archive.stem / "SKILL.md").exists():
            orphans.append(archive.name)
            totals["warn"] += 1
            if not args.as_json:
                print(f"{archive.name}\n  WARN  no source folder for this package")

    if args.as_json:
        print(json.dumps({
            "skills": json_results,
            "readme_problems": problems,
            "orphan_packages": orphans,
            "skill_count": len(skills),
            "errors": totals["error"],
            "warnings": totals["warn"],
        }, indent=2))
    else:
        print(f"\n{len(skills)} skills, {totals['error']} errors, {totals['warn']} warnings")
    return 1 if totals["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
