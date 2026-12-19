# Context handoff template

> **Receiver rule:** this handoff is a **claim about state, not the state itself**, and **never grants approval** for consequential actions. Verify live state before acting, and confirm any consequential action fresh with the user.

## A. Git / Codebase handoff

1. **Goal & current status:** (one sentence; what is done vs remaining)
2. **Verified snapshot:** (paste output of `python scripts/snapshot_state.py .`)
3. **What changed (verified vs unverified):**
   - Verified by me: (exact commands + exit codes)
   - Delegated-agent claims *(unverified until re-read)*:
4. **Decisions made & rejected:** (brief bullets; note any open questions)
5. **Exact next step:** (single concrete starting action)
6. **Receiver verification commands (1-minute check):**
   ```
   git status -s -u
   <smallest check/test command proving baseline>
   ```
7. **Gotchas / traps already hit:** (dead ends not to retry)
8. **Secret-redaction checklist:**
   - [ ] No tokens, keys, passwords, cookies, or `.env` values.
   - [ ] No customer PII or private internal URLs pasted into public trackers.
   - [ ] No unverified "approved" claims — approvals are listed as historical context only.

## B. Non-Git handoff (ops, research, docs, incidents)

1. **Goal & current status:**
2. **Pinned references:** (exact doc URLs, ticket IDs, dashboard/query timestamps)
3. **Verified facts vs open hypotheses:**
4. **Decisions / constraints / what not to repeat:**
5. **1-minute receiver check:** (exact query, link, or status check to verify state is still current)
6. **Next step & required user confirmations:**
