#!/usr/bin/env python3
"""Add animation-focused MCP servers to an agent harness's user config."""

import argparse
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOKEN_VAR = "GITHUB_PERSONAL_ACCESS_TOKEN"
GITHUB_URL = "https://api.githubcopilot.com/mcp"
VSCODE_INPUT = "github-token"


def vscode_profile():
    if sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "Code/User/mcp.json"


# harness: (label, config file, top-level key)
HARNESSES = {
    "claude": ("Claude Code", lambda: Path.home() / ".claude.json", "mcpServers"),
    "copilot": (
        "Copilot",
        lambda: Path(os.environ.get("COPILOT_HOME") or Path.home() / ".copilot")
        / "mcp-config.json",
        "mcpServers",
    ),
    "vscode": ("VS Code (profile mcp.json)", vscode_profile, "servers"),
    "antigravity": (
        "Antigravity",
        lambda: Path.home() / ".gemini/config/mcp_config.json",
        "mcpServers",
    ),
    # YAML config: the script prints a snippet instead of editing it.
    "hermes": ("Hermes Agent", lambda: Path.home() / ".hermes/config.yaml", "mcp_servers"),
}

CORE_SERVERS = {
    "playwright": {
        "command": "npx",
        "args": ["-y", "@playwright/mcp@0.0.88"],
    },
    "browser-tools": {
        "command": "npx",
        "args": ["-y", "@agentdeskai/browser-tools-mcp@2.0.4"],
    },
    "context7": {
        "command": "npx",
        "args": ["-y", "@upstash/context7-mcp@4.9.14"],
    },
}


def extra_servers():
    memory_file = str(Path.home() / ".mcp-memory" / "memory.jsonl")
    return {
        "fetch": {
            "command": "uvx",
            "args": ["mcp-server-fetch==2026.12.11"],
        },
        "memory": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-memory@2.2.3"],
            "env": {"MEMORY_FILE_PATH": memory_file},
        },
    }


# Kept for backwards compatibility with callers/tests referencing module constant.
EXTRA_SERVERS = {
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch==2026.12.11"],
    },
    "memory": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory@2.2.3"],
    },
}

SERVERS = {**CORE_SERVERS, **EXTRA_SERVERS}

# Commands that earlier versions of this script wrote and that should be replaced.
OLD_FETCH_ARGS = ["-y", "@modelcontextprotocol/server-fetch"]  # skill-check: ignore
OLD_GITHUB_ARGS = ["-y", "@modelcontextprotocol/server-github"]  # skill-check: ignore
OLD_PUPPETEER_ARGS = ["-y", "@modelcontextprotocol/server-puppeteer"]  # skill-check: ignore


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def uses(entry, args):
    if not isinstance(entry, dict):
        return False
    return entry.get("command") == "npx" and entry.get("args") == args


def stdio_entry(harness, definition, windows_cmd=False):
    entry_def = json.loads(json.dumps(definition))
    if windows_cmd and entry_def.get("command") == "npx":
        entry_def["args"] = ["/c", "npx", *entry_def["args"]]
        entry_def["command"] = "cmd"
    if harness == "copilot":
        return {"type": "stdio", **entry_def, "tools": ["*"]}
    if harness == "vscode":
        return {"type": "stdio", **entry_def}
    return entry_def


def github_entry(harness, token):
    headers = {"Authorization": f"Bearer {token}"}
    if harness == "antigravity":
        return {"url": GITHUB_URL, "headers": headers}
    entry = {"type": "http", "url": GITHUB_URL, "headers": headers}
    if harness == "copilot":
        entry["tools"] = ["*"]
    return entry


def find_token(entry):
    """Token from the old entry, the environment, or a hidden prompt."""
    env = _as_dict(_as_dict(entry).get("env"))
    token = str(env.get(TOKEN_VAR, "") or "").strip()
    if token.startswith("${"):  # a reference, not a token
        token = ""
    token = token or os.environ.get(TOKEN_VAR, "").strip()
    if not token and sys.stdin.isatty():
        token = getpass.getpass(
            "GitHub Personal Access Token (input hidden, Enter to skip): "
        ).strip()
    return token


def needs_github(entry):
    """True if github is missing, outdated, or set up here with a blank token."""
    if entry is None or uses(entry, OLD_GITHUB_ARGS):
        return True
    if not isinstance(entry, dict):
        return False
    url = str(entry.get("serverUrl") or entry.get("url", ""))
    if url.rstrip("/") != GITHUB_URL:
        return False  # a custom setup: leave it alone
    headers = _as_dict(entry.get("headers"))
    auth = str(headers.get("Authorization", "") or "")
    return auth.strip() in ("", "Bearer")


