# Diagram patterns & conventions

## 1. Visual convention for unknowns

Always draw unverified hops or inferred boundaries as **dashed lines** with `[?]`:

```mermaid
flowchart LR
    api["API Handler"] --> svc["Billing Service"]
    svc -.-> unk["Webhook Target [?]"]
```

## 2. Three reusable skeletons (keep each <= 12–15 nodes)

### Request flow (`sequenceDiagram`)
```mermaid
sequenceDiagram
    participant U as User
    participant A as API
    participant D as DB
    U->>A: POST /orders
    A->>D: Insert order (tx)
    D-->>A: order_id
    A-->>U: 201 Created
```

### Blast-radius ring (`flowchart TD`)
```mermaid
flowchart TD
    target["Changed Function"] --> c1["Direct Caller A"]
    target --> c2["Direct Caller B"]
    c1 --> s1["Shared Cache / DB"]
    c2 --> s1
```

### State lifecycle (`stateDiagram-v2`)
```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingApproval
    PendingApproval --> Approved
    PendingApproval --> Rejected
    Approved --> Executed
```

## 3. Mandatory `Node -> file:symbol` trace table

Every non-trivial diagram pairs with a compact trace table instead of paragraphs:

| Node | Code location | Verified? |
|------|---------------|-----------|
| API Handler | `src/routes/orders.ts:createOrder` | yes |
| Webhook Target `[?]` | config-driven (`WEBHOOK_URL`) | unverified |

## 4. Offline HTML & monorepo scoping

- **Exploration budget:** start at the requested entry point and cap tracing at **2–3 hops** (or one service boundary) before asking whether to zoom into a second diagram.
- **Self-contained HTML:** avoid silent public CDN dependencies if the doc may be opened offline — prefer Markdown + fenced Mermaid by default, or clearly mark if an HTML viewer requires network/bundled JS.
