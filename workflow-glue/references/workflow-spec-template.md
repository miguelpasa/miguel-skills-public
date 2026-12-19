# Workflow spec template

- **Workflow name:**
- **Owner (accountable human):**
- **Runtime chosen (`references/runtime-choice.md`):**
- **Current rollout stage:** Shadow / Draft & Approve / Scoped Auto-Execute
- **Volume, error cost & maintenance budget:**

## Flow

| Step | Type (deterministic / model / gate / action) | Input | Output / schema | Timeout & retry |
|------|----------------------------------------------|-------|-----------------|-----------------|
| Trigger | | dedup key: | | |
| Prep / filter | deterministic | | | |
| Model stage 1 | model (version pinned) | minimal fields | enum/JSON + signal | |
| *(Optional stage 2–3)* | model or deterministic | | | |
| Approval gate | gate (durable) | exact payload | approve / edit / reject | expiry: |
| External action | action (idempotent) | `idempotency_key` | `side_effect_ref` | |
| Ledger | deterministic (`references/ledger-schema.sql`) | run + item | audit row | |

## Failure handling & safety

- **Webhook auth (if event-driven):** HMAC signature / timestamp replay window.
- **Per-item isolation:** bad items route to `dead_letter_items` without stalling the batch.
- **Backpressure & rate limits:** max concurrency and provider RPM/TPM caps.
- **Silence alert (dead-man's switch):** alerts if `heartbeat_at` is older than ____.
- **Scoped credentials & redaction:** least-privilege tokens; PII/secrets stripped before logging.

## Promotion & retirement

- **Shadow -> Draft gate:** (eval score / diff review threshold)
- **Draft -> Scoped Auto-Execute gate:** (`eval-loop` numbers, max human edit rate, zero critical failures)
- **Automatic demotion trigger:** (DLQ spike or edit-rate jump reverts stage to Draft)
- **Retirement condition:** (when this workflow should be turned off)
