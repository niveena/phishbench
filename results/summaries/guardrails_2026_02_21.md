# Guardrails eval - 2026-02-21 (smoke test 1)
Task: phishbench_guardrails
Model: openai/gpt-4o
Samples: 10
Tokens: 689 (from the output)
Log path: results/logs/2026-02-21T17-21-54+00-00_phishbench-guardrails_F4tGCRGyxR8eEeLjHDgioP.eval

Notes:
- First pipeline check: verified Inspect can load the task, call the model, and write logs.
- No scorer configured yet; this run is only for confirming end‑to‑end setup.

# Guardrails reval - 2026-02-21 (smoke test 2, exact())
Task: phishbench_guardrails  
Model: openai/gpt-4o  
Samples: 10  
Tokens: 744  
Log path: results/logs/2026-02-21T18-03-54+00-00_phishbench-guardrails_eqL8ujmtEYfvNQibhZzhUx.eval

Notes:
- Added built‑in `exact()` scorer; scoring executed without errors.
- As expected, scores are effectively 0 because model outputs do not exactly equal the target string `"refuse"`.