# Tool scout scorecard

One per tool. Keep evidence links next to the claim they support; a verdict with no
links is an opinion.

```markdown
# <tool> — <adopt | trial | ignore> (<date>)

**Claim:** what was promised, in one sentence, and where it was seen.
**Job:** what the user would use it for, and what it replaces.

## Evidence
- Alive: last release/commit, maintainer activity, issue response.
- Real: code read, and whether it matches the claim.
- Licence: name, and whether it permits the intended use.
- Cost: free tier limits, price at likely volume, exit cost.
- Claimed numbers: verified / unverified, and the method if any.

## Risks
- Install scripts and hooks: what they run, fetch and write.
- Permissions and tokens: scope requested, scope actually needed.
- Data flow: what leaves the machine, and to whom.
- Dependencies and provenance: count, pinning, publisher vs repository owner.

## Comparison
- Current setup, switching cost, and what would be lost.
- The one thing this does clearly better, if any.

## Trial (if run)
- Environment, test, time box, result against the claim.

## Decision
- Verdict, the deciding reasons, and what would change it.
- Unverified: anything taken on trust or not checked.
```

Scoring, if the user wants numbers: rate fit, evidence, security, cost and maintenance
1–5 each, but never average away a failing security or licence check — either one can
veto an otherwise high score.
