#!/usr/bin/env python3
"""Read-only agent boundary surface scanner.

Discovers harness/CI configs in a repo and flags toxic capability combinations
(Lethal Trifecta: private data + untrusted input + external egress/write),
wildcard permissions, self-modifiable agent configs, and unpinned CI actions.
Standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

CONFIG_GLOBS = [
    ".mcp.json",
    "mcp.json",
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".cursor/mcp.json",
    ".cursor/rules/*.mdc",
    ".vscode/mcp.json",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".github/workflows/*.yml",
    ".github/workflows/*.yaml",
    "Dockerfile",
    "Dockerfile.*",
]

PRIVATE_DATA_CUES = re.compile(r"\b(postgres|mysql|sqlite|sql|database|db|secret|vault|gmail|email|slack|drive|notion|crm|jira|github|memory|filesystem)\b", re.I)
UNTRUSTED_INPUT_CUES = re.compile(r"\b(fetch|web|browser|playwright|puppeteer|scrape|http|rss|email|gmail|slack|issue|pr|comment|rag|search)\b", re.I)
EXTERNAL_EGRESS_CUES = re.compile(r"\b(curl|wget|fetch|http|post|send|email|gmail|slack|webhook|deploy|publish|push|write|bash|shell|exec)\b", re.I)
WILDCARD_ALLOW = re.compile(r'["\']?(?:Bash\(\*\)|\*|0\.0\.0\.0/0|allow_all|autoApprove|dangerouslySkipPermissions)["\']?', re.I)
UNPINNED_ACTION = re.compile(r"^\s*(?:-\s*)?uses:\s*([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@(?!([0-9a-f]{40})\b)([^\s#]+)", re.M)
SELF_MOD_CUE = re.compile(r"\b(Write|Edit)\s*\(\s*['\"]?(?:AGENTS\.md|CLAUDE\.md|\.claude/|\.mcp\.json)", re.I)
SECRET_ENV = re.compile(r"\$\{\{\s*secrets\.", re.I)


def discover_files(root):
    seen = set()
    files = []
    for pattern in CONFIG_GLOBS:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and path not in seen:
                seen.add(path)
                files.append(path)
    return files


def scan_repo(root):
    root = Path(root)
    files = discover_files(root)
    findings = []
    capabilities = {"private_data": set(), "untrusted_input": set(), "external_egress": set()}
    mcp_servers = []

    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")

        if path.name in (".mcp.json", "mcp.json"):
            try:
                data = json.loads(text)
                servers = data.get("mcpServers") or data.get("servers") or {}
                if isinstance(servers, dict):
                    for sname, sdef in servers.items():
                        mcp_servers.append({"file": rel, "server": sname})
                        blob = f"{sname} {json.dumps(sdef)}"
                        if PRIVATE_DATA_CUES.search(blob):
                            capabilities["private_data"].add(f"mcp:{sname}")
                        if UNTRUSTED_INPUT_CUES.search(blob):
                            capabilities["untrusted_input"].add(f"mcp:{sname}")
                        if EXTERNAL_EGRESS_CUES.search(blob):
                            capabilities["external_egress"].add(f"mcp:{sname}")
            except ValueError:
                findings.append({"level": "warn", "file": rel, "kind": "invalid_json", "message": "could not parse JSON"})

        if path.name.startswith("settings") and ".claude" in rel:
            if WILDCARD_ALLOW.search(text):
                findings.append({"level": "error", "file": rel, "kind": "wildcard_permission", "message": "wildcard or skip-permission setting detected"})
            if SELF_MOD_CUE.search(text):
                findings.append({"level": "error", "file": rel, "kind": "self_modification", "message": "allows editing own agent instructions/config"})
            if PRIVATE_DATA_CUES.search(text):
                capabilities["private_data"].add(rel)
            if EXTERNAL_EGRESS_CUES.search(text):
                capabilities["external_egress"].add(rel)

        if ".github/workflows/" in rel:
            for match in UNPINNED_ACTION.finditer(text):
                findings.append({
                    "level": "warn",
                    "file": rel,
                    "kind": "unpinned_action",
                    "message": f"{match.group(1)}@{match.group(3)} is not pinned to a full commit SHA",
                })
            if re.search(r"\bpull_request_target\b", text):
                findings.append({"level": "error", "file": rel, "kind": "ci_privilege_risk", "message": "uses pull_request_target trigger"})
            if SECRET_ENV.search(text) and re.search(r"\b(?:claude|codex|copilot|agent|llm)\b", text, re.I):
                capabilities["private_data"].add(f"ci-secrets:{rel}")

        if WILDCARD_ALLOW.search(text) and not path.name.startswith("settings") and path.suffix != ".md":
            findings.append({"level": "warn", "file": rel, "kind": "broad_access", "message": "broad wildcard/network/auto-approve cue found"})

    trifecta = all(capabilities[k] for k in ("private_data", "untrusted_input", "external_egress"))
    if trifecta:
        findings.insert(0, {
            "level": "error",
            "file": "<capability-graph>",
            "kind": "lethal_trifecta",
            "message": (
                "toxic combination present: private_data "
                f"({sorted(capabilities['private_data'])[:4]}) + "
                f"untrusted_input ({sorted(capabilities['untrusted_input'])[:4]}) + "
                f"external_egress ({sorted(capabilities['external_egress'])[:4]})"
            ),
        })

    return {
        "root": str(root),
        "discovered_files": [p.relative_to(root).as_posix() for p in files],
        "mcp_servers": mcp_servers,
        "capabilities": {k: sorted(v) for k, v in capabilities.items()},
        "lethal_trifecta": trifecta,
        "findings": findings,
        "errors": sum(1 for f in findings if f["level"] == "error"),
        "warnings": sum(1 for f in findings if f["level"] == "warn"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="repository or config folder to inspect")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON output")
    args = parser.parse_args(argv)

    result = scan_repo(args.root)
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Discovered {len(result['discovered_files'])} config/instruction file(s), {len(result['mcp_servers'])} MCP server(s)")
        print(f"Lethal Trifecta detected: {'YES' if result['lethal_trifecta'] else 'no'}")
        for f in result["findings"]:
            print(f"  {f['level'].upper():5} {f['file']} [{f['kind']}]: {f['message']}")
        print(f"\n{result['errors']} errors, {result['warnings']} warnings")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
