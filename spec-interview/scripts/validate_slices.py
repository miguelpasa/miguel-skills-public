#!/usr/bin/env python3
"""Validate vertical-slice tickets for acyclic dependencies and journey traceability.

Standard library only. Parses Markdown slice files produced by spec-interview
looking for:
  - Slice headings: `## Slice S1: ...` (or `### S1: ...`)
  - `Blocked by:` / `Dependencies:` listing slice IDs or `none`
  - `Journeys:` listing user-journey IDs (e.g. `J1, J2`)
  - `Acceptance / test:` presence
"""

import argparse
import json
import re
import sys
from pathlib import Path

SLICE_HDR = re.compile(r"^#{2,3}\s+(?:Slice\s+)?(S\d+)\b[:\s—-]*(.*)$", re.I)
BLOCKED_RE = re.compile(r"^\s*[-*]?\s*\**(?:Blocked by|Dependencies)\**:?\s*(.*)$", re.I)
JOURNEY_RE = re.compile(r"^\s*[-*]?\s*\**Journeys?\**:?\s*(.*)$", re.I)
TEST_RE = re.compile(r"^\s*[-*]?\s*\**(?:Acceptance|Behavioral test|Test|Verify)\**:?\s*(.+)$", re.I)
DECLARED_JOURNEY_RE = re.compile(r"^\s*[-*]?\s*\**(J\d+)\b[:\s—-]+", re.M)
ID_RE = re.compile(r"\bS\d+\b", re.I)
JID_RE = re.compile(r"\bJ\d+\b", re.I)


def parse_spec(text):
    declared_journeys = sorted(set(m.upper() for m in DECLARED_JOURNEY_RE.findall(text)))
    slices = []
    cur = None
    for line in text.splitlines():
        hm = SLICE_HDR.match(line)
        if hm:
            cur = {"id": hm.group(1).upper(), "title": hm.group(2).strip(), "blocked_by": [], "journeys": [], "has_test": False}
            slices.append(cur)
            continue
        if cur is None:
            continue
        bm = BLOCKED_RE.match(line)
        if bm:
            cur["blocked_by"] = sorted(set(x.upper() for x in ID_RE.findall(bm.group(1))))
        jm = JOURNEY_RE.match(line)
        if jm:
            cur["journeys"] = sorted(set(x.upper() for x in JID_RE.findall(jm.group(1))))
        if TEST_RE.match(line):
            cur["has_test"] = True
    return declared_journeys, slices


def validate(text):
    declared_journeys, slices = parse_spec(text)
    findings = []
    ids = {s["id"] for s in slices}
    if not slices:
        findings.append({"level": "error", "where": "<spec>", "message": "no slice headings (e.g. '## Slice S1: ...') found"})
        return {"slices": [], "declared_journeys": declared_journeys, "findings": findings, "errors": 1, "warnings": 0}

    seen = set()
    graph = {}
    covered_journeys = set()
    for s in slices:
        sid = s["id"]
        if sid in seen:
            findings.append({"level": "error", "where": sid, "message": f"duplicate slice ID {sid}"})
        seen.add(sid)
        graph[sid] = []
        for dep in s["blocked_by"]:
            if dep == sid:
                findings.append({"level": "error", "where": sid, "message": "slice blocks itself"})
            elif dep not in ids:
                findings.append({"level": "error", "where": sid, "message": f"unknown dependency '{dep}'"})
            else:
                graph[sid].append(dep)
        if not s["has_test"]:
            findings.append({"level": "warn", "where": sid, "message": "missing behavioral acceptance/test criterion"})
        if declared_journeys and not s["journeys"]:
            findings.append({"level": "warn", "where": sid, "message": "does not map to any journey ID (J1, ...)"})
        covered_journeys.update(s["journeys"])

    # Cycle detection (DFS 3-color)
    state = {}

    def visit(node, stack):
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycle = " -> ".join(stack[stack.index(nxt):] + [nxt]) if nxt in stack else f"{node} -> {nxt}"
                findings.append({"level": "error", "where": node, "message": f"dependency cycle detected: {cycle}"})
            elif state.get(nxt, 0) == 0:
                visit(nxt, stack + [nxt])
        state[node] = 2

    for sid in sorted(graph):
        if state.get(sid, 0) == 0:
            visit(sid, [sid])

    uncovered = sorted(set(declared_journeys) - covered_journeys)
    for j in uncovered:
        findings.append({"level": "error", "where": j, "message": f"declared journey {j} is not covered by any slice"})

    return {
        "slice_count": len(slices),
        "declared_journeys": declared_journeys,
        "covered_journeys": sorted(covered_journeys),
        "findings": findings,
        "errors": sum(1 for f in findings if f["level"] == "error"),
        "warnings": sum(1 for f in findings if f["level"] == "warn"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", help="path to Markdown spec/slices file")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    text = Path(args.spec).read_text(encoding="utf-8")
    res = validate(text)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Slices: {res.get('slice_count', 0)} | Journeys covered: {len(res.get('covered_journeys', []))}/{len(res.get('declared_journeys', []))}")
        for f in res["findings"]:
            print(f"  {f['level'].upper():5} {f['where']}: {f['message']}")
        print(f"\n{res['errors']} errors, {res['warnings']} warnings")
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
