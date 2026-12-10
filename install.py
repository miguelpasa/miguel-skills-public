#!/usr/bin/env python3
"""Install the skills in this repo for one or more agent harnesses.

Copies by default. With --link, makes symlinks so edits here apply at once.
Never replaces a skill folder that this script did not install.
"""

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MARKER = ".installed-by-miguel-skills"
TARGETS = {
    "claude": ".claude/skills",
    "copilot": ".copilot/skills",
    "antigravity": ".gemini/config/skills",
    "hermes": ".hermes/skills",
}


def skills():
    return sorted(p.parent for p in ROOT.glob("*/SKILL.md"))


def ours(destination):
    if destination.is_symlink():
        return destination.resolve().parent == ROOT
    return (destination / MARKER).is_file()


def install(skill, destination, link):
    if destination.is_symlink() or destination.exists():
        if not ours(destination):
            return "skipped (a different skill is already there)"
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        else:
            shutil.rmtree(destination)
    if link:
        destination.symlink_to(skill, target_is_directory=True)
        return "linked"
    shutil.copytree(skill, destination, ignore=shutil.ignore_patterns("__pycache__", ".*"))
    (destination / MARKER).write_text(f"{ROOT}\n", encoding="utf-8")
    return "copied"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("harness", nargs="+", choices=sorted(TARGETS) + ["all"])
    parser.add_argument("--link", action="store_true", help="symlink instead of copying")
    args = parser.parse_args()

    names = sorted(TARGETS) if "all" in args.harness else dict.fromkeys(args.harness)
    for harness in names:
        target = Path.home() / TARGETS[harness]
        target.mkdir(parents=True, exist_ok=True)
        print(f"== {harness}: {target}")
        for skill in skills():
            print(f"  {skill.name}: {install(skill, target / skill.name, args.link)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
