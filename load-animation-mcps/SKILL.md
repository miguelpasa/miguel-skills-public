---
name: load-animation-mcps
description: Installs and configures 6 animation-focused MCP servers (Playwright, Browser Tools, Context7, Fetch, Memory, GitHub) into the user's agent harness (Claude Code, GitHub Copilot, VS Code, Antigravity or Hermes Agent). Use this skill whenever the user wants to set up animation MCP servers, install the animation MCP stack, load creative/scroll animation tooling, or says anything like "load animation MCPs", "set up my animation tools", or "install the MCP servers for animations". Also trigger if the user asks to re-run or re-apply the animation MCP setup.
---

# Load Animation MCPs

This skill adds 6 MCP servers optimized for building creative and scroll-based animations into the user-level config of whichever agent harness they use.

## Servers installed

| Key | Runs |
|-----|------|
| `playwright` | `npx -y @playwright/mcp` |
| `browser-tools` | `npx -y @agentdeskai/browser-tools-mcp` |
| `context7` | `npx -y @upstash/context7-mcp` |
| `fetch` | `uvx mcp-server-fetch` |
| `memory` | `npx -y @modelcontextprotocol/server-memory` |
| `github` | GitHub's hosted server, `https://api.githubcopilot.com/mcp` |

## Steps

1. **Pick the harness** the user is running. If you can't tell, ask.

   | `--harness` | Config file |
   |-------------|-------------|
   | `claude` | `~/.claude.json` |
   | `copilot` | `~/.copilot/mcp-config.json` |
   | `vscode` | VS Code profile `mcp.json` (the older format, still used by editor-managed chat) |
   | `antigravity` | `~/.gemini/config/mcp_config.json` |
   | `hermes` | `~/.hermes/config.yaml` (prints a snippet, edits nothing) |

2. **Run the install script** bundled with this skill:

   ```
   python3 scripts/add_mcp_servers.py --harness <name>
   ```

   It merges the servers into that file, skipping any already present, and replaces the
   broken `fetch` and deprecated `github` entries written by earlier versions. For
   `hermes`, merge the printed snippet into the YAML yourself only if the user approves.

3. **Report what changed** — which servers were added, updated, already present or not
   configured, and any note or warning the script printed.

4. **Remind the user to restart the harness.**

## GitHub token

The `github` server requires a GitHub Personal Access Token. Do not ask the user to paste
it into the chat.

- `claude`, `copilot`, `antigravity`: the script takes it from the old `github` entry,
  then `GITHUB_PERSONAL_ACCESS_TOKEN`, then a hidden prompt (interactive terminals only),
  and stores it in the config file. If `github` is reported as not configured, ask the
  user to run the script in their own terminal.
- `vscode`: nothing is stored in the file; VS Code asks on first start and keeps it securely.
- `hermes`: the user puts it in `~/.hermes/.env`.

A `github` entry with a blank token gets filled in; any other existing setup is left alone.

## Notes

- `npx` and `uvx` download packages on first use. `uvx` comes with [uv](https://docs.astral.sh/uv/), which must be installed for `fetch`.
- This is a user-level config change (global across all projects).
- Safe to run multiple times.
