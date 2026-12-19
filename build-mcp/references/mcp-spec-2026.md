# MCP Specification Guide (2025–2026)

Authoritative wire-level decisions for building Model Context Protocol servers
in 2026. Check the current spec at [modelcontextprotocol.io](https://modelcontextprotocol.io)
when targeting a specific SDK release.

## 1. Transports: stdio vs Streamable HTTP (no legacy SSE)

- **Local servers:** use **`stdio`** (newline-delimited JSON-RPC over stdin/stdout).
  Never write diagnostic logs to stdout — send logs to stderr.
- **Remote servers:** use **Streamable HTTP** (single endpoint, e.g. `/mcp`, accepting
  `POST` for JSON-RPC requests/notifications and returning either a single JSON
  response or a request-scoped SSE stream). **Do not generate the deprecated
  dual-endpoint HTTP+SSE transport** replaced in spec `2025-03-26`.
- **Origin & host security:** validate the `Origin` header (return `403 Forbidden`
  when invalid) to prevent DNS rebinding on local/remote HTTP servers. Bind local
  HTTP servers to `127.0.0.1`, never `0.0.0.0` by default.
- **Intermediary routing:** when deploying behind API gateways or WAFs, mark key
  routing parameters with `x-mcp-header` (`Mcp-Param-{name}`) so intermediaries can
  route or rate-limit without parsing JSON bodies.

## 2. Authorization: OAuth 2.1 for remote multi-user servers

- Single-user local (`stdio`) servers read scoped credentials from the environment.
- Multi-user remote HTTP servers implement **MCP Authorization**:
  - **OAuth 2.1** with PKCE.
  - **Protected Resource Metadata** (RFC 9728) so clients discover the auth server.
  - **Resource Indicators** (RFC 8707) to bind tokens strictly to this MCP server
    (preventing token passthrough / confused-deputy reuse across upstream APIs).
- **Never** pass raw downstream API tokens through LLM prompts or tool arguments.

## 3. Typed inputs, structured outputs, and errors

- **Input schemas:** JSON Schema `2020-12`. Put enums, bounds, formats, and required
  fields in the schema, not prose.
- **Output schemas (`outputSchema` + `structuredContent`):** added in spec
  `2025-06-18`. Declare `outputSchema` on tools whose results feed code or
  downstream steps; return matching JSON in `structuredContent` (optionally paired
  with a concise text summary for humans/models).
- **Error distinction (`isError: true` vs JSON-RPC errors):**
  - Use **JSON-RPC protocol errors** only for malformed requests, unknown tools, or
    protocol/transport failures.
  - Use **tool results with `isError: true`** for domain/business/upstream failures
    (not found, validation failed, rate limited, forbidden) so the LLM can read the
    actionable error message and recover.

## 4. Choosing MCP primitives

| Need | Primitive | Why |
|------|-----------|-----|
| Model-invoked action or filtered query | **Tool** | Appears in `tools/list`; incurs schema token cost every turn |
| Read-only file/record/schema context addressed by URI | **Resource** | App/user selects or subscribes without bloating tool selection |
| Reusable user-triggered workflow template | **Prompt** | Explicit slash/template invocation |
| Mid-execution structured input or confirmation | **Elicitation** | Form mode (non-sensitive JSON Schema) or URL mode (auth/payment, bypassing LLM context) |
| Long-running async job (minutes/hours) | **Tasks** | Durable handle + status polling instead of hanging HTTP requests |

*Security rule for Elicitation:* never use Form mode to collect passwords, API keys,
or payment details — use **URL mode** so sensitive inputs never enter model context
or client logs.

## 5. Tool annotations: defaults and trust caveat

MCP defines four tool annotation hints (`readOnlyHint`, `destructiveHint`,
`idempotentHint`, `openWorldHint`):

- **Spec defaults are conservative/unsafe if omitted:**
  - `readOnlyHint` defaults to **`false`**
  - `destructiveHint` defaults to **`true`** (when `readOnlyHint` is false)
  - `idempotentHint` defaults to **`false`**
  - `openWorldHint` defaults to **`true`**
- **Trust caveat:** the MCP spec explicitly treats annotations as **untrusted hints**
  unless the client trusts the server itself. Clients and servers must **never** rely
  solely on annotations as a security perimeter — enforce permissions, dry-run checks,
  and confirmation gates on the server side.
