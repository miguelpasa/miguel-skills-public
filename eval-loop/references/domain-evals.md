# Domain Evals: RAG, Agents, and Judge Calibration

## 1. RAG eval decomposition

Never grade a RAG pipeline with a single end-to-end score — you cannot tell whether
a failure came from retrieval or generation. Score both stages separately:

| Stage | Metric | What it catches |
|-------|--------|-----------------|
| **Retrieval** | `Recall@k`, `MRR` / `nDCG@k` | Relevant chunk never fetched or ranked too low |
| **Generation — Groundedness** | Claim-level faithfulness against retrieved chunks | Hallucinated facts not supported by context |
| **Generation — Answer quality** | Correctness vs reference + citation accuracy | Right chunks fetched, wrong synthesis or missing citation |

Fix retrieval first: no prompt tuning rescues a missing document.

## 2. Agent evals (multi-turn & tool use)

- **Grade final state, not just transcript text.** Did the ticket change, the file
  parse, the test pass, the DB row match? Assert environment state after the run.
- **Isolate environments per trial.** Reset database/filesystem/temp branch before
  every run so earlier trials cannot leak state into later ones.
- **Measure `pass@k` AND `pass^k`.**
  - `pass@k`: probability *at least 1* of `k` trials succeeds (capability ceiling).
  - `pass^k`: probability *all `k`* trials succeed (reliability users feel).
  - An agent with 80% single-trial pass rate drops to ~33% on `pass^5`. Run
    `python scripts/eval_stats.py` to compute both exactly.
- **Track trajectory health:** tool-call count, tool-error rate, retries, and human
  interventions alongside pass rate and cost per solved task.

## 3. LLM-as-judge calibration protocol

Before trusting an LLM judge on open-ended outputs:

1. **Sample 30–50 representative cases** spanning clear passes, clear fails, and
   borderline outputs. Have a human label them first (blind to the judge).
2. **Mitigate known biases:**
   - **Position bias** (for pairwise comparison): run both `(A, B)` and `(B, A)`;
     treat disagreements as ties.
   - **Verbosity bias:** anchor rubrics explicitly on facts/criteria, never length.
   - **Self-preference bias:** avoid judging a model exclusively with itself.
3. **Score agreement with `eval_stats.py`:** pass `human_pass` and `judge_pass` in
   the JSONL log. Target **Cohen's kappa >= 0.80** (minimum 0.70 for triage) and
   inspect both TPR and TNR so the judge is not rubber-stamping passes or failures.
4. **Re-calibrate** whenever the judge model, rubric, or task distribution shifts.
