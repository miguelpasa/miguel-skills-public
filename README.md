# miguel-skills

My personal agent skills. Each folder is a standard [Agent Skill](https://agentskills.io/specification):
a `SKILL.md` with `name` and `description`, plus any scripts and references. Nothing here
is tied to one repository or one agent.

| Skill | What it does |
|-------|--------------|
| `work-item-loop` | Takes a ticket or Epic from plan to merged PR |
| `add-skill` | Creates or imports a skill and registers it here |
| `skill-check` | Audits a folder of skills and rebuilds `.skill` files |
| `load-animation-mcps` | Adds animation-focused MCP servers |
| `hello-world` | Checks that skills load |

## Install

```
python3 install.py claude copilot antigravity hermes   # or: all
```

Name only the agents you use. Add `--link` to symlink instead of copy, so a `git pull`
updates them. Without it, run the command again after pulling.

| Agent | Installs to |
|-------|-------------|
| Claude Code | `~/.claude/skills/` |
| GitHub Copilot (VS Code) | `~/.copilot/skills/` |
| Antigravity | `~/.gemini/config/skills/` |
| Hermes Agent | `~/.hermes/skills/` |

Symlinks are documented for Claude Code only. If another agent does not list a linked
skill, install by copy.

The `.skill` files are zipped copies for uploading to the Claude apps.

## Writing skills here

Ask your agent to "add a skill"; `add-skill` covers the steps. Keep skills agent-neutral: describe capabilities ("a browser tool") rather than one
product's tool names, and cover each agent where a path or format differs. Before
committing:

```
python3 skill-check/scripts/check_skills.py . --online --package
```

If you change `check_skills.py`, run its tests:

```
python3 -m unittest discover tests
```

## License

[MIT](LICENSE)
