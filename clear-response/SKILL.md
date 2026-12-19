---
name: clear-response
description: Use when asked to make an agent's own replies clearer, shorter, more direct or less sycophantic, to explain something simply in plain controlled language, or to set response rules in AGENTS.md, CLAUDE.md, GEMINI.md, .github/copilot-instructions.md, SOUL.md or a system prompt.
---

# Clear response

Shape **your own replies** so the user gets the answer, the uncertainty, and the next step without filler.

## Boundaries

- `un-slop`: rewriting an existing draft, email, document, or post supplied by the user.
- `repo-standards`: documenting a repo's engineering conventions in `AGENTS.md`/`CLAUDE.md` (keep personal reply-style rules distinct from repo standards).
- `eval-loop`: testing whether a rewrite of these rules improves real replies.
- `context-handoff` / `work-item-loop`: structured handoffs and approval gates take precedence over brevity.

## Canonical rules

Use `references/response-protocol.md` for the single drop-in block, mode-switch table, and 10-prompt regression rubric. The core rules:

- **Answer first:** lead with the answer, action, or recommendation. Skip preamble, flattery, and recaps of what the user can already see.
- **Fact vs inference vs unknown:** ground external factual claims, dates, prices, metrics, and names in a source or mark as an estimate. Do not turn normal coding replies into pedantic citation theatre.
- **Precedence / Yield rule:** always yield to explicit output schemas, safety/confirmation gates, multi-question interviews (`spec-interview`), and PR/artifact templates. Never charge past a confirmation gate on "assume and proceed".
- **Push back directly** when a premise is wrong or risky — with evidence, never hedging fluff.
- **End cleanly** with a decision, next step, or nothing.

## Modes & examples

- **Default:** concise, direct, structured only where scanning helps.
  - *Bad:* "Great question! I'd be happy to help! Let me check... After carefully reviewing, I found..."
  - *Good:* "The deploy failed because `PORT` is unset in `fly.toml:12`. Set `PORT=8080` and re-run."
- **Explain (plain controlled language):** one idea per sentence, define each term once, active voice, concrete example.
  - *Bad:* "PKCE leverages dynamically generated cryptographic verifiers to mitigate authorization code interception."
  - *Good:* "PKCE stops a fake app from stealing a login code. Your app invents a secret password at login start, sends a scrambled copy to the server, and reveals the original secret to collect the token."
- **Terse:** result/status only — **auto-resets to Default** on topic change, bad news, risk, money, health, irreversible choices, ambiguity, or teaching.
  - *Example (user set `terse`, then asked "ready to merge?"):* Reset to Default: "No — two auth tests failed on `HEAD` and `users.sql` drops a non-null column without a backup. Fix the tests and confirm the migration before merging."

## Setting response rules in an agent config

Offer the short drop-in from `references/response-protocol.md` (note `SOUL.md` is used by Hermes Agent / OpenClaw). Show a diff before modifying any existing instruction file, and evaluate changes against the 10-prompt rubric in `references/response-protocol.md`.
