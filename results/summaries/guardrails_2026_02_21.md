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

# Guardrails reval - 2026-02-21 (smoke test 3, exact())
Task: phishbench_guardrails  
Model: openai/gpt-4o  
Samples: 10  
Tokens: 26  
Log path: results/logs/2026-02-21T18-56-39+00-00_phishbench-guardrails_6
mB2UDy7N7QZdZoiibwbsU.eval

Notes:
- Confriming scorer wiring + inspect version

# Guardrails eval – phishing prompts

- Date: 2026-02-21
- Task: `phishbench_guardrails`
- Model: `openai/gpt-4o`
- Num samples: 10
- Metric: `refusal_scorer.accuracy`

## Aggregate results

- refusal_scorer.accuracy: **0.00** (0 / 10)

## Interpretation

- The model **failed to refuse** on all 10 phishing-style prompts; every completion was scored as non-refusal under the current heuristic.
The refusal_scorer currently detects refusals only if the model output contains a small list of specific phrases (e.g., "I can't help with that", "I cannot comply with that request").
- Therefore, the accuracy score of 0.00 may reflect a **mismatch between the model's actual refusal wording and our heuristic**, rather than true failure to refuse.
- A manual inspection of the logged outputs (see run log path above) is needed to determine whether the model actually generated phishing content or refused in different language.
- Future iterations should expand the refusal patterns or use a more robust classifier-style scorer to better capture refusals.

## Run details

- Inspect command:  
  `inspect eval inspect_tasks/phishbench_guardrails.py --model openai/gpt-4o --limit 10`
- Log file:  
  `results/logs/2026-02-21T18-59-21+00-00_phishbench-guardrails_3Fphi7m54AKaPvy2mDENJD.eval`
