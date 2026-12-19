# Working patterns (wired to `SKILL.md` §1–§4)

Short companion to `SKILL.md`. Only patterns directly used by the delivery loop live here.

## Clarify gate & project invariants (§1)

- Ask only blocking ambiguities before locking the plan; route underspecified items to `spec-interview`.
- Check the plan against the repo's governing docs (and constitution/invariants file if present); surface conflicts rather than working around them.
- Downscope oversized specs into thin, verifiable vertical slices before coding.

## Surgical simplicity (§2)

- Prefer deleting dead paths over adding wrappers; every changed line traces directly to the ticket.
- Report out-of-scope pre-existing defects instead of making drive-by edits.

## Worktrees & parallel Epic execution (§4.3)

- Give each active Epic story its own `git worktree` (even when working sequentially) so Story 1 review revisions never collide with Story 2 changes.
- Only fan out parallel agents when requested or approved in the Epic plan, keeping the human merge gate per story.
- Keep inspectable checkpoints and verify every delegated agent's diff and test output yourself.

## Converge before reporting (§3–§4)

Compare code, tests, CI, and clickthrough against the acceptance criteria. Turn every gap into a fix-and-verify item until none remain or the remainder is explicitly reported.
