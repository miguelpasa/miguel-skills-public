---
name: diagram-codebase
description: Use when asked to diagram, visualize or map how a codebase, system, module or request flow works, or to answer "how does this work" or "what does this connect to" with a Mermaid diagram.
---

# Diagram codebase

Explain how code actually works using a small, verified Mermaid diagram instead of a wall of prose.

## Boundaries

- `context-handoff`: session/agent transfer notes (in-flight state, dirty tree, next step).
- `repo-standards`: documenting repository conventions in `AGENTS.md`/`CLAUDE.md`.
- `spec-interview`: shaping new architecture before coding.

## 1. Establish the question & hop budget

Confirm the one question the diagram answers (request flow, blast radius, state lifecycle, or module map) and the audience. On large monorepos, **cap initial tracing at 2–3 hops** (or one slice boundary) — draw a second zoomed diagram rather than cramming everything into one chart.

## 2. Trace the real code (not READMEs)

Follow actual imports, routes, handlers, and callers. Mark any dynamic, config-driven, or unread hop explicitly as **dashed + `[?]`** (`references/diagram-patterns.md`).

## 3. Draw with Mermaid hygiene

Pick a skeleton from `references/diagram-patterns.md` (Request Flow, Blast-Radius Ring, or State Lifecycle). Keep diagrams to **~12–15 nodes**, quote labels containing punctuation/parens, avoid raw HTML tags, and never use reserved node IDs (`end`, `class`, `style`, `subgraph`).

Validate every generated diagram before handing it back:

```
python scripts/check_mermaid.py <file-with-mermaid>
```

(Add `--render-check` if `mmdc` is installed.)

## 4. Pair with minimum prose & stamp freshness

Attach:
- A compact **`Node -> file:symbol`** trace table (`references/diagram-patterns.md`).
- Date + commit stamp (`Traced at commit <sha> on <YYYY-MM-DD>`).
- 1-sentence bottom line + any unverified `[?]` unknowns.

## 5. Walk the hops to verify

Trace the main path hop-by-hop against the real files before delivering. Prefer Markdown + fenced Mermaid (renders natively in GitHub/IDEs and works offline) over heavy HTML wrappers that depend on external CDNs.

## Failure modes

- **README redraw:** copying outdated prose docs instead of tracing real imports/handlers.
- **Spaghetti chart:** 30+ nodes nobody can read.
- **Broken Mermaid:** reserved IDs (`end`), unquoted parens, or raw HTML breaking renderers.
- **Unbounded exploration:** reading an entire monorepo for one request flow question.
