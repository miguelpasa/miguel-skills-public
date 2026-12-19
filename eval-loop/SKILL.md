---
name: eval-loop
description: Use when asked to evaluate, compare or benchmark a prompt, model, agent, RAG setup or AI feature change, to check whether a change made an AI system better or worse, or when the user asks "eval this", "compare these models" or "did that improve it".
---

# Eval loop

Answer "is this change better?" with a small, honest measurement instead of a vibe. A dozen well-chosen cases run carefully beat a thousand run carelessly.

## Boundaries

- `model-router`: choosing tiers, cascade break-even math, and routing policy (this skill supplies the measurement).
- `tool-scout`: vetting a new tool, model, or observability product before adopting it.
- `code-review`: reviewing diffs, PR health, and proof artifacts.
- `agent-boundary-audit`: auditing permissions and safety boundaries (not task quality).

## 1. Define the decision

- Name the change under test and the baseline it must beat — one variable at a time.
- Agree the pass bar before running: required gain, cost/latency ceiling, and veto regressions.
- Anchor on human judgement: measure what correlates with a human accepting or rejecting the output.

## 2. Build the case set

Use `references/eval-template.md`. Include **typical**, **edge**, **adversarial** (prompt injection, data exfil), and **regression** (every past failure) cases.

- Write the expected outcome before running; cases without assertions are demos, not evals.
- Version the case set with the code and hold out a split never inspected while tuning.
- For **RAG** (retrieval vs generation) or **multi-turn agents** (state assertions, isolated resets), follow `references/domain-evals.md`.

## 3. Score and calibrate

Pick the cheapest trustworthy grading:

- **Deterministic checks first:** exact match, JSON schema, state assertions, required/forbidden terms, tool calls, citations.
- **LLM-as-judge** only after calibrating against 30–50 blind human labels (`references/domain-evals.md`: position/verbosity debiasing, target Cohen's kappa >= 0.80).
- **Human spot-check** a sample every run, including automated passes.
- **Confidence calibration** (for steps emitting confidence used by `model-router`): bucket by stated confidence vs actual accuracy; re-measure whenever the model or prompt changes.

## 4. Run baseline and candidate identically

- Same cases, same scoring, same isolated environment; log model version, temperature, and date.
- Record **cost and latency** (tokens, cost per solved task, p50/p95 latency) alongside pass rate.
- Run `k` repetitions per case for stochastic systems (`k >= 3`–`5`) and analyze with `scripts/eval_stats.py`:

```
python scripts/eval_stats.py baseline.jsonl candidate.jsonl -k 5
```

It computes `pass@k` (capability ceiling), `pass^k` (all-trials reliability), paired bootstrap 95% CI, exact McNemar p-value, bucketed ECE calibration, judge Cohen's kappa/TPR/TNR, cost-per-solved-task delta, and a `SHIP / HOLD / REJECT` summary.

## 5. Gate and report

- Compare against the step-1 pass bar and report: cases/trials, baseline vs candidate, `pass@k`/`pass^k`, confidence interval, named regressions, cost/latency deltas, scoring weaknesses, and what was not measured.
- In CI, gate on deterministic and regression cases; fail on named regressions even if the average improves.
- Add every newly discovered failure to the regression set.

## 6. Benchmark gate for prompt and skill rewrites

- For production prompts, agent configs, automated self-improvement loops, and behavioural rewrites of established skills, require the candidate to beat baseline on a fixed task set run identically for both.
- Log **both kept and rejected edits** with scores (`references/eval-template.md`) so future optimizers do not retry dead ideas.
- Automated optimization loops require a fixed budget (cases, runs, spend), a hidden held-out set, and human approval before landing edits.

## 7. Harness A/B and observability

- Benchmark the harness, not just the model: same model, same 20–30 real tasks, compare **cost per solved task** (not cost per call).
- Minimum trace set: pass rate, cost per task, latency, tool-error rate, human interventions.
- A/B expensive multi-agent/reviewer harnesses against a plain baseline before defaulting to them.

## Failure modes

- **Benchmark theatre:** public leaderboard numbers replacing your own cases.
- **Single-run luck:** ignoring variance and `pass^k` on stochastic agents.
- **Judge worship:** uncalibrated model judges treated as ground truth.
- **Cherry-picked cases:** omitting edge and adversarial inputs.
- **Silent drift:** comparing old scores after provider model updates without logging versions and dates.
