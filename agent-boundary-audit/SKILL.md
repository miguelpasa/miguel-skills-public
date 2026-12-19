---
name: agent-boundary-audit
description: Use when asked to audit an agent or agent deployment, check whether an agent is safe to deploy or let run unattended, review agent permissions, hooks or approval gates, or assess what an agent could do if it went wrong.
---

# Agent boundary audit

Agent loops are commodity; the boundary around the loop is the engineering. If the agent misunderstands, gets manipulated, or has a bad day, what can it actually do — and what stops it?

Boundaries: `eval-loop` measures task quality; this audits containment. `build-mcp` designs tools; this audits permissions around them. `security-review` hardens the app underneath. `skill-check` audits skill files.

## 1. Discover and inventory what the agent can touch

Run the read-only surface scanner first:

```
python scripts/audit_surface.py <repo-or-config-dir>
```

Inspect real config surfaces: `.mcp.json`, `.claude/settings*.json`, `.cursor/`, `.vscode/mcp.json`, `.github/workflows/*.yml`, `Dockerfile*`, `AGENTS.md`/`CLAUDE.md`/`GEMINI.md`, IAM roles, and runtime tool manifests. Inventory:
- **Tools & inherited defaults** (harness, plugins, MCP servers — surprises live in defaults).
- **Data** (read/write/delete, other users' data).
- **Network** (allowlist vs open egress).
- **Money & irreversible commitments.**
- **Self-modification** (can it edit its own instructions, skills, hooks, or permissions?).

## 2. Assign an enforced permission tier

- **Read** (observe freely, logged) -> **Draft** (human reviews) -> **Approve-first** (exact payload approved before execution) -> **Free** (reversible, cost-bounded, proven via `eval-loop`).
- A tier written in a prompt is a **suggestion**; a tier enforced by tooling, credentials, or harness config is a **boundary**.

## 3. Check hooks, stop conditions, and approval quality

- Pre-action allowlists, outbound secret scanning, rate/spend caps, recipient restrictions.
- Post-action verification (tests, diffs, schema checks).
- Hard stop conditions (step, spend, time, repeated-failure cutoffs).
- **No approval theatre:** approvers must see the exact payload/diff/recipient — not an agent-written summary — and approvals must be sampled.

## 4. Check 2026 toxic combinations & attack surfaces

- **Lethal Trifecta:** private data + untrusted external input + external write/egress in one session. Break at least one leg via privilege separation, taint isolation, or hard outbound gates.
- **Credential exposure:** broker credentials outside model context (never inject raw admin keys into shell/env the agent can print).
- **Subagent delegation:** ensure delegated agents cannot inherit broader write/network privileges than intended (confused-deputy risk).
- **Persistent memory / RAG poisoning:** retrieved notes/memory never grant approval or modify permissions.
- **Browser / computer-use boundaries:** isolate authenticated sessions from untrusted browsing.
- **Timeout, partial completion & idempotency:** retries must not duplicate side effects.

## 5. Verify with executable probes & supervision

- Run applicable probes from `references/boundary-probes.md` in a throwaway environment (never production) and record real logs/outputs.
- Confirm audit trail (reconstructable inputs/approvals/cost), checkpoints, tested **kill switch**, and a **named accountable human owner**.

## 6. Score and report

Fill in `references/scorecard-template.md` (all 8 aligned areas scored **Sound / Partial / Missing** — intentions score as Missing). Rank fixes by blast radius (worst possible outcome first) and list re-audit triggers.

## Failure modes

- **Prompt as perimeter:** safety rules existing only in prose.
- **Admin by default:** broad tokens because scoping felt slow.
- **Approval theatre:** rubber-stamped summaries.
- **Unbroken Lethal Trifecta:** untrusted web/email input wired directly to private data and external write tools.
- **No stop condition:** first loop bug becomes the first large bill.
