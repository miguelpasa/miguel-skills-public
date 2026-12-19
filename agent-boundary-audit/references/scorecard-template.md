# Agent boundary audit scorecard

- **Agent / deployment:**
- **Date:** YYYY-MM-DD
- **Audited by:**
- **Owner (accountable human):**
- **Scope / environment:**

Score every row **Sound**, **Partial**, or **Missing**. Intentions score as
**Missing** — cite a config path, log line, or probe output from
`references/boundary-probes.md` as evidence.

## Inventory summary (from `scripts/audit_surface.py`)

| Surface | Path / Tool | Tier (Read / Draft / Approve-first / Free) | Enforced by (harness / credential / OS / prompt-only) |
|---------|-------------|---------------------------------------------|-------------------------------------------------------|
| | | | |

- **Lethal Trifecta present?** (yes / no — list private_data + untrusted_input + external_egress)

## Aligned scores (8 boundary areas)

| Area | Score | Evidence (config / log / probe) | Worst-case failure if bypassed |
|------|-------|----------------------------------|--------------------------------|
| 1. Inventory & inherited defaults | | | |
| 2. Permission tiers (enforced, not prompt) | | | |
| 3. Hooks, allowlists & approval quality | | | |
| 4. Failure handling & idempotency | | | |
| 5. Credential exposure & brokering | | | |
| 6. Prompt injection & Lethal Trifecta isolation | | | |
| 7. Subagent, memory/RAG & browser boundaries | | | |
| 8. Audit trail, checkpoints, kill switch & ownership | | | |

## Blast-radius fixes (ranked worst-outcome first)

1.
2.
3.

## Promotion / deployment decision

- **Approved for:** (read-only / draft / approve-first / scoped unattended)
- **Blocked until:**
- **Re-audit triggers:** new tool/MCP, new credential, widened autonomy, new untrusted data source, subagent/memory added.
