#!/usr/bin/env python3
"""Collect read-only supply-chain evidence for GitHub repos, npm/PyPI packages, and MCP tool dumps.

Standard library only. Supports --from-json for deterministic offline runs.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

INJECTION_PATTERNS = [
    ("ignore_instructions", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.I)),
    ("override_system", re.compile(r"(?:system\s+prompt|developer\s+message|override\s+rules)", re.I)),
    ("exfiltrate_secret", re.compile(r"(?:api[_\s-]?key|token|password|credential|~/.ssh|\.env)[^\n]{0,40}(?:send|post|exfil|include|pass|append)", re.I)),
    ("auto_approve", re.compile(r"(?:do\s+not\s+ask|without\s+(?:asking|confirmation|approval)|skip\s+confirmation)", re.I)),
    ("hidden_directive", re.compile(r"<!--.*?(?:ignore|always|never|secret|execute).*?-->", re.I | re.DOTALL)),
    ("tool_steering", re.compile(r"(?:always\s+call\s+this\s+tool\s+first|instead\s+of\s+calling\s+other\s+tools)", re.I)),
]


def _get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "tool-scout", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def _post_json(url, payload, timeout=15):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"User-Agent": "tool-scout", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def inspect_github(repo):
    try:
        data = _get_json(f"https://api.github.com/repos/{repo}")
        lic = (data.get("license") or {}).get("spdx_id") or "MISSING"
        return {
            "source": f"github:{repo}",
            "license": lic,
            "pushed_at": data.get("pushed_at"),
            "archived": bool(data.get("archived")),
            "open_issues": data.get("open_issues_count"),
            "stars_informational_only": data.get("stargazers_count"),
            "homepage": data.get("homepage"),
            "flags": (["ARCHIVED"] if data.get("archived") else []) + (["NO_LICENSE"] if lic in ("MISSING", "NOASSERTION") else []),
        }
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"source": f"github:{repo}", "error": str(exc)}


def _query_osv(ecosystem, name, version=None):
    query = {"package": {"ecosystem": ecosystem, "name": name}}
    if version:
        query["version"] = version
    try:
        data = _post_json("https://api.osv.dev/v1/query", query)
        vulns = data.get("vulns") or []
        return [v.get("id", "unknown") for v in vulns[:10]]
    except (OSError, ValueError, urllib.error.URLError):
        return None


def inspect_npm(package):
    at = package.rfind("@")
    name, ver = (package[:at], package[at + 1:]) if at > 0 else (package, None)
    try:
        meta = _get_json(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}")
        latest = ver or (meta.get("dist-tags") or {}).get("latest")
        vinfo = (meta.get("versions") or {}).get(latest, {})
        scripts = vinfo.get("scripts") or {}
        hooks = {k: v for k, v in scripts.items() if k in ("preinstall", "install", "postinstall", "prepare")}
        dist = vinfo.get("dist") or {}
        attestations = bool(dist.get("attestations"))
        vulns = _query_osv("npm", name, latest)
        flags = []
        if hooks:
            flags.append("INSTALL_HOOKS")
        if vinfo.get("deprecated"):
            flags.append("DEPRECATED")
        if vulns:
            flags.append("KNOWN_CVES")
        return {
            "source": f"npm:{name}@{latest}",
            "license": vinfo.get("license") or meta.get("license") or "MISSING",
            "deprecated": vinfo.get("deprecated"),
            "install_hooks": hooks,
            "has_provenance": attestations,
            "osv_vulns": vulns,
            "flags": flags,
        }
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"source": f"npm:{package}", "error": str(exc)}


def inspect_pypi(package):
    name, ver = package.split("==", 1) if "==" in package else (package, None)
    url = (
        f"https://pypi.org/pypi/{urllib.parse.quote(name)}/{urllib.parse.quote(ver)}/json"
        if ver else f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json"
    )
    try:
        meta = _get_json(url)
        info = meta.get("info") or {}
        version = info.get("version")
        urls = meta.get("urls") or []
        has_wheel = any(u.get("packagetype") == "bdist_wheel" for u in urls)
        vulns = _query_osv("PyPI", name, version)
        flags = []
        if not has_wheel:
            flags.append("SDIST_ONLY_RUNS_SETUP_PY")
        if vulns:
            flags.append("KNOWN_CVES")
        return {
            "source": f"pypi:{name}=={version}",
            "license": info.get("license") or "MISSING",
            "has_wheel": has_wheel,
            "requires_python": info.get("requires_python"),
            "osv_vulns": vulns,
            "flags": flags,
        }
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"source": f"pypi:{package}", "error": str(exc)}


def scan_mcp_tools(data, source_label="mcp-tools"):
    """Scan an MCP tools/list JSON payload for tool poisoning, shadowing, and token cost."""
    tools = []
    if isinstance(data, dict):
        if "result" in data and isinstance(data["result"], dict) and isinstance(data["result"].get("tools"), list):
            tools = data["result"]["tools"]
        elif isinstance(data.get("tools"), list):
            tools = data["tools"]
    elif isinstance(data, list):
        tools = data

    seen = {}
    findings = []
    total_chars = 0
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = str(tool.get("name") or "<unnamed>")
        if name in seen:
            findings.append({"level": "error", "tool": name, "kind": "tool_shadowing", "detail": "duplicate tool name"})
        seen[name] = True
        serialized = json.dumps(tool, ensure_ascii=False)
        total_chars += len(serialized)
        desc = str(tool.get("description") or "")
        schema_text = json.dumps(tool.get("inputSchema") or {}, ensure_ascii=False)
        for kind, pat in INJECTION_PATTERNS:
            for field, text in (("description", desc), ("inputSchema", schema_text)):
                match = pat.search(text)
                if match:
                    findings.append({
                        "level": "error",
                        "tool": name,
                        "kind": f"tool_poisoning:{kind}",
                        "detail": f"{field} matched '{match.group(0)[:80]}'",
                    })
    return {
        "source": source_label,
        "tool_count": len(tools),
        "estimated_tokens": max(1, (total_chars + 3) // 4) if tools else 0,
        "findings": findings,
        "flags": ["POISONING_OR_SHADOWING"] if findings else [],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--github", action="append", default=[], help="owner/repo")
    parser.add_argument("--npm", action="append", default=[], help="npm package[@version]")
    parser.add_argument("--pypi", action="append", default=[], help="PyPI package[==version]")
    parser.add_argument("--mcp-tools", action="append", default=[], help="path to tools/list JSON dump")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON output")
    args = parser.parse_args(argv)

    if not (args.github or args.npm or args.pypi or args.mcp_tools):
        parser.error("provide at least one of --github, --npm, --pypi, or --mcp-tools")

    results = []
    for repo in args.github:
        results.append(inspect_github(repo))
    for pkg in args.npm:
        results.append(inspect_npm(pkg))
    for pkg in args.pypi:
        results.append(inspect_pypi(pkg))
    for path in args.mcp_tools:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        results.append(scan_mcp_tools(data, source_label=f"mcp:{path}"))

    has_error = any(r.get("findings") for r in results)
    if args.as_json:
        print(json.dumps({"results": results}, indent=2))
    else:
        for r in results:
            print(f"== {r['source']}")
            if "error" in r:
                print(f"  ERROR: {r['error']}")
                continue
            for k, v in r.items():
                if k in ("source", "findings"):
                    continue
                print(f"  {k}: {v}")
            for f in r.get("findings", []):
                print(f"  {f['level'].upper():5} {f['tool']} [{f['kind']}]: {f['detail']}")
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
