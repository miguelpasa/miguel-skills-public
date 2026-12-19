# Eval record

- **Date:** YYYY-MM-DD
- **Decision / question:** (what adopting the candidate would change)
- **Baseline:** (prompt/model/config/version/temperature)
- **Candidate:** (single variable changed)
- **Pass bar:** (minimum gain, max cost/latency increase, veto regressions)
- **Holdout set:** (cases never inspected during tuning)
- **Trials per case (`k`):** (e.g. 5 for stochastic agents)

## Cases

| ID | Type (typical / edge / adversarial / regression) | Input summary | Expected outcome / assertion | Split (dev / holdout) |
|----|---------------------------------------------------|---------------|------------------------------|-----------------------|
| c1 | typical | | | dev |
| c2 | edge | | | dev |
| c3 | adversarial | | | holdout |
| c4 | regression | | | holdout |

## Multi-trial results (`python scripts/eval_stats.py base.jsonl cand.jsonl`)

| Metric | Baseline | Candidate | Delta |
|--------|----------|-----------|-------|
| Pass rate | | | |
| `pass@k` | | | |
| `pass^k` | | | |
| 95% bootstrap CI | — | — | [low, high] |
| McNemar exact `p` | — | — | |
| Cost / solved task | | | |
| Latency p50 / p95 (ms) | | | |
| Tool-error rate | | | |
| Human interventions | | | |

## Calibration (for confidence-emitting steps)

| Confidence band | n | Avg stated confidence | Actual accuracy |
|-----------------|---|-----------------------|-----------------|
| 0.0–0.2 | | | |
| 0.2–0.4 | | | |
| 0.4–0.6 | | | |
| 0.6–0.8 | | | |
| 0.8–1.0 | | | |

- **ECE:**
- **Judge Cohen's kappa / TPR / TNR (if model-judged):**

## Per-case regressions & improvements

- **Regressed:** (list by `case_id` with baseline -> candidate pass rate)
- **Improved:** (list by `case_id`)
- **Not measured:** (known blind spots)

## Kept / rejected edit log (for prompt & skill rewrites)

| Iteration | Change | `pass^k` / pass rate | Cost/solved | Kept? | Why |
|-----------|--------|----------------------|-------------|-------|-----|
| 1 | | | | yes / no | |

## Decision

**Ship / Hold / Reject** — (one sentence linking back to the pass bar and stats)
