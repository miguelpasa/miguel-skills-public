#!/usr/bin/env python3
"""Add animation-focused MCP servers to an agent harness's user config."""

import argparse
import getpass
import json
import os
import shutil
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

SERVERS = {
    "playwright": {
        "command": "npx",
        "args": ["-y", "@playwright/mcp"]
    },
    "browser-tools": {
        "command": "npx",
        "args": ["-y", "@agentdeskai/browser-tools-mcp"]
    },
    "context7": {
        "command": "npx",
        "args": ["-y", "@upstash/context7-mcp"]
    },
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch"]
    },
    "memory": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory"]
    },
}

# Commands that earlier versions of this script wrote and that should be replaced.
OLD_FETCH_ARGS = ["-y", "@modelcontextprotocol/server-fetch"]  # skill-check: ignore
OLD_GITHUB_ARGS = ["-y", "@modelcontextprotocol/server-github"]  # skill-check: ignore
OLD_PUPPETEER_ARGS = ["-y", "@modelcontextprotocol/server-puppeteer"]  # skill-check: ignore


def uses(entry, args):
    return bool(entry) and entry.get("command") == "npx" and entry.get("args") == args


def stdio_entry(harness, definition):
    if harness == "copilot":
        return {"type": "stdio", **definition, "tools": ["*"]}
    if harness == "vscode":
        return {"type": "stdio", **definition}
    return dict(definition)


def github_entry(harness, token):
    headers = {"Authorization": f"Bearer {token}"}
    if harness == "antigravity":
        return {"serverUrl": GITHUB_URL, "headers": headers}
    entry = {"type": "http", "url": GITHUB_URL, "headers": headers}
    if harness == "copilot":
        entry["tools"] = ["*"]
    return entry


def find_token(entry):
    """Token from the old entry, the environment, or a hidden prompt."""
    token = (entry or {}).get("env", {}).get(TOKEN_VAR, "").strip()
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
    url = entry.get("serverUrl") or entry.get("url", "")
    if url.rstrip("/") != GITHUB_URL:
        return False  # a custom setup: leave it alone
    auth = entry.get("headers", {}).get("Authorization", "")
    return auth.strip() in ("", "Bearer")


def hermes_snippet():
    lines = ["mcp_servers:"]
    for name, definition in SERVERS.items():
        lines += [
            f"  {name}:",
            f"    command: {json.dumps(definition['command'])}",
            f"    args: {json.dumps(definition['args'])}",
        ]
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
        return json.loads(text)
    except ValueError:
        sys.exit(
            f"Error: {path} is not plain JSON (comments or a trailing comma?). "
            "Nothing was changed; add the servers by hand."
        )


def save(path, config):
    """Write atomically via a temp file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    target = path.resolve()  # keep a symlinked config a symlink
    tmp_fd, tmp_path = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        os.replace(tmp_path, target)
    except Exception:
        os.unlink(tmp_path)
        raise


def install(harness):
    label, locate, key = HARNESSES[harness]
    path = locate()
    print(f"== {label}: {path}")

    if harness == "hermes":
        print("Not edited. Merge this into the file, keeping what is already there:\n")
        print(hermes_snippet())
        print(f"\nPut {TOKEN_VAR}=<your token> in ~/.hermes/.env, then restart Hermes.")
        return

    config = load(path)
    existing = config.setdefault(key, {})
    added = []
    updated = []
    skipped = []

    for name, definition in SERVERS.items():
        if name not in existing:
            existing[name] = stdio_entry(harness, definition)
            added.append(name)
        elif name == "fetch" and uses(existing[name], OLD_FETCH_ARGS):
            existing[name] = stdio_entry(harness, definition)
            updated.append(name)
        else:
            skipped.append(name)

    github = existing.get("github")
    github_pending = False
    if needs_github(github):
        if harness == "vscode":  # VS Code asks for the token and stores it securely
            inputs = config.setdefault("inputs", [])
            if not any(item.get("id") == VSCODE_INPUT for item in inputs):
                inputs.append({
                    "type": "promptString",
                    "id": VSCODE_INPUT,
                    "description": "GitHub Personal Access Token",
                    "password": True,
                })
            token = f"${{input:{VSCODE_INPUT}}}"
        else:
            token = find_token(github)
        if token:
            (added if github is None else updated).append("github")
            existing["github"] = github_entry(harness, token)
        else:
            github_pending = True
    else:
        skipped.append("github")

    if added or updated:
        save(path, config)

    if added:
        print(f"Added:   {', '.join(added)}")
    if updated:
        print(f"Updated: {', '.join(updated)}")
    if skipped:
        print(f"Skipped (already present): {', '.join(skipped)}")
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
    if uses_uvx(existing.get("fetch")) and shutil.which("uvx") is None:
        print("Warning: 'fetch' needs uvx, which is not on your PATH. Install uv first.")
    if added or updated:
        print(f"Done. Restart {label.split(' (')[0]} for the changes to take effect.")


def uses_uvx(entry):
    return bool(entry) and entry.get("command") == "uvx"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--harness", action="append", required=True, choices=sorted(HARNESSES),
        help="which agent to configure; repeat for more than one",
    )
    for harness in dict.fromkeys(parser.parse_args().harness):
        install(harness)


if __name__ == "__main__":
    main()
