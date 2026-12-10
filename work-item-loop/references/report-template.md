# Report templates

## Story report (at the merge gate)

```
## <item id> — <title>
PR/MR: <link> → <base branch>   Status: awaiting merge approval
Head commit: <sha>

### Delivered
- <acceptance criterion> — done / partial (why) / deferred to <item>

### Validation
| Check | Command | Result |
|---|---|---|
| Unit tests | `<exact command>` | pass (N tests) / fail (…) |
| Typecheck/build | `<exact command>` | … |
| E2E / other | `<exact command>` | … |

### Clickthrough
- Journeys exercised: …
- Edge/error cases: …
- Limitations: <no UI / deferred / blocked, and why>

### Review
- Reviewer: <Copilot | CodeRabbit | GitLab Duo | self-review (no reviewer configured)>
- Rounds: N of 3 — findings fixed: X, not applicable (explained): Y, remaining: Z
- Threads: automated all resolved / <open>; human all answered, open: <threads or none>
- Commits not independently reviewed: <shas or none>
- CI: <status>   Mergeable: <yes/no, why>

### Decisions
- <decision> — <approved by / authorized assumption> — <links>   (or: "No substantive decisions.")

### Outstanding
- Pre-existing issues found (not fixed): …
- Blockers / limitations: …
```

## Final report (end of run)

Story report(s) above, plus for an Epic:

```
## Epic <id> — <title>
| Story | State | PR | Notes |
|---|---|---|---|
| <id> | merged / awaiting merge / failed / blocked by <id> / deferred | <link> | … |

Remaining work: <blocked, deferred and failed stories, with reasons>
```

Never mark the Epic complete while any in-scope story is not merged.

## Epic checkpoint comment

Keep **one** comment on the Epic, edited in place (not a new comment per update). Start it
with a stable marker so it can be found on resume:

```
<!-- work-item-loop:checkpoint -->
**Work item loop — checkpoint** (updated <ISO timestamp>)
Plan approved by <user> on <date> for: <story ids>

| Story | Depends on | State | Branch | PR |
|---|---|---|---|---|
| <id> | <ids or —> | not started / in progress / PR open / awaiting merge / merged / failed / blocked | <branch> | <link> |

Next: <story id and why it's next>
Failures: <story — reason — evidence link>
```

On resume, read this comment first, verify each state against the live platform (it may
have changed since), then continue from "Next".
