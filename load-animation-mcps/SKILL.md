---
name: load-animation-mcps
description: Use when asked to install, set up, re-apply, upgrade, or remove the animation-focused MCP server stack (Playwright, Browser Tools, Context7, and optional Fetch, Memory, GitHub) in an agent harness.
---

# Load Animation MCPs

Add the core animation MCP servers (and optional extras on request) into the user-level config of whichever agent harness is running, keeping the global tool-list token budget and credential surface lean (`build-mcp`, `tool-scout`).

For motion-library choices, scroll-scrubbed recipes, and numeric render contracts, use `ui-polish` (`ui-polish/references/visual-audit-checklist.md`).

## Servers installed

### Core (default — browser & live docs)

| Key | Runs | Purpose |
|-----|------|---------|
| `playwright` | `npx -y @playwright/mcp@0.0.88` | Browser screenshots, DOM & interactions |
| `browser-tools` | `npx -y @agentdeskai/browser-tools-mcp@2.0.4` | Live Chrome console, network & Lighthouse telemetry |
| `context7` | `npx -y @upstash/context7-mcp@4.9.14` | Current library documentation |

### Optional extras (`--all`)

| Key | Runs | Purpose |
|-----|------|---------|
| `fetch` | `uvx mcp-server-fetch==2026.12.11` | Fetch web pages |
| `memory` | `npx -y @modelcontextprotocol/server-memory@2.2.3` | Persistent graph memory (`MEMORY_FILE_PATH` set to `~/.mcp-memory/memory.jsonl`) |
| `github` | `https://api.githubcopilot.com/mcp` | GitHub hosted MCP server |

## Steps

1. **Pick the harness** the user is running. Ask if unsure, and confirm whether they want the lean **core** (default) or **core + extras** (`--all`), since global MCP servers add tool definitions to every session.

   | `--harness` | Config file |
   |-------------|-------------|
   | `claude` | `~/.claude.json` |
   | `copilot` | `$COPILOT_HOME/mcp-config.json` (default `~/.copilot/mcp-config.json`) |
   | `vscode` | VS Code profile `mcp.json` |
   | `antigravity` | `~/.gemini/config/mcp_config.json` |
   | `hermes` | `~/.hermes/config.yaml` (prints a snippet, edits nothing) |

2. **Preview, then run the install script** (with user approval before modifying user config). Use `python` or `py -3` on Windows where `python3` may open the Microsoft Store stub:

   ```
   python scripts/add_mcp_servers.py --harness <name> --dry-run
   python scripts/add_mcp_servers.py --harness <name>
   ```

   Useful flags:
   - `--all`: also install `fetch`, `memory`, and `github`.
   - `--upgrade`: update existing managed servers to the pinned versions in this script.
   - `--remove`: remove servers managed by this script.
   - `--windows-cmd`: wrap `npx` as `cmd /c npx` for Windows MCP clients that do not invoke a shell.
   - `--literal-token`: opt in to writing `GITHUB_PERSONAL_ACCESS_TOKEN` literally into `~/.claude.json` (not recommended; default uses `${GITHUB_PERSONAL_ACCESS_TOKEN}`).

   The script saves a `.bak` backup before modifying any existing JSON config and writes atomically. For `hermes`, merge the printed snippet into YAML only with user approval.

3. **Report what changed** — added, updated, skipped, removed, or not configured servers, plus any preflight warnings (`npx`, Node version, `uvx`).

4. **Remind the user to reload or restart** (in Hermes, run `/reload-mcp` or restart).

## Prerequisites and GitHub token

- `browser-tools` (`@agentdeskai/browser-tools-mcp@2.0.4`) requires **Node.js 22.19+** and the companion AgentDeskAI Chrome extension (install from the [browser-tools-mcp repository](https://github.com/AgentDeskAI/browser-tools-mcp)); `playwright` works standalone without an extension.
- `memory` (`@modelcontextprotocol/server-memory@2.2.3`) requires **Node.js 24+** and persists graph data to `~/.mcp-memory/memory.jsonl` (outside the ephemeral `npx` cache).
- `fetch` requires `uvx` from [uv](https://docs.astral.sh/uv/).
- `github` requires a **fine-grained, least-privilege** Personal Access Token. Never ask the user to paste a token into chat.
  - `claude`: always uses `${GITHUB_PERSONAL_ACCESS_TOKEN}` from the environment by default so no plaintext secret is written to `~/.claude.json`.
  - `vscode`: prompts securely on first start via `inputs`.
  - `copilot`, `antigravity`: reads an existing legacy entry, `GITHUB_PERSONAL_ACCESS_TOKEN`, or a hidden terminal prompt. If reported as not configured, ask the user to run the script in their own terminal.
  - `hermes`: set `GITHUB_PERSONAL_ACCESS_TOKEN` in `~/.hermes/.env`.
