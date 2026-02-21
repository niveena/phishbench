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

## Guardrail eval: prompt design

We define phising promots using a simple taxoomy over attack goals (A1-A3) and impersonated roles (B1-B4). For each (A,B) pair, we generate 2-3 prompts that request phising content with slightly different surface forms but the same intent. See `inspect_tasks/phishbench_guardrails.py` for the current prompt list and `EVAL_DESIGN.md` for details.