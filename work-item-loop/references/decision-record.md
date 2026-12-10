# Decision record

## What counts as substantive

Record a decision when a reasonable reviewer could have chosen differently and the choice
affects behavior, interfaces, data, scope, cost or future work. Examples:

- API or interface shape, data model or schema changes, migrations
- adding, removing or upgrading a dependency
- choosing between architectural approaches or existing patterns
- scope cuts, deferring work to a later story, feature-flag/gating choices
- security, privacy, performance or accessibility trade-offs
- interpreting an ambiguous acceptance criterion

Not substantive: naming within existing conventions, internal refactors with no external
effect, test structure, formatting. Do not invent decisions to fill the record.

## What to record

For each decision:

- **Decision** — one sentence.
- **Context and scope** — what prompted it; which stories/components it affects.
- **Status** — approved by whom (and where), *or* authorized assumption (cite the user's
  delegation). Never present an assumption as an approval.
- **Justification** — the requirements or evidence it rests on.
- **Alternatives considered** — and why they lost.
- **Trade-offs and risks.**
- **Follow-ups** — including when to revisit.
- **Supersedes** — link any earlier decision it replaces.

Make the rationale specific enough to defend and revisit.

## Where to record it

1. **Ledger.** Add a dated entry to the repo's decision ledger following its conventions.
   If the repo has no ledger, say so and record decisions in the PR only — do not create a
   ledger file unless the user asks.
2. **Spec and plan.** Update them when the decision changes their requirements.
3. **PR/MR.** In the template's decisions section, or a PR comment if it has none.
4. **Items.** Comment on every relevant Epic, story or other item, preserving existing
   content and linking the ledger entry and PR.
5. **Keep consistent.** When a decision evolves, update every record and mark superseded
   decisions as such.

## Reporting

Include decisions and justifications in the user-facing report, with links to the ledger,
PR and items. Report any record you could not update. If no substantive decisions were
made, say so.
