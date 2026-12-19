#!/usr/bin/env python3
"""Lint an MCP tools/list JSON dump for token budget, schema, and safety issues.

Standard library only. Accepts either {"tools": [...]} or a JSON array of tools.
"""

import argparse
import json
import re
import sys
from pathlib import Path

LIST_VERB = re.compile(r"^(list|search|find|query|get_all|browse)_|_(list|all|search)$", re.I)
MUTATE_VERB = re.compile(r"^(create|update|delete|remove|send|post|write|apply|execute|run|deploy|charge)_", re.I)
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "into", "is", "it", "not", "of", "on", "or", "the", "this", "to", "use", "when", "with",
}


def estimate_tokens(obj):
    text = json.dumps(obj, ensure_ascii=False)
    return max(1, (len(text) + 3) // 4)


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOPWORDS}


def _jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def load_tools(source):
    raw = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    data = json.loads(raw)
    if isinstance(data, dict):
        if "result" in data and isinstance(data["result"], dict) and "tools" in data["result"]:
            return data["result"]["tools"]
        if "tools" in data and isinstance(data["tools"], list):
            return data["tools"]
    if isinstance(data, list):
        return data
    raise ValueError("Expected a JSON list of tools or an object containing a 'tools' array")


def lint_tools(tools, max_tokens=4000, max_tools=20):
    findings = []
    per_tool = []
    total_tokens = 0

    for tool in tools:
        if not isinstance(tool, dict):
            findings.append(("error", "<unknown>", "tool entry is not an object"))
            continue
        name = str(tool.get("name") or "<unnamed>")
        desc = str(tool.get("description") or "").strip()
        inp = tool.get("inputSchema") if isinstance(tool.get("inputSchema"), dict) else {}
        props = inp.get("properties") if isinstance(inp.get("properties"), dict) else {}
        ann = tool.get("annotations") if isinstance(tool.get("annotations"), dict) else None
        toks = estimate_tokens(tool)
        total_tokens += toks
        per_tool.append({"name": name, "tokens": toks, "description": desc})

        if not desc:
            findings.append(("error", name, "missing description"))
        elif len(desc) < 25:
            findings.append(("warn", name, f"description is very short ({len(desc)} chars); state job, when, and when not"))
        elif len(desc) > 600:
            findings.append(("warn", name, f"description is long ({len(desc)} chars); trim to protect every-turn token budget"))

        if "inputSchema" not in tool:
            findings.append(("error", name, "missing inputSchema"))

        if "outputSchema" not in tool:
            findings.append(("warn", name, "missing outputSchema (spec 2025-06-18 structuredContent)"))

        if LIST_VERB.search(name):
            lower_props = {k.lower() for k in props}
            if not (lower_props & {"limit", "page_size", "pagesize", "max_results", "top", "first"}):
                findings.append(("warn", name, "list/search tool has no limit/page_size parameter (unbounded output risk)"))
            if not (lower_props & {"cursor", "page", "offset", "next_cursor", "after"}):
                findings.append(("warn", name, "list/search tool has no pagination parameter (cursor/page/offset)"))

        if MUTATE_VERB.search(name):
            lower_props = {k.lower() for k in props}
            if not (lower_props & {"dry_run", "dryrun", "preview", "validate_only"}):
                findings.append(("warn", name, "mutating tool lacks dry_run/preview parameter"))
            if not (lower_props & {"idempotency_key", "idempotencykey", "request_id"}):
                findings.append(("warn", name, "mutating tool lacks idempotency_key parameter"))

        if ann is None:
            findings.append(("warn", name, "missing annotations (spec defaults: readOnlyHint=false, destructiveHint=true, openWorldHint=true)"))
        else:
            if "readOnlyHint" not in ann:
                findings.append(("warn", name, "annotations omit readOnlyHint (defaults to false)"))
            if ann.get("readOnlyHint") is False and "destructiveHint" not in ann:
                findings.append(("warn", name, "annotations omit destructiveHint on non-read-only tool (defaults to true)"))
            if "openWorldHint" not in ann:
                findings.append(("warn", name, "annotations omit openWorldHint (defaults to true)"))

    # Near-duplicate tool descriptions
    for i in range(len(per_tool)):
        wi = _words(per_tool[i]["description"])
        for j in range(i + 1, len(per_tool)):
            wj = _words(per_tool[j]["description"])
            sim = _jaccard(wi, wj)
            if sim >= 0.6 and len(wi) >= 4:
                findings.append((
                    "warn",
                    f"{per_tool[i]['name']} <-> {per_tool[j]['name']}",
                    f"high description overlap (Jaccard {sim:.2f}); consider merging or clarifying when-not",
                ))

    if len(tools) > max_tools:
        findings.append(("warn", "<surface>", f"{len(tools)} tools exceeds recommended budget ({max_tools}); merge or consider code mode"))
    if total_tokens > max_tokens:
        findings.append(("warn", "<surface>", f"estimated tool-list cost ~{total_tokens} tokens exceeds budget ({max_tokens})"))

    return {
        "tool_count": len(tools),
        "estimated_tokens": total_tokens,
        "tools": [{"name": t["name"], "tokens": t["tokens"]} for t in sorted(per_tool, key=lambda x: -x["tokens"])],
        "findings": [{"level": lv, "tool": tl, "message": msg} for lv, tl, msg in findings],
        "errors": sum(1 for lv, _, _ in findings if lv == "error"),
        "warnings": sum(1 for lv, _, _ in findings if lv == "warn"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", help="path to tools/list JSON dump, or '-' for stdin")
    parser.add_argument("--max-tokens", type=int, default=4000, help="warn above this total token estimate")
    parser.add_argument("--max-tools", type=int, default=20, help="warn above this tool count")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON report")
    args = parser.parse_args(argv)

    try:
        tools = load_tools(args.source)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    report = lint_tools(tools, max_tokens=args.max_tokens, max_tools=args.max_tools)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"MCP surface: {report['tool_count']} tools, ~{report['estimated_tokens']} tokens")
        for t in report["tools"]:
            print(f"  {t['name']}: ~{t['tokens']} tokens")
        if report["findings"]:
            print("")
            for f in report["findings"]:
                print(f"  {f['level'].upper():5} {f['tool']}: {f['message']}")
        print(f"\n{report['errors']} errors, {report['warnings']} warnings")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