def hermes_snippet(include_all=False):
    selected = {**CORE_SERVERS, **extra_servers()} if include_all else CORE_SERVERS
    lines = ["mcp_servers:"]
    for name, definition in selected.items():
        lines += [
            f"  {name}:",
            f"    command: {json.dumps(definition['command'])}",
            f"    args: {json.dumps(definition['args'])}",
        ]
        if "env" in definition:
            lines.append("    env:")
            for k, v in definition["env"].items():
                lines.append(f"      {k}: {json.dumps(v)}")
    if include_all:
        lines += [
            "  github:",
            f"    url: {json.dumps(GITHUB_URL)}",
            "    headers:",
            f'      Authorization: "Bearer ${{{TOKEN_VAR}}}"',
        ]
    return "\n".join(lines)


def load(path):
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        sys.exit(
            f"Error: {path} is not plain JSON (comments or a trailing comma?). "
            "Nothing was changed; add the servers by hand."
        )
    if not isinstance(data, dict):
        sys.exit(f"Error: {path} root must be a JSON object. Nothing was changed.")
    return data


def save(path, config):
    """Write atomically via a temp file in the same directory, saving a .bak copy first."""
    path.parent.mkdir(parents=True, exist_ok=True)
    target = path.resolve()  # keep a symlinked config a symlink
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        backup = target.with_name(f"{target.name}.bak")
        shutil.copy2(target, backup)
    tmp_fd, tmp_path = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    closed = False
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8", newline="\n") as f:
            closed = True
            json.dump(config, f, indent=2)
            f.write("\n")
        os.replace(tmp_path, target)
    except Exception:
        if not closed:
            os.close(tmp_fd)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def _check_node_version(min_major, min_minor=0):
    node = shutil.which("node")
    if not node:
        return None
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=5)
        match = re.match(r"v?(\d+)\.(\d+)", out.stdout.strip())
        if match:
            return (int(match.group(1)), int(match.group(2))) >= (min_major, min_minor)
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def _preflight_warnings(existing, include_all):
    warnings = []
    if shutil.which("npx") is None:
        warnings.append("Warning: 'npx' is not on your PATH. Install Node.js first.")
    elif include_all:
        ok24 = _check_node_version(24, 0)
        if ok24 is False:
            warnings.append("Warning: 'memory' (@modelcontextprotocol/server-memory@2.2.3) needs Node.js 24+.")
    else:
        ok22 = _check_node_version(22, 19)
        if ok22 is False:
            warnings.append("Warning: 'browser-tools' needs Node.js 22.19+.")
    if uses_uvx(existing.get("fetch")) and shutil.which("uvx") is None:
        warnings.append("Warning: 'fetch' needs uvx, which is not on your PATH. Install uv first.")
    return warnings


def uses_uvx(entry):
    return isinstance(entry, dict) and entry.get("command") == "uvx"


