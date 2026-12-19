#!/usr/bin/env python3
"""Hypothesis ledger and debug-probe hygiene guard for root-cause-debug.

Standard library only.
Subcommands:
  init        Create/reset a scratch hypothesis ledger JSON file
  add         Add a ranked hypothesis (H1..H5)
  fail        Record a falsified hypothesis (enforces 3-strike circuit breaker)
  scan-probes Scan git diff and untracked files for surviving [DEBUG-*] tags
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PROBE_RE = re.compile(r"\[DEBUG-[A-Za-z0-9_-]+\]")
MAX_STRIKES = 3


def load_ledger(path):
    p = Path(path)
    if not p.exists():
        return {"strikes": 0, "hypotheses": []}
    return json.loads(p.read_text(encoding="utf-8"))


def save_ledger(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def scan_probes(root, pattern=PROBE_RE):
    root = Path(root)
    hits = []
    diff = subprocess.run(["git", "diff", "HEAD"], cwd=root, capture_output=True, text=True)
    if diff.returncode == 0:
        cur_file = "<diff>"
        for line in diff.stdout.splitlines():
            if line.startswith("+++ b/"):
                cur_file = line[6:]
            elif line.startswith("+") and not line.startswith("+++") and pattern.search(line):
                hits.append({"file": cur_file, "line": line[1:].strip()[:120]})
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=root, capture_output=True, text=True
    )
    if untracked.returncode == 0:
        for rel in untracked.stdout.splitlines():
            fpath = root / rel
            if not fpath.is_file():
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for idx, ln in enumerate(text.splitlines(), 1):
                if pattern.search(ln):
                    hits.append({"file": f"{rel}:{idx}", "line": ln.strip()[:120]})
    return hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="create/reset scratch hypothesis ledger")
    p_init.add_argument("ledger")

    p_add = sub.add_parser("add", help="record a hypothesis and falsification check")
    p_add.add_argument("ledger")
    p_add.add_argument("hypothesis")
    p_add.add_argument("--check", default="", help="command or observation that falsifies it")

    p_fail = sub.add_parser("fail", help="mark a hypothesis falsified and check 3-strike breaker")
    p_fail.add_argument("ledger")
    p_fail.add_argument("id", help="hypothesis id, e.g. H1")
    p_fail.add_argument("--evidence", required=True)

    p_scan = sub.add_parser("scan-probes", help="ensure zero [DEBUG-*] tags remain in git diff or untracked files")
    p_scan.add_argument("root", nargs="?", default=".")
    p_scan.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "init":
        save_ledger(args.ledger, {"strikes": 0, "hypotheses": []})
        print(f"Initialized ledger: {args.ledger}")
        return 0
    if args.cmd == "add":
        data = load_ledger(args.ledger)
        hid = f"H{len(data['hypotheses']) + 1}"
        data["hypotheses"].append({"id": hid, "text": args.hypothesis, "check": args.check, "status": "open", "evidence": ""})
        save_ledger(args.ledger, data)
        print(f"Added {hid}: {args.hypothesis}")
        return 0
    if args.cmd == "fail":
        data = load_ledger(args.ledger)
        found = next((h for h in data["hypotheses"] if h["id"] == args.id), None)
        if not found:
            print(f"Error: unknown hypothesis {args.id}", file=sys.stderr)
            return 2
        found["status"] = "falsified"
        found["evidence"] = args.evidence
        data["strikes"] += 1
        save_ledger(args.ledger, data)
        print(f"Falsified {args.id} (strikes: {data['strikes']}/{MAX_STRIKES})")
        if data["strikes"] >= MAX_STRIKES:
            print("CIRCUIT BREAKER: 3 hypotheses failed. Remove any [DEBUG-*] probes, summarize evidence, and ask the user.")
            return 3
        return 0
    if args.cmd == "scan-probes":
        hits = scan_probes(args.root)
        if args.as_json:
            print(json.dumps({"hits": hits, "clean": not hits}, indent=2))
        elif hits:
            print(f"Found {len(hits)} surviving debug probe(s):")
            for h in hits:
                print(f"  {h['file']}: {h['line']}")
        else:
            print("Clean: no surviving [DEBUG-*] probes found.")
        return 1 if hits else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
