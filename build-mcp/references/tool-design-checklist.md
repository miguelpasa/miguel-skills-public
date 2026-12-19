# Tool design checklist

Run through this before shipping a tool surface, and again when adding a tool.

## Surface

- [ ] Each tool maps to a job, not an endpoint; jobs listed before tools.
- [ ] Tool count and total description tokens measured with `python scripts/lint_mcp_surface.py tools.json`.
- [ ] Interaction mode chosen deliberately: tool calls for discrete auditable
      actions, code mode (`search()` + `execute()` with sandboxed spec/client)
      for large compositional surfaces — benchmarked against deferred loading.
- [ ] Right MCP primitive chosen (`references/mcp-spec-2026.md`): Tool vs Resource vs Prompt vs Elicitation vs Task.
- [ ] No tool exists "just in case"; unused tools are removed, not kept warm.

## Contracts

- [ ] Name and description state what it does, when to use it, when not to.
- [ ] Inputs typed in schema: enums, ranges, formats, required fields.
      Constraints enforced by the schema, not described in prose.
- [ ] Outputs bounded: caps, pagination, summary-plus-detail, stable IDs for
      follow-up calls.
- [ ] Errors structured and recoverable: what was wrong, acceptable values,
      what to try next. Not-found, not-allowed and retry-later distinguished.
- [ ] `outputSchema` declared and `structuredContent` returned (spec `2025-06-18`) where results feed code or downstream steps.
- [ ] Domain/upstream errors returned with `isError: true` (recoverable by the model), not raw JSON-RPC exceptions.
- [ ] Side effects declared per tool: reads, writes, sends, spends, deletes.
- [ ] MCP tool annotations set explicitly (`readOnlyHint`, `destructiveHint`,
      `idempotentHint`, `openWorldHint`) — knowing defaults are unsafe and
      annotations are **untrusted hints**, never a security boundary.

## Safety

- [ ] Remote servers use **Streamable HTTP** (`POST /mcp` with `Origin` check), not deprecated HTTP+SSE, plus **OAuth 2.1** (RFC 9728 / 8707) for multi-user auth.
- [ ] Dry-run/preview mode on every mutating tool.
- [ ] Idempotency keys on mutations; retries cannot double-apply.
- [ ] Credentials scoped to the jobs served; read-only where possible;
      per-environment; revocable.
- [ ] Destructive operations require confirmation enforced outside the prompt;
      soft-delete or recovery path where the domain allows.
- [ ] Audit log per call: caller, inputs (secrets redacted), result, latency.
- [ ] Returned third-party content labelled as data; instruction-like text
      fenced or stripped; tool output cannot widen permissions.

## Testing

- [ ] Contract tests: schema in/out, error shapes, caps, pagination — in CI.
- [ ] Agent-in-the-loop trial on the real jobs; hesitation and mis-picks fixed
      in the surface, not coached around in the prompt.
- [ ] Failure injection: timeouts, partial results, denials, malformed
      upstream data; agent recovers or reports, never invents.
- [ ] Before/after measured: task success, calls per task, tokens per task.

## Example tool spec

```
name: search_records
job: Find records matching a query so the agent can act on specific IDs.
when: The agent needs to locate a record and does not have its ID.
when_not: The ID is already known — use get_record instead.
inputs:
  query: string, required, 1–200 chars
  status: enum [open, closed, any], default open
  limit: integer 1–50, default 10
output:
  results: [{id, title, status, updated_at}]  # summary fields only
  total: integer        # full match count, even when results are capped
  next_cursor: string | null
errors:
  invalid_query: query empty or too long — shorten and retry
  rate_limited: retry after the seconds in retry_after
side_effects: none (read-only)
annotations: {readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false}
permission_tier: read
```

A spec at this level lets a reviewer — human or agent — spot the unbounded
output, the missing error case and the unclear job before any code exists.