def install(
    harness,
    include_all=False,
    dry_run=False,
    upgrade=False,
    remove=False,
    literal_token=False,
    windows_cmd=False,
):
    label, locate, key = HARNESSES[harness]
    path = locate()
    print(f"== {label}: {path}")

    if harness == "hermes":
        if remove:
            print("Not edited. Remove the listed servers from mcp_servers in config.yaml by hand.")
            return
        print("Not edited. Merge this into the file, keeping what is already there:\n")
        print(hermes_snippet(include_all=include_all))
        if include_all:
            print(f"\nPut {TOKEN_VAR}=<your token> in ~/.hermes/.env, then run /reload-mcp or restart Hermes.")
        else:
            print("\nRun /reload-mcp or restart Hermes after merging.")
        return

    config = load(path)
    existing = config.get(key)
    if existing is None:
        existing = {}
        config[key] = existing
    elif not isinstance(existing, dict):
        sys.exit(f"Error: '{key}' in {path} must be a JSON object. Nothing was changed.")

    if remove:
        managed = set(CORE_SERVERS) | set(EXTRA_SERVERS) | {"github"}
        removed = [name for name in list(existing) if name in managed]
        for name in removed:
            del existing[name]
        if removed and not dry_run:
            save(path, config)
        if removed:
            verb = "Would remove" if dry_run else "Removed"
            print(f"{verb}: {', '.join(removed)}")
        else:
            print("Nothing to remove.")
        return

    added = []
    updated = []
    skipped = []

    extras = extra_servers()
    target_servers = {**CORE_SERVERS, **extras} if include_all else CORE_SERVERS
    for name, definition in target_servers.items():
        desired = stdio_entry(harness, definition, windows_cmd=windows_cmd)
        if name not in existing:
            existing[name] = desired
            added.append(name)
        elif name == "fetch" and uses(existing[name], OLD_FETCH_ARGS):
            existing[name] = desired
            updated.append(name)
        elif upgrade and existing[name] != desired:
            existing[name] = desired
            updated.append(name)
        else:
            skipped.append(name)

    if not include_all and "fetch" in existing and uses(existing["fetch"], OLD_FETCH_ARGS):
        existing["fetch"] = stdio_entry(harness, extras["fetch"], windows_cmd=windows_cmd)
        updated.append("fetch")

    github = existing.get("github")
    github_pending = False
    stored_literal_token = False
    claude_env_ref = False
    manage_github = include_all or uses(github, OLD_GITHUB_ARGS)
    if manage_github and needs_github(github):
        if harness == "vscode":  # VS Code asks for the token and stores it securely
            inputs = config.get("inputs")
            if inputs is None:
                inputs = []
                config["inputs"] = inputs
            elif not isinstance(inputs, list):
                sys.exit(f"Error: 'inputs' in {path} must be a JSON array. Nothing was changed.")
            if not any(isinstance(item, dict) and item.get("id") == VSCODE_INPUT for item in inputs):
                inputs.append({
                    "type": "promptString",
                    "id": VSCODE_INPUT,
                    "description": "GitHub Personal Access Token",
                    "password": True,
                })
            token = f"${{input:{VSCODE_INPUT}}}"
        elif harness == "claude" and not literal_token:
            # Never persist a raw PAT to ~/.claude.json unless explicitly opted in.
            token = f"${{{TOKEN_VAR}}}"
            claude_env_ref = True
        else:
            token = find_token(github)
            if token:
                stored_literal_token = True
        if token:
            (added if github is None else updated).append("github")
            existing["github"] = github_entry(harness, token)
        else:
            github_pending = True
    elif include_all and "github" in existing:
        skipped.append("github")

    if (added or updated) and not dry_run:
        save(path, config)

    prefix = "Would " if dry_run else ""
    if added:
        print(f"{prefix}Added:   {', '.join(added)}" if not dry_run else f"Would add: {', '.join(added)}")
    if updated:
        print(f"{prefix}Updated: {', '.join(updated)}" if not dry_run else f"Would update: {', '.join(updated)}")
    if skipped:
        print(f"Skipped (already present): {', '.join(skipped)}")
    if claude_env_ref:
        print(
            f"Note: github uses ${{{TOKEN_VAR}}} from your environment so no secret is stored on disk."
        )
    if stored_literal_token:
        print(
            f"Note: github token written to {path.name}; use a fine-grained, least-privilege PAT."
        )
    if github_pending:
        print(
            f"Not configured: github (no token). Set {TOKEN_VAR} or run this "
            "script in an interactive terminal."
        )
    if uses(existing.get("puppeteer"), OLD_PUPPETEER_ARGS):
        print(
            "Note: your 'puppeteer' server is archived and unmaintained. "
            f"Playwright replaces it; remove 'puppeteer' from {path.name}."
        )
    for warning in _preflight_warnings(existing, include_all):
        print(warning)
    if (added or updated) and not dry_run:
        print(f"Done. Restart {label.split(' (')[0]} for the changes to take effect.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--harness", action="append", required=True, choices=sorted(HARNESSES),
        help="which agent to configure; repeat for more than one",
    )
    parser.add_argument(
        "--all", "--extras", dest="include_all", action="store_true",
        help="also install optional extras (fetch, memory, github)",
    )
    parser.add_argument("--dry-run", action="store_true", help="preview changes without writing config")
    parser.add_argument("--upgrade", action="store_true", help="update existing managed servers to pinned versions")
    parser.add_argument("--remove", action="store_true", help="remove servers managed by this script")
    parser.add_argument(
        "--literal-token", action="store_true",
        help="allow writing GITHUB_PERSONAL_ACCESS_TOKEN literally into Claude config (not recommended)",
    )
    parser.add_argument(
        "--windows-cmd", action="store_true",
        help="wrap npx commands with cmd /c for Windows MCP clients that do not invoke a shell",
    )
    args = parser.parse_args()
    for harness in dict.fromkeys(args.harness):
        install(
            harness,
            include_all=args.include_all,
            dry_run=args.dry_run,
            upgrade=args.upgrade,
            remove=args.remove,
            literal_token=args.literal_token,
            windows_cmd=args.windows_cmd,
        )


if __name__ == "__main__":
    main()
