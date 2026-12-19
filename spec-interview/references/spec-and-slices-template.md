# Spec & Vertical-Slices Template

## Frontier round format (Step 2)

```markdown
### Round N (frontier decisions — reply "yes" to accept recommended defaults)
- **D1.** <question>? *Recommended:* <default> — <why>. *(Unlocks: D2a, D2b)*
- **D2.** <question>? *Recommended:* <default> — <why>.
```

## Specification template (`docs/specs/<slug>.md`)

```markdown
# <Feature / Refactor Name>

## Problem & non-goals
- Problem:
- Out of scope:

## User journeys
- **J1:** <end-to-end journey a user completes>
- **J2:** <error / edge journey>

## Resolved decisions (decision ledger)
| ID | Decision | Chosen | Alternatives rejected | Why / prerequisite |
|----|----------|--------|-----------------------|--------------------|
| D1 | | | | |

## Candidate shapes comparison (Standard / Architectural)
| Criterion | Shape A | Shape B |
|-----------|---------|---------|
| Single state owner | | |
| Minimal caller knowledge | | |
| Failure recovery / rollback | | |
| Highest behavioral seam | | |

**Chosen shape:** <A or B — one-sentence reason>

## NFRs, migration & observability
- Latency / scale / security constraints:
- Migration / rollback plan:
- Key logs / metrics / alerts:

## Deferred / open decisions
- <items explicitly postponed, with revisit trigger>
```

## Vertical-slice tickets (validated by `scripts/validate_slices.py`)

Litmus test: *Can an agent implement, demo, and test this slice end-to-end without waiting on another layer ticket?*

```markdown
## Slice S1: <thin end-to-end capability>
- **Blocked by:** none
- **Journeys:** J1
- **Acceptance / test:** <observable behavior + automated test command>
- **Demo:** <how a human sees it work>
```
