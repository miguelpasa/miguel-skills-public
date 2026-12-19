-- Reference ledger schema for reliable AI-step workflows (SQLite / Postgres compatible style).
-- Adapt timestamp/JSON types to your database engine (e.g. JSONB / TIMESTAMPTZ in Postgres).

CREATE TABLE IF NOT EXISTS workflow_runs (
    run_id          TEXT PRIMARY KEY,
    workflow_name   TEXT NOT NULL,
    trigger_type    TEXT NOT NULL,          -- schedule | webhook | manual | replay
    trigger_key     TEXT,                   -- deduplication key from event/webhook
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    status          TEXT NOT NULL,          -- running | succeeded | partial_failure | failed
    heartbeat_at    TEXT NOT NULL,          -- checked by dead-man's-switch silence alert
    total_cost_usd  REAL NOT NULL DEFAULT 0,
    error_summary   TEXT
);

CREATE TABLE IF NOT EXISTS workflow_items (
    item_id         TEXT PRIMARY KEY,
    run_id          TEXT NOT NULL REFERENCES workflow_runs(run_id),
    item_key        TEXT NOT NULL,          -- business key (never timestamp alone)
    idempotency_key TEXT NOT NULL UNIQUE,   -- guards external side effects on retry/replay
    input_hash      TEXT NOT NULL,
    stage           TEXT NOT NULL,          -- shadow | draft | approved | executed | skipped | dlq
    model_version   TEXT,
    prompt_version  TEXT,
    confidence      REAL,
    model_output    TEXT,                   -- JSON payload from bounded model step(s)
    side_effect_ref TEXT,                   -- external message/ticket/tx ID once executed
    attempt_count   INTEGER NOT NULL DEFAULT 0,
    cost_usd        REAL NOT NULL DEFAULT 0,
    last_error      TEXT,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approval_requests (
    approval_id     TEXT PRIMARY KEY,
    item_id         TEXT NOT NULL REFERENCES workflow_items(item_id),
    exact_payload   TEXT NOT NULL,          -- exact action shown to approver, not a summary
    state           TEXT NOT NULL,          -- pending | approved | edited | rejected | expired
    decided_by      TEXT,
    edited_payload  TEXT,                   -- diffed regularly to improve deterministic rules
    expires_at      TEXT NOT NULL,
    decided_at      TEXT
);

CREATE TABLE IF NOT EXISTS dead_letter_items (
    dlq_id          TEXT PRIMARY KEY,
    item_id         TEXT NOT NULL REFERENCES workflow_items(item_id),
    reason          TEXT NOT NULL,
    attempts        INTEGER NOT NULL,
    first_failed_at TEXT NOT NULL,
    last_failed_at  TEXT NOT NULL,
    resolved_at     TEXT,
    resolution_note TEXT
);

-- Safe replay query: only retry items that have NOT already produced an external side effect.
-- SELECT item_id, idempotency_key FROM workflow_items
-- WHERE stage = 'dlq' AND side_effect_ref IS NULL;
