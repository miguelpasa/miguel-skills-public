# MCP Server Starter Blueprints

Minimal idiomatic patterns for Python (`mcp` / FastMCP) and TypeScript
(`@modelcontextprotocol/sdk`) showing Streamable HTTP + stdio, `outputSchema`,
`isError: true`, dry-run + idempotency keys, and cursor pagination.

## 1. Python (`mcp` / FastMCP)

```python
from typing import Literal
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations, CallToolResult, TextContent

mcp = FastMCP("tickets")


class TicketSummary(BaseModel):
    id: str
    title: str
    status: Literal["open", "in_progress", "closed"]


class TicketSearchResult(BaseModel):
    items: list[TicketSummary]
    total: int
    next_cursor: str | None = None


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def search_tickets(
    status: Literal["open", "in_progress", "closed"] = "open",
    limit: int = Field(default=20, ge=1, le=50),
    cursor: str | None = None,
) -> TicketSearchResult:
    """Find tickets by status. Use before drafting updates.
    Returns capped summaries and next_cursor for pagination."""
    rows, total, next_cursor = query_backend(status=status, limit=limit, cursor=cursor)
    return TicketSearchResult(items=rows, total=total, next_cursor=next_cursor)


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def update_ticket_status(
    ticket_id: str,
    status: Literal["open", "in_progress", "closed"],
    idempotency_key: str,
    dry_run: bool = True,
) -> CallToolResult:
    """Preview (dry_run=True) or apply a ticket status change idempotently."""
    if not ticket_exists(ticket_id):
        # Recoverable domain error: use isError=True, not a JSON-RPC exception.
        return CallToolResult(
            isError=True,
            content=[TextContent(type="text", text=f"Ticket {ticket_id} not found. Call search_tickets first.")],
        )
    if dry_run:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Preview: would set {ticket_id} -> {status} (key={idempotency_key})")],
            structuredContent={"applied": False, "ticket_id": ticket_id, "next_status": status},
        )
    apply_once(ticket_id, status, idempotency_key)
    return CallToolResult(
        content=[TextContent(type="text", text=f"Updated {ticket_id} -> {status}")],
        structuredContent={"applied": True, "ticket_id": ticket_id, "next_status": status},
    )


if __name__ == "__main__":
    # Local dev: transport="stdio" | Remote production: transport="streamable-http"
    mcp.run(transport="stdio")
```

## 2. TypeScript (`@modelcontextprotocol/sdk`)

```ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({ name: "tickets", version: "1.0.0" });

server.registerTool(
  "search_tickets",
  {
    description:
      "Find tickets by status. Use when locating records; not for creating or editing.",
    inputSchema: {
      status: z.enum(["open", "in_progress", "closed"]).default("open"),
      limit: z.number().int().min(1).max(50).default(20),
      cursor: z.string().optional(),
    },
    outputSchema: {
      items: z.array(
        z.object({ id: z.string(), title: z.string(), status: z.string() })
      ),
      total: z.number().int(),
      next_cursor: z.string().nullable(),
    },
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
  },
  async ({ status, limit, cursor }) => {
    try {
      const page = await queryBackend({ status, limit, cursor });
      return {
        content: [{ type: "text", text: JSON.stringify(page) }],
        structuredContent: page,
      };
    } catch (err) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: `Failed to search tickets (${String(err)}). Retry or narrow status.`,
          },
        ],
      };
    }
  }
);

// For remote deployments, mount StreamableHTTPServerTransport on POST /mcp
// with Origin validation and OAuth 2.1 middleware instead of legacy HTTP+SSE.
await server.connect(new StdioServerTransport());
```

## 3. Smoke-test with MCP Inspector

Check the live schema, `outputSchema`, `isError` payloads, and annotation values:

```
npx @modelcontextprotocol/inspector python server.py
```

Dump `tools/list` JSON and run `python scripts/lint_mcp_surface.py tools.json`
before shipping.
