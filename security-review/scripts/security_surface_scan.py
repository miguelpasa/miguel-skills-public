#!/usr/bin/env python3
"""Read-only security surface scanner for web/API repos and CI workflows.

Enumerates routes/handlers, dangerous code sinks, redacted secret-pattern hits
(never printing values), permissive CORS/cookie flags, and risky CI triggers.
Standard library only.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "target", ".next"}
TEXT_EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".go", ".rb", ".php", ".java", ".cs", ".yml", ".yaml", ".env", ".toml", ".json"}

ROUTE_PATTERNS = [
    ("js_express", re.compile(r"""(?<!@)\b(?:app|router)\.(get|post|put|patch|delete|all)\s*\(\s*['"]([^'"]+)['"]""", re.I)),
    ("py_fastapi_flask", re.compile(r"""@(?:app|router|bp)\.(?:route|get|post|put|patch|delete)\s*\(\s*['"]([^'"]+)['"]""", re.I)),
    ("go_http", re.compile(r"""(?:HandleFunc|Handle|GET|POST|PUT|PATCH|DELETE)\s*\(\s*['"]([^'"]+)['"]""")),
]

SINK_PATTERNS = [
    ("code_exec", "error", re.compile(r"""\b(?:eval|exec)\s*\(|new\s+Function\s*\(""")),
    ("shell_true", "error", re.compile(r"""\bsubprocess\.[A-Za-z_]+\([^)]*shell\s*=\s*True""")),
    ("raw_sql_interp", "error", re.compile(r"""\b(?:execute|query|raw)\s*\(\s*(?:f['"]|`[^`]*\$\{|['"][^'"]*SELECT\s.*%s|['"][^'"]*\+)""", re.I)),
    ("html_injection", "warn", re.compile(r"""dangerouslySetInnerHTML|innerHTML\s*=|v-html=""")),
    ("ssrf_fetch", "warn", re.compile(r"""169\.254\.169\.254|metadata\.google\.internal""")),
    ("permissive_cors", "warn", re.compile(r"""Access-Control-Allow-Origin['"]?\s*[:=]\s*['"]\*['"]|allow_origins\s*=\s*\[\s*['"]\*['"]\s*\]|cors\s*\(\s*\)""")),
    ("insecure_cookie", "warn", re.compile(r"""(?:httpOnly|httponly|secure)\s*[:=]\s*(?:false|False)""")),
    ("ci_pr_target", "error", re.compile(r"""\bpull_request_target\b""")),
    ("unpinned_action", "warn", re.compile(r"""^\s*(?:-\s*)?uses:\s*[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@(?![0-9a-f]{40}\b)[^\s#]+""")),
]

SECRET_RE = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{30,}"
    r"|github_pat_[A-Za-z0-9_]{30,}"
    r"|glpat-[A-Za-z0-9_-]{20,}"
    r"|xox[bpas]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{35}"
    r"|(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{32,}"
    r"|(?<![A-Za-z0-9])(?:sk|rk)_live_[A-Za-z0-9]{20,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY"
)


def scan_repo(root, max_files=2000):
    root = Path(root)
    routes = []
    findings = []
    scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            if scanned >= max_files:
                break
            path = Path(dirpath) / fname
            if path.suffix.lower() not in TEXT_EXTS and not fname.startswith(".env"):
                continue
            # Never read real test/example lockfiles unnecessarily
            if fname in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml"):
                continue
            rel = path.relative_to(root).as_posix()
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            scanned += 1
            for lineno, line in enumerate(text.splitlines(), 1):
                if SECRET_RE.search(line):
                    # Redact-first: never echo the matched secret value.
                    findings.append({
                        "level": "error",
                        "kind": "secret_pattern",
                        "where": f"{rel}:{lineno}",
                        "detail": "possible hardcoded secret/key (value redacted)",
                    })
                for rkind, rpat in ROUTE_PATTERNS:
                    m = rpat.search(line)
                    if m:
                        routes.append({"where": f"{rel}:{lineno}", "kind": rkind, "route": m.group(m.lastindex)})
                for skind, level, spat in SINK_PATTERNS:
                    if skind in ("ci_pr_target", "unpinned_action") and ".github/workflows/" not in rel:
                        continue
                    if spat.search(line):
                        findings.append({
                            "level": level,
                            "kind": skind,
                            "where": f"{rel}:{lineno}",
                            "detail": skind.replace("_", " "),
                        })

    return {
        "root": str(root),
        "files_scanned": scanned,
        "routes": routes,
        "findings": findings,
        "errors": sum(1 for f in findings if f["level"] == "error"),
        "warnings": sum(1 for f in findings if f["level"] == "warn"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="repository directory to scan")
    parser.add_argument("--max-files", type=int, default=2000)
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON report")
    args = parser.parse_args(argv)

    res = scan_repo(args.root, max_files=args.max_files)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Scanned {res['files_scanned']} file(s) | {len(res['routes'])} route(s) found")
        if res["routes"]:
            print("\nRoutes (seed your Route x Actor Authorization Matrix):")
            for r in res["routes"][:50]:
                print(f"  {r['where']}  {r['route']}")
            if len(res["routes"]) > 50:
                print(f"  ... ({len(res['routes']) - 50} more)")
        if res["findings"]:
            print("\nFindings:")
            for f in res["findings"][:100]:
                print(f"  {f['level'].upper():5} {f['where']} [{f['kind']}]: {f['detail']}")
        print(f"\n{res['errors']} errors, {res['warnings']} warnings")
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
