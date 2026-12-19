# Repo standards evidence & template

## 1. Evidence table (never guess counts — use `scripts/scan_repo_standards.py`)

| Candidate rule | Source (`stated` / `inferred` / `contradicted`) | Exact count + 2 `file:line` refs | Confidence | Decision |
|----------------|-------------------------------------------------|----------------------------------|------------|----------|
| | | | high / medium / low | rule / ask user / omit |

- **Stated:** written in existing docs/CI/linter config.
- **Inferred:** backed by exact census counts + concrete file references.
- **Contradicted:** docs say X while code/CI does Y — **ask the user before writing either**.
- Low-confidence observations become **open questions**, never rules.

## 2. Canonical `AGENTS.md` skeleton (<200 lines)

```markdown
# <repo name>

## Build, test, and lint (verified commands only)
- Install: `<cmd>`
- Test: `<cmd>`
- Lint / typecheck: `<cmd>`

## Architecture & key paths
- `<dir>/` — <one-line responsibility>

## Local standards (repo-specific only — omit generic coding advice)
1. **<Rule name>:** <binary, checkable rule>. *Test:* <exact command or objective check>.

## Never touch / require approval
- <generated files, migrations, prod configs, secrets>

## Open questions (do not assume)
- <unresolved contradictions>

Last verified against commit `<short-sha>` on <YYYY-MM-DD>.
```

## 3. What goes where (canonical placement — one rule, one home)

| Kind of guidance | Home |
|------------------|------|
| Project-wide commands, paths & hard invariants (<200 lines) | `AGENTS.md` (with thin `@AGENTS.md` pointers from `CLAUDE.md` / `GEMINI.md` / `.github/copilot-instructions.md` as needed) |
| Folder-scoped conventions | `.claude/rules/`, `.github/instructions/`, `.agents/rules/`, or nested `AGENTS.md` |
| Repeatable multi-step workflows | Agent skills (`<skill>/SKILL.md`) |
| Mechanically checkable rules | Linter, formatter, typechecker, pre-commit hook, or CI check |
| Rationale & history behind big choices | ADRs (`docs/adr/`) |
| Personal response style / tone rules | `clear-response` (separate from repo engineering standards) |
