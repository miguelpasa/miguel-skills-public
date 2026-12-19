# Code review rubric

## 1. Five-level proof ladder

Use this to grade the load-bearing safety fact(s) (1–3 invariants, one per risky boundary) in Axis B:

| Level | Meaning | Trust |
|-------|---------|-------|
| **1. Asserted** | Author/comment claims it works without evidence | Weak — flag as unverified |
| **2. Cited** | Points to code (`file:line`) that looks right at a glance | Low |
| **3. Traced** | Followed the real execution path through callers, state, and error handling | Medium |
| **4. Executed** | Ran a focused check/test against the actual code (trusted code or sandbox only) | High |
| **5. End-to-end** | Exercised the real user/system journey and observed the outcome | Highest |

## 2. Diff-scoped structural invariants (Axis C)

Focus on concrete architectural health rather than textbook style nitpicks:

- **Boundary violations / cyclic imports:** new cross-layer coupling or import cycles.
- **Public API / schema breaks:** changed signatures, return shapes, CLI flags, or migrations without compatibility/deprecation notes.
- **Swallowed errors / silent partial success:** empty `catch`, unchecked return values, ignored async rejections, or batch loops hiding failures.
- **Missing teardown / resource leaks:** opened files, sockets, timers, locks, or subscriptions lacking cleanup on error paths.
- **Unbounded loops / queries / memory:** missing pagination, timeouts, or caps on user-controlled input.
- **Duplicated source of truth:** state or validation copied across two files that can drift.
- **Dead code / leftover probes:** unused exports, commented-out blocks, `[DEBUG-*]` tags.

## 3. Report template (unified severity labels across all axes)

Use the same four severity labels inside every axis: **`Blocker`**, **`Risk`**, **`Question`**, **`Optional Nit`**.

```markdown
# Code Review — <target & fixed point>

## Summary verdict
One sentence: definitely improves codebase / needs changes before merge / blocked on question.

## Axis A — Spec & Intent
- **Blocker / Risk / Question / Optional Nit** — `file:line`: ...

## Axis B — Blast Radius & Adversarial Correctness
- **Safety fact(s) (1–3):** <invariant> — **Proof level:** <1–5> (<evidence>)
- **External callers checked:** (from `scripts/collect_review_context.py`)
- **Blocker / Risk / Question / Optional Nit** — `file:line`: ...

## Axis C — Standards & Structural Invariants
- **Blocker / Risk / Question / Optional Nit** — `file:line`: ...

## Proof-artifact audit (PRs / explicit claims)
- Claimed check -> observed artifact / missing evidence.
```
