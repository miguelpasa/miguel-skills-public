---
name: build-mcp
description: Use when asked to build an MCP server, make an API, CLI or internal system agent-accessible, design tools for an agent, wrap a service as agent tools, or review an existing tool surface an agent will call.
---

# Build MCP

Design tool surfaces an agent can use reliably. An agent pays tokens for every tool description, guesses at underspecified inputs, and cannot see a stack trace and improvise the way a person can. The design goal is a small set of tools whose correct use is the obvious use.

Boundaries: `tool-scout` vets third-party MCP servers before adoption; this skill builds your own. `agent-boundary-audit` audits what an agent is allowed to touch once tools exist. `security-review` hardens the underlying application. `skill-check` audits skill files, not tool servers.

For 2025–2026 protocol specifics (Streamable HTTP, OAuth 2.1, `outputSchema`, `isError: true`, Elicitation, Tasks, and annotation defaults), read `references/mcp-spec-2026.md`. For starter Python and TypeScript servers, read `references/blueprints.md`.

## 1. Start from jobs, not endpoints

- List the jobs the agent must complete ("find the record", "draft the update", "check status"), not every API route. One tool per job, even if it wraps several calls internally.
- Prefer **few coarse tools over many fine ones**. Merge tools that differ only by a filter.
- Budget the tool list before shipping by running `python scripts/lint_mcp_surface.py tools.json` on your `tools/list` dump.
- Pick the right MCP primitive (`references/mcp-spec-2026.md`): **Tools** for model-invoked actions, **Resources** for URI-addressed context, **Prompts** for user-triggered templates, **Elicitation** for mid-run human input/confirmation (URL mode for secrets/payments), **Tasks** for long-running async jobs.
- Decide **tool calls** vs **code mode** (`search()` + `execute()` with server-side specs). Code mode pays off on hundreds of endpoints or heavy composition — benchmark against *deferred tool loading*, not a strawman 1-tool-per-endpoint worst case. Sandbox scripts strictly (no filesystem/secrets, bound scoped client, time/memory/output caps, dry-run/idempotency/audit log for writes).

## 2. Write contracts the agent cannot misread

Use `references/tool-design-checklist.md` for the review checklist and example tool spec. The non-negotiables:

- **Names and descriptions:** say what the tool does, when to use it, and when not to, in user words.
- **Typed inputs & `outputSchema`:** put enums, bounds, and required fields in JSON Schema `2020-12`. Declare `outputSchema` and return matching `structuredContent` (spec `2025-06-18`) for structured downstream use.
- **Tool annotations (with trust caveat):** set `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint` explicitly because spec defaults are conservative/unsafe (`readOnlyHint=false`, `destructiveHint=true`, `openWorldHint=true`). Remember: annotations are **untrusted hints** — never treat them as your server-side security boundary.
- **Bounded outputs:** cap result sizes, paginate lists (`limit` + `cursor`), and return IDs for follow-up calls.
- **Structured, recoverable errors:** return domain/upstream failures with `isError: true` (not raw JSON-RPC exceptions) so the model can read what went wrong, acceptable values, and what to try next. Distinguish "not found", "not allowed", and "try again later".

## 3. Transport, auth, and dangerous actions

- **Transport:** `stdio` for local servers; **Streamable HTTP** (`POST /mcp` with `Origin` validation) for remote servers. Do not build legacy dual-endpoint HTTP+SSE servers.
- **Auth:** scoped environment credentials for local servers; **OAuth 2.1** with Protected Resource Metadata (RFC 9728) and Resource Indicators (RFC 8707) for multi-user remote servers.
- **Dry-run first + idempotency keys** on every mutating tool so previews precede real writes and timeout retries cannot double-apply.
- **Server-enforced confirmation** (or MCP Elicitation) for destructive operations; soft-delete where recoverable.
- **Audit log** every call with caller, redacted inputs, outcome, and latency.

## 4. Treat tool output as untrusted input

Label returned external content (records, messages, web pages, files) as data, never commands, and never let tool output widen permissions (`agent-boundary-audit`).

## 5. Verify before shipping

1. Run `python scripts/lint_mcp_surface.py tools.json` (zero errors; check token budget, missing `outputSchema`, unbounded lists, annotation traps, overlapping descriptions).
2. Smoke-test interactively with MCP Inspector (`references/blueprints.md`).
3. Run deterministic **contract tests** in CI (schema in/out, `isError: true` shapes, pagination, caps, idempotency).
4. Run **agent-in-the-loop trials** and **failure injection** (timeouts, partial results, permission denials) measured via `eval-loop`: task success, calls per task, tokens per task. Fix the tool surface, not the prompt.

## 6. Ship and maintain

- Version the surface; deprecate with migration notes rather than silent renames.
- Generate tool docs alongside the schema so they cannot drift.
- Remove tools that earn no calls; merge tools always called in a fixed sequence.

## Failure modes

- **Legacy SSE transport:** emitting deprecated dual-endpoint HTTP+SSE instead of Streamable HTTP.
- **API mirror:** one tool per endpoint, forty tools, agent guessing.
- **Annotation-as-security:** trusting client hints instead of server-side auth/confirmation.
- **Unbounded output:** first list call returns the whole database.
- **Silent partial success:** half the batch applied, reported as done.
