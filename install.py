#!/usr/bin/env python3
"""Install the skills in this repo for one or more agent harnesses.

Copies by default. With --link, makes symlinks so edits here apply at once.
Never replaces or removes a skill folder that this script did not install.
"""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MARKER = ".installed-by-miguel-skills"
DEFAULT_EXCLUDED = {"hello-world", "add-skill"}


def _copilot_skills(home):
    copilot_home = os.environ.get("COPILOT_HOME")
    base = Path(copilot_home) if copilot_home else home / ".copilot"
    return base / "skills"


TARGETS = {
    "claude": lambda home: home / ".claude/skills",
    "copilot": _copilot_skills,
    "antigravity": lambda home: home / ".gemini/config/skills",
    "hermes": lambda home: home / ".hermes/skills",
    "agents": lambda home: home / ".agents/skills",
    "cursor": lambda home: home / ".cursor/skills",
    "codex": lambda home: home / ".codex/skills",
    "openclaw": lambda home: home / ".openclaw/skills",
}


def skills():
    return sorted(p.parent for p in ROOT.glob("*/SKILL.md"))


def selected_skills(all_skills, only=None, exclude=None, include_examples=False):
    if only:
        wanted = set(only)
        return [s for s in all_skills if s.name in wanted]
    skip = set(exclude or ())
    if not include_examples:
        skip |= DEFAULT_EXCLUDED
    return [s for s in all_skills if s.name not in skip]


def ours(destination):
    if destination.is_symlink():
        try:
            return destination.resolve().parent == ROOT
        except OSError:
            return False
    marker = destination / MARKER
    if not marker.is_file():
        return False
    try:
        recorded = marker.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return not recorded or Path(recorded).resolve() == ROOT


def _remove_path(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def _atomic_copy(skill, destination):
    parent = destination.parent
    tmp_dir = Path(tempfile.mkdtemp(prefix=f".{skill.name}.", dir=parent))
    staged = tmp_dir / skill.name
    backup = None
    try:
        shutil.copytree(skill, staged, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        (staged / MARKER).write_text(f"{ROOT}\n", encoding="utf-8")
        if destination.is_symlink() or destination.exists():
            if destination.is_symlink() or destination.is_file():
                backup = tmp_dir / ".backup_link"
                destination.replace(backup)
            else:
                backup = tmp_dir / ".backup_dir"
                os.replace(destination, backup)
        os.replace(staged, destination)
    except Exception:
        if backup is not None and not destination.exists() and not destination.is_symlink():
            try:
                os.replace(backup, destination)
            except OSError:
                pass
        raise
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)


def install(skill, destination, link, dry_run=False):
    exists = destination.is_symlink() or destination.exists()
    if exists and not ours(destination):
        return "skipped (a different skill is already there)"
    if dry_run:
        verb = "link" if link else "copy"
        return f"would {verb}" if not exists else f"would re-{verb}"
    if link:
        if exists:
            _remove_path(destination)
        destination.symlink_to(skill, target_is_directory=True)
        return "linked"
    _atomic_copy(skill, destination)
    return "copied"


def uninstall_skill(destination, dry_run=False):
    if not (destination.is_symlink() or destination.exists()):
        return "not installed"
    if not ours(destination):
        return "skipped (a different skill is already there)"
    if dry_run:
        return "would remove"
    _remove_path(destination)
    return "removed"


def prune_stale(target, known_names, dry_run=False):
    results = []
    if not target.is_dir():
        return results
    for entry in sorted(target.iterdir()):
        if entry.name.startswith(".") or entry.name in known_names:
            continue
        if ours(entry):
            if dry_run:
                results.append((entry.name, "would prune"))
            else:
                _remove_path(entry)
                results.append((entry.name, "pruned"))
    return results


def _resolve_targets(args):
    home = Path(args.home).expanduser().resolve() if args.home else Path.home()
    resolved = []
    if args.target:
        resolved.append(("custom", Path(args.target).expanduser().resolve()))
    if args.harness:
        names = sorted(TARGETS) if "all" in args.harness else list(dict.fromkeys(args.harness))
        for harness in names:
            resolved.append((harness, TARGETS[harness](home)))
    return resolved


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "harness",
        nargs="*",
        choices=sorted(TARGETS) + ["all"],
        help="agent harness(es) to install into, or 'all'",
    )
    parser.add_argument("--target", help="install directly into a custom directory")
    parser.add_argument("--home", help="override home directory (useful for safe testing)")
    parser.add_argument("--link", action="store_true", help="symlink instead of copying")
    parser.add_argument("--only", nargs="+", help="install or uninstall only these skill names")
    parser.add_argument("--exclude", nargs="+", help="skip these skill names")
    parser.add_argument(
        "--include-examples",
        action="store_true",
        help="include example/repo-helper skills (hello-world, add-skill)",
    )
    parser.add_argument("--uninstall", action="store_true", help="remove skills installed from here")
    parser.add_argument("--prune", action="store_true", help="remove stale skills no longer in this repo")
    parser.add_argument("--dry-run", action="store_true", help="preview changes without modifying disk")
    args = parser.parse_args(argv)

    if not args.harness and not args.target:
        parser.error("provide at least one harness (or 'all') or --target <dir>")

    all_skills = skills()
    known_names = {s.name for s in all_skills}
    if args.only:
        unknown = sorted(set(args.only) - known_names)
        if unknown:
            print(f"Error: unknown skill(s): {', '.join(unknown)}", file=sys.stderr)
            return 2

    chosen = selected_skills(
        all_skills,
        only=args.only,
        exclude=args.exclude,
        include_examples=args.include_examples or args.uninstall,
    )

    for label, target in _resolve_targets(args):
        if not args.dry_run and not args.uninstall:
            target.mkdir(parents=True, exist_ok=True)
        print(f"== {label}: {target}")
        if args.uninstall:
            if not target.is_dir():
                print("  (directory does not exist)")
                continue
            for skill in chosen:
                status = uninstall_skill(target / skill.name, dry_run=args.dry_run)
                if status != "not installed" or args.only:
                    print(f"  {skill.name}: {status}")
            continue

        for skill in chosen:
            try:
                status = install(skill, target / skill.name, args.link, dry_run=args.dry_run)
            except OSError as error:
                if args.link:
                    print(
                        f"Error: could not create symlink for {skill.name} ({error}).\n"
                        "On Windows, enable Developer Mode (Settings > System > For developers) "
                        "or re-run without --link to copy instead.",
                        file=sys.stderr,
                    )
                    return 1
                raise
            print(f"  {skill.name}: {status}")

        if args.prune:
            for name, status in prune_stale(target, known_names, dry_run=args.dry_run):
                print(f"  {name}: {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
