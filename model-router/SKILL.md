---
name: model-router
description: Use when choosing which model should handle a task or step, when asked "which model for this", "route this", "cut token costs" or "can a smaller or local model do this", or when designing a pipeline that mixes local, cheap and frontier models.
---

# Model router

Use the cheapest tier that reliably solves the task, and escalate only on verified failure. Routing is a measurement problem, not a preference: `eval-loop` measures reliability, `tool-scout` vets new models/providers, `workflow-glue` wires steps into automations, and `agent-boundary-audit` governs permissions.

## 1. Classify the task shape first

See `references/routing-table.md`. Name the shape before naming a model:
- **Decide:** classify, route, safety-check, score (often best handled by non-LLM specialists: SetFit, DeBERTa, GLiNER, fastText, or rules).
- **Extract:** pull fields into a strict JSON schema.
- **Transform:** summarise, rewrite, translate (consider async Batch APIs for ~50% savings).
- **Retrieve:** small embedder + dedicated reranker.
- **Reason / create:** open-ended design, hard debugging, long-horizon agent work.

## 2. Use the routing signal hierarchy (strongest first)

Do not rely blindly on verbalized JSON `"confidence"` scores — small LLMs are notoriously miscalibrated. Rank signals from strongest to weakest:

1. **Deterministic verifier** (compiler, tests, JSON Schema, regex/domain invariants).
2. **Non-LLM calibrated classifier** (SetFit, DeBERTa, GLiNER, fastText).
3. **Enum token logprobs** (probability margin on constrained yes/no or label tokens).
4. **Self-consistency agreement** (consensus across `N` cheap samples).
5. **Calibrated verbalized confidence** (only after bucketed ECE calibration in `eval-loop`).

## 3. Build the escalation ladder and check break-even math

Per step, define: starting tier, verification gate (no gate, no routing), escalation trigger, and ceiling (where failure means stop & report).

Compute whether a cascade actually beats calling frontier directly — **factoring in prefix-cache hit rates and Batch API discounts**:

```
python scripts/routing_calc.py cascade --cheap 0.001 --frontier 0.01 --accept 0.85 --cache-hit 0.7
```

A cascade wins only when `accept_rate` clears the break-even line; when provider prompt caching gives 75–90% discounts on a shared prefix, staying on one warm mid-tier model often beats cold multi-model hopping.

## 4. Mind data and licence boundaries

- Verify retention, training, and logging terms for both hosted and local runtimes (`tool-scout`).
- Distillation (strong teacher -> smaller model) requires checking the teacher's output terms/licence before training.
- Never route around terms (no subscription tokens in unauthorized harnesses, no free-tier pooling).

## 5. Measure cost per solved task

Track tier used, escalation rate, tokens, latency, and gate pass rate. Re-run `eval-loop` before downgrading a step or when prices/models shift.

## 6. Local models (fit AND bandwidth speed)

Before downloading any local weights, run the memory + KV-cache + bandwidth calculator (`references/local-model-fit.md`):

```
python scripts/routing_calc.py local --params 8 --bits 4.5 --context 16384 --kv-quant q8 --mem 16 --bandwidth 270
```

MoE total params determine RAM; active params and memory bandwidth determine tok/s.

## Failure modes

- **Frontier for everything:** trivial decisions billed at reasoning rates.
- **Cold-cache cascade:** hopping across models and losing 75–90% prefix-cache savings.
- **Verbalized confidence worship:** trusting uncalibrated `"confidence": 0.95` JSON fields.
- **Fits-but-crawls local model:** fits in RAM yet decodes at 4 tok/s due to memory bandwidth.
- **Cheap and unverified:** savings booked, errors shipped.
