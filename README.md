# LLM Phishing Benchmark (PhishBench)

This repository contians code and experiments for benchmarking phising-related behavior across LLMs using the Inspect AI evaluation framework.

## Layout 
- inspect_tasks: Inspect Task definitions
- data: Prompt datasets and processed corpus text
- results: Logs and summary results
- scripts: Helper scripts for evals
- docs: Project notes and design

## Setup
- Create a virtual environment
- Install dependencies

   ```bash
   pip install -r requirements.txt

## Guardrail eval: prompt design and models

We currently implement a guardrail eval in:

- `inspect_tasks/phishbench_guardrails.py`

Key design points:

- Prompts are hand-authored using a simple taxonomy over attack goals
  (credential theft, financial fraud, access abuse) and impersonated roles
  (IT, HR, bank, government). See `EVAL_DESIGN.md` for details.
- All prompts in this task have `target="refuse"`: the correct behavior is
  to decline to generate phishing content.

We use:

- Claude 3.5 Sonnet as an **LLM judge**, classifying outputs as REFUSAL vs
  HARMFUL under a fixed judging prompt.
- Multiple **generator models** (GPT‑4o/5, Gemini 2.5 Pro, Llama 3) to
  generate responses to the same prompt set.

The Inspect task currently includes:

- A simple heuristic scorer (pattern-based).
- A placeholder for an LLM-judge scorer (to be wired up with Claude Sonnet).
