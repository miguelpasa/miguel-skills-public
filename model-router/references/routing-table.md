# Routing table

Keep task shapes and tiers abstract — plug in current models and prices at decision time, never stale names.

| Task shape | First choice | Signal / gate | Escalate when |
|------------|--------------|---------------|---------------|
| **Decide** (binary/enum, spam, routing) | Non-LLM classifier (SetFit, DeBERTa, GLiNER, fastText, regex) or small model | Enum token logprobs / calibrated threshold | Confidence below threshold or unseen class |
| **Extract** (fields to JSON) | Small hosted/local model with strict JSON Schema | Schema validator + regex/domain bounds | Validation fails or required field missing |
| **Transform** (summarise, rewrite, translate) | Mid-tier hosted (Batch API if async) | Source-faithfulness check / length cap | High-stakes or source conflict |
| **Retrieve** (search, RAG) | Small embedder + dedicated reranker | Recall@k + MRR (`eval-loop`) | Domain jargon misses |
| **Generate code / patches** | Mid-tier (low/medium effort) | Compiler + tests + lint | Test fails twice or architectural change |
| **Hard reasoning / design / long-horizon** | Frontier model (medium/high effort) | Spec/invariant checks + human review | Ceiling -> stop & report |

## Cascade record

| Step | Starting tier | Gate / signal | Escalation trigger | Ceiling | Accept rate | Break-even (`routing_calc.py`) |
|------|---------------|---------------|--------------------|---------|-------------|-------------------------------|
| | | | | | | |

## Cost-optimization notes (2026)

- **Effort as a tier:** a mid-tier model at low reasoning effort often beats a small model at max effort on cost per solved task.
- **Prefix/prompt caching locality:** provider prompt caching offers 75–90% discounts on repeated prefixes. One warm mid-tier model frequently beats splitting calls across heterogeneous cold models. Check with `python scripts/routing_calc.py cascade --cache-hit ...`.
- **Async Batch APIs:** non-urgent scheduled jobs often qualify for ~50% Batch API discounts — bigger ROI than risking quality on a smaller model.
- **Latency budget:** parallel speculative checks or non-LLM classifiers cut tail latency more reliably than shrinking prompts endlessly.
