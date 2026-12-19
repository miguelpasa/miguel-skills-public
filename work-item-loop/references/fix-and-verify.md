# Fix-and-verify loop

Every in-scope failure or issue found by tests, clickthrough, CI or review goes through
this loop. Out-of-scope pre-existing issues are reported, not fixed, unless the user agrees.

## Behavioral issues

1. **Reproduce.** Add a focused unit regression test that fails for the same reason as
   the issue. Run it before the fix and confirm it fails.
   - If a unit test can't reproduce it, use the closest appropriate component,
     integration or E2E test, and explain why.
   - Never claim an unverified regression.
2. **Find the root cause before changing anything.** Read the whole error, check what
   changed recently, and trace the bad value or behavior back to where it starts. For
   any **non-trivial, flaky, or multi-boundary bug**, use `root-cause-debug` (rank 3–5
   falsifiable hypotheses to avoid single-idea anchoring; keep `[DEBUG-*]` probes clean
   with `scan-probes`).
3. **Fix** that cause, not the symptom, one change at a time. Run the regression and
   affected tests; confirm the regression now passes and related behavior is intact.
   - If the test was written or changed after the fix, remove only your fix, confirm the
     test fails, then restore it and confirm it passes.
4. **Re-walk the journey.** If the issue came from clickthrough or affects a user journey,
   repeat the same browser journey and confirm the original problem is gone. Check relevant
   error and edge cases without unintended writes to shared data.
5. **Retry.** If it still fails, go back to step 2 with what you learned and repeat steps
   2–4 — at most **three retries** after the initial failure for that issue. Newly discovered in-scope issues enter this
   loop too. Re-run the broader relevant checks after fixes.
6. **Exit.** Continue only when the regression, affected checks and applicable clickthrough
   pass. If retries are exhausted or reproduction is blocked, report the issue, evidence,
   attempted fixes and remaining failures — the story is **not** verified. After three
   failed retries, do not try a fourth: say whether the approach or design itself looks
   wrong, and why, and ask the user how to proceed. In an Epic, continue with independent
   stories meanwhile.

## Trivial-fix exemption

Non-behavioral changes skip step 1's failing regression test:

- typos and wording in UI copy, comments or docs
- renames with no behavior change
- formatting, lint-only and import-order fixes
- doc and type-annotation corrections

Still run the affected checks (lint, typecheck, tests touching the changed code) and
confirm they pass. If in doubt whether a change is behavioral, treat it as behavioral.
