# Feedback loop shapes & playbooks

Pick the **fastest** loop that drives the real bug path unattended and fails on the exact symptom.

## 1. Loop shapes (fastest first)

1. Single unit test targeting the seam.
2. Small script invoking the library/function directly with a minimal fixture.
3. Component / integration test against an ephemeral local DB or test server.
4. CLI invocation with fixed args/env.
5. Local HTTP probe:
   - POSIX: `curl -sf http://localhost:PORT/path`
   - Windows PowerShell 5.1: `Invoke-RestMethod http://localhost:PORT/path` (avoid `curl`, which aliases `Invoke-WebRequest`)
6. Headless browser script driving the failing user journey.
7. Docker / container repro capturing OS/runtime mismatch.
8. Recorded trace / fixture replay (when production state cannot be reproduced locally).
9. **Static / trace-only mode:** when live reproduction is genuinely impossible, trace exact code lines against the redacted stack trace and state clearly that the hypothesis is statically inferred, not dynamically reproduced.

## 2. Reusable playbooks

### `git bisect run` (regressions: "this used to work")
```
git bisect start HEAD <good-sha>
git bisect run python -c "import subprocess,sys; sys.exit(subprocess.call(['pytest','-q','tests/test_bug.py']))"
```
Ensure the command exits `0` for good, `1..124` for bad, and `125` for unbuildable commits.

### Flake amplifier (intermittent / race bugs)
Run the test `N` times in a loop and capture failure rate (e.g., `3/20 failed`):
- PowerShell: `1..20 | ForEach-Object { pytest -q tests/test_flake.py }`
- POSIX: `for i in $(seq 1 20); do pytest -q tests/test_flake.py || echo "fail $i"; done`

Pin seeds/clocks or add targeted barrier delays to turn a 5% flake into a reliable repro before patching.

### Performance / memory regression harness
Never use boolean pass/fail for `"slow path"` bugs. Record **baseline vs after** over multiple runs (discarding 1 warmup): median (`p50`), tail (`p95`), and peak memory, on the same input size and hardware.

## 3. Root-cause report template

- **Mode:** Diagnose (read-only) / Fix (approved)
- **Symptom & repro command:** (exact command + exit code / metric)
- **Hypotheses tested:** (`H1..H5`, falsification checks, results)
- **Root cause:** `file:line` — legitimate state vs impossible state
- **Fix & locked seam:** (if Fix mode; plus sibling sites checked)
- **Probe cleanup:** `python scripts/debug_guard.py scan-probes .` -> clean
