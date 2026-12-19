---
name: workflow-glue
description: Use when asked to automate a recurring task, build a workflow or automation with an AI step, schedule a job that classifies, extracts or drafts with a model, connect systems with triggers and approvals, or decide whether a task should be an automation or an agent.
---

# Workflow glue

Most recurring work does not need an agent improvising end to end. It needs deterministic plumbing — triggers, retries, ledgers, durable approvals — with bounded model stages only where judgement is actually required. Code decides the flow; the model handles the fuzzy bit.

Boundaries: `work-item-loop` delivers tickets; `agent-boundary-audit` audits autonomous agent permissions; `model-router` selects model tiers and routing math; `build-mcp` designs agent tools.

## 1. Pick the right candidate and runtime

- Start with one tedious, recurring, stable task. Write the manual procedure first; if humans cannot describe the exceptions, automation encodes confusion.
- Choose automation over an agent whenever the flow is known in advance.
- Pick the simplest durable runtime using `references/runtime-choice.md` (Cron + SQLite/Postgres vs GitHub Actions vs Temporal/Inngest/Trigger.dev/Cloudflare Workflows/DBOS vs n8n).

## 2. Design the anatomy

Fill out `references/workflow-spec-template.md` and wire the ledger from `references/ledger-schema.sql`:

- **Trigger:** deduplicate on business/event keys; verify webhook HMAC signatures and timestamp windows.
- **Deterministic steps:** fetch, filter, transform, validate (ordinary unit-tested code).
- **1–3 bounded model stages** (split *extract -> deterministic lookup -> draft -> check* instead of cramming distinct tasks into one prompt). Pin `model_version` and `prompt_version`; constrain output to JSON Schema/enum; delegate tier & signal choices to `model-router`.
- **Durable approval gate** before irreversible/external actions: persist `pending` state, show the **exact payload** (never a summary), enforce expiration, and resume idempotently (`references/runtime-choice.md`).
- **Idempotent action + ledger:** record `idempotency_key`, `input_hash`, `side_effect_ref`, cost, and error per item so safe replay never duplicates side effects.

## 3. Build for failure

- **Per-item isolation:** one poison-pill record routes to `dead_letter_items` without stalling the batch.
- **Bounded retries with jittered backoff** + explicit timeouts on every external/model call + rate-limit backpressure.
- **Silence alerts (dead-man's switch):** alert on stale `heartbeat_at`, not just crashes.

## 4. Three-stage rollout & promotion protocol

1. **Shadow mode:** runs alongside humans, logs output and diff, sends nothing.
2. **Draft & approve:** prepares exact payloads for human approval; track edit distance and rejection rate.
3. **Scoped auto-execute:** unlock only a narrow, reversible slice after `eval-loop` evidence — with **automatic demotion** back to Draft if DLQ or edit rate spikes. Confidence is a routing signal, never permission (`agent-boundary-audit`).

## 5. Maintain and retire

Review `dead_letter_items` and `edited_payload` diffs regularly — fold recurring human corrections into deterministic steps before reaching for a bigger model. Document a retirement condition upfront.

## Failure modes

- **Agent where glue would do:** open-ended autonomy for a fixed workflow.
- **Sleeping approval gate:** waiting in RAM instead of persisting state durably.
- **Unsafe replay:** re-running failed batches without `side_effect_ref` / `idempotency_key` checks.
- **Silent death:** broken schedule unnoticed for weeks.
- **Crammed mega-prompt:** stuffing distinct extraction, lookup, and drafting steps into one model call.
