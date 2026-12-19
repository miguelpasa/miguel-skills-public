# miguel-skills

Personal collection of [Agent Skills](https://agentskills.io/specification): each folder holds a `SKILL.md` with `name` and `description`, plus deterministic `scripts/` and on-demand `references/`. The 19 everyday skills are repo- and harness-agnostic; `add-skill` and `hello-world` are collection-helper/smoke-test skills skipped by default installs.

### Delivery & Codebase

| Skill | What it does |
|-------|--------------|
| `spec-interview` | Interviews requirements, compares shapes, and validates vertical-slice DAGs |
| `work-item-loop` | Takes a ticket or Epic from plan approval to SHA-pinned merge |
| `repo-standards` | Measures real repo conventions, checks drift, and drafts `AGENTS.md` |
| `diagram-codebase` | Draws and validates small, code-traced Mermaid diagrams |
| `context-handoff` | Captures verified, redacted session snapshots for safe handoffs |

### Verification, Debugging & Review

| Skill | What it does |
|-------|--------------|
| `root-cause-debug` | Tracks ranked hypotheses, enforces 3-strike stops, and guards probe cleanup |
| `code-review` | Collects caller blast radius and reviews diffs across 3 separated axes |
| `security-review` | Scans routes/sinks and drives a `file:line` Route × Actor authz matrix |
| `eval-loop` | Computes `pass@k`/`pass^k`, bootstrap CIs, calibration, and judge agreement |
| `ui-polish` | Runs screenshot-critique loops with DOM probes and motion contracts |

### AI & Agent Engineering

| Skill | What it does |
|-------|--------------|
| `build-mcp` | Designs 2026-spec MCP servers and lints `tools/list` token/schema hygiene |
| `agent-boundary-audit` | Maps harness configs, Lethal Trifecta risks, and executable boundary probes |
| `model-router` | Calculates cascade break-even, cache/batch economics, and local VRAM/tok/s |
| `workflow-glue` | Specs durable AI-step workflows with SQL ledger/DLQ and 3-stage rollout |
| `tool-scout` | Collects supply-chain evidence and scans MCP tools for poisoning/shadowing |

### Communication

| Skill | What it does |
|-------|--------------|
| `clear-response` | Direct, honest, mode-switching agent replies with a 10-prompt rubric |
| `un-slop` | Strips 20 structural AI-writing tells while preserving voice and facts |

### Collection & Setup

| Skill | What it does |
|-------|--------------|
| `add-skill` | Creates or imports a skill and registers it here *(skipped by default install)* |
| `skill-check` | Audits skills, validates pinned packages, and builds `.skill` files |
| `load-animation-mcps` | Safely configures animation/browser MCP servers across harnesses |
| `hello-world` | Minimal smoke test checking that skills load *(skipped by default install)* |

## When to use each skill

### Delivery & Codebase

| When to use it | Skill |
|----------------|-------|
| You just have an idea and don't know all the details yet, or need a spec and vertical-slice tickets before coding | `spec-interview` |
| You want to pick up and finish a ticket, issue, story, or Epic end-to-end — from plan to merged PR | `work-item-loop` |
| You're new to a repo and want to learn its real conventions, or generate/refresh its `AGENTS.md` / `CLAUDE.md` | `repo-standards` |
| You want a clear diagram of how a codebase, module, or request flow actually works instead of a wall of text | `diagram-codebase` |
| You're switching chats/agents, about to compact context, or picking up work someone else paused | `context-handoff` |

### Verification, Debugging & Review

| When to use it | Skill |
|----------------|-------|
| Something is broken, crashing, flaky, slow, or used to work — and you want the real root cause, not a band-aid | `root-cause-debug` |
| You want a PR, branch, commit range, or local diff reviewed for spec fit, blast radius, and code health | `code-review` |
| You're checking auth, permissions, data access, or secrets before launching — or asking "is this secure?" | `security-review` |
| You changed a prompt, model, RAG pipeline, or agent and want real proof of whether it got better or worse | `eval-loop` |
| A page or component works but looks rough, cramped, or janky, and you want visual + animation polish | `ui-polish` |

### AI & Agent Engineering

| When to use it | Skill |
|----------------|-------|
| You want to wrap an API, CLI, or internal system as an MCP server agents can call reliably | `build-mcp` |
| You're about to let an agent run unattended or touch real data, and want to audit what stops it if it goes wrong | `agent-boundary-audit` |
| You want to pick the cheapest model that still does the job, cut token spend, or see if a local model fits your hardware | `model-router` |
| You want to automate a recurring, predictable job with AI handling just the fuzzy step (not a free-roaming agent) | `workflow-glue` |
| You saw a repo, tool, library, MCP server, or service online and want to know if it's actually worth adopting | `tool-scout` |

### Communication

| When to use it | Skill |
|----------------|-------|
| You want your agent's own replies to be shorter, clearer, more direct, and honest about what it doesn't know | `clear-response` |
| You already wrote a draft, email, README, or post and want it edited to sound human instead of AI-generated | `un-slop` |

### Collection & Setup

| When to use it | Skill |
|----------------|-------|
| You want to create a brand-new skill or import one into this collection | `add-skill` |
| You want to validate, audit, clean up, or repackage a folder of skills | `skill-check` |
| You want to install browser, docs, and animation MCP servers into your agent harness | `load-animation-mcps` |
| You just installed the collection and want a quick sanity check that skills are loading | `hello-world` |

## Install

Clone the repository, then run `install.py` (use `python` or `py -3` on Windows where `python3` may trigger the Microsoft Store stub):

```
git clone <repo-url>
cd miguel-skills
python install.py claude copilot antigravity hermes   # or: agents, cursor, codex, openclaw, all
```

| Agent | Installs to |
|-------|-------------|
| Cross-agent open standard (`agents`) | `~/.agents/skills/` |
| Claude Code (`claude`) | `~/.claude/skills/` |
| GitHub Copilot (`copilot`) | `$COPILOT_HOME/skills/` (default `~/.copilot/skills/`) |
| Antigravity (`antigravity`) | `~/.gemini/config/skills/` |
| Hermes Agent (`hermes`) | `~/.hermes/skills/` |
| Cursor (`cursor`) | `~/.cursor/skills/` |
| Codex (`codex`) | `~/.codex/skills/` |
| OpenClaw (`openclaw`) | `~/.openclaw/skills/` |

Useful flags:
- `--link`: symlink instead of copying so `git pull` updates automatically. *(On Windows, enable Developer Mode first; otherwise omit `--link` to copy.)*
- `--only <skill>...` / `--exclude <skill>...`: choose specific skills.
- `--include-examples`: include `hello-world` and `add-skill` (excluded by default).
- `--target <dir>` / `--home <dir>`: install to a custom folder (including project-local `.agents/skills` or other IDE agent folders like Windsurf or Cline/Roo) or a throwaway home directory.
- `--dry-run`, `--prune` (remove stale skills previously installed from here), and `--uninstall` (removes only skills installed by this script).

### Claude Desktop / Web (`.skill` uploads)

Each `.skill` file is a deterministic zip bundle (preserving executable bits on `scripts/`). Download the `.skill` files you want (no git clone required) and upload them **individually** under **Settings → Capabilities → Skills**.

### Prerequisites

- **Python 3** (standard library only, no `pip install` required): used by `install.py` and the 14 skills that ship bundled helper scripts. Pure web-chat apps without a shell can still follow the Markdown instructions, minus local scripts.
- `work-item-loop`: authenticated issue-tracker or code-host CLI/MCP (`gh`, `glab`, `ankitpokhrel/jira-cli`, or `az`).
- `load-animation-mcps`: Node.js **22.19+** (`npx`) and the companion AgentDeskAI Chrome extension for `browser-tools`; **Node.js 24+**, `uv` (`uvx`), and a fine-grained GitHub PAT only if opting into `--all` (`memory`, `fetch`, `github`).

## Writing skills & running checks

Ask your agent to "add a skill"; `add-skill` walks through creation, 3+3 trigger checks, and registration. Before committing:

```
python -B skill-check/scripts/check_skills.py . --online --package
python -B -m unittest discover tests
```

The test suite covers `install.py`, `check_skills.py`, `add_mcp_servers.py`, and all bundled skill scripts offline.

## License

[MIT](LICENSE)
