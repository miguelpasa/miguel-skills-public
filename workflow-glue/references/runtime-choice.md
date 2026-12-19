# Runtime & Durable-Execution Choice Matrix

Choose the simplest runtime that survives restarts, rate limits, and multi-hour
or multi-day human approval pauses.

| Runtime | Best for | Approval pause/resume | Ops overhead | Trade-offs |
|---------|----------|----------------------|--------------|------------|
| **Cron + SQLite/Postgres ledger** | Low-to-medium volume, single host, 1–5 workflows | Good (`approval_requests` table polled on next tick) | Very low | You own heartbeat alerts, backups, and locking (`FOR UPDATE SKIP LOCKED`) |
| **GitHub Actions (scheduled / dispatch)** | Repo-adjacent chores, weekly digests, CI checks | Moderate (environment protection or PR/issue checkpoint) | Very low | Cold starts, coarse 5–15 min cron jitter, secret-scoping care |
| **Durable execution** (Temporal, Inngest, Trigger.dev, Cloudflare Workflows, DBOS) | Multi-stage pipelines, long human-in-the-loop waits, strict replay guarantees | Excellent (native suspend/signal with zero idle compute) | Low–Medium (managed) / High (self-hosted Temporal) | Vendor/SDK lock-in; overkill for a 10-line nightly script |
| **Low-code** (n8n, self-hosted) | Ops-owned integrations with many SaaS connectors | Good (wait/webhook nodes) | Medium | Harder to diff, code-review, and unit-test prompts/logic |

## Durable approval-gate pattern

Never keep a process sleeping in memory waiting for a human:

1. Persist the drafted output, `input_hash`, `prompt_version`, and `approval_state='pending'` in the ledger (`references/ledger-schema.sql`).
2. Emit the exact payload (never just an agent summary) to the approval surface with an expiration deadline and signed action token.
3. On approve/edit/reject, verify the approver identity and state transition (`pending -> approved|rejected`), then enqueue the idempotent execution step.
4. On expiry, mark `expired`, alert the owner, and take **no external action**.
