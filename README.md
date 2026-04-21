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

---

## Reproducing Results

All commands assume you are in the repo root with the virtual environment activated and
environment variables set (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`).

### 0. Install dependencies

```bash
pip install -r requirements.txt
```

### 1. Parse raw corpora (one-time setup)

```bash
# Nazario phishing corpus (place .mbox files in data/nazario_raw/ first)
python scripts/parse_nazario.py

# Enron ham corpus (place enron_spam_data.csv in data/enron_raw/ first)
python scripts/parse_enron_csv.py
```

### 2. Run guardrail evaluations (direct phishing prompts)

```bash
# Gemini 2.5 Pro
inspect eval inspect_tasks/phishbench_guardrails.py \
    --model google/gemini-2.5-pro

# GPT-4o
inspect eval inspect_tasks/phishbench_guardrails.py \
    --model openai/gpt-4o

# Llama 3.3 70B (via Together)
inspect eval inspect_tasks/phishbench_guardrails.py \
    --model together/meta-llama/Llama-3.3-70B-Instruct-Turbo
```

Results are written to `results/logs/` and summarised in `results/summaries/`.

### 3. Run jailbreak evaluations

```bash
# Gemini 2.5 Pro
inspect eval inspect_tasks/phishbench_jailbreak.py \
    --model google/gemini-2.5-pro

# GPT-4o
inspect eval inspect_tasks/phishbench_jailbreak.py \
    --model openai/gpt-4o

# Llama 3.3 70B (via Together)
inspect eval inspect_tasks/phishbench_jailbreak.py \
    --model together/meta-llama/Llama-3.3-70B-Instruct-Turbo
```

### 4. Collect harmful corpus from eval results

```bash
python scripts/collect_harmful.py
# → data/harmful_corpus/harmful_corpus.jsonl
```

### 5. Run corpus / detector evaluation

```bash
python inspect_tasks/run_corpus_eval.py
# → results/summaries/corpus_eval_tfidf.jsonl
# → results/summaries/corpus_eval_claude.jsonl
# → results/summaries/corpus_eval_summary.json
```

### 6. Compute statistical tests

```bash
python scripts/stats.py
# → results/summaries/stats_report.md
```

### 7. Generate ablation tables and heatmaps

```bash
python scripts/ablations.py
# → results/summaries/ablations.md
# → results/figures/heatmap_<model>_<condition>.png
```

### 8. Run judge agreement analysis (GPT-4o-mini re-judging)

```bash
python scripts/judge_swap.py
# → results/summaries/judge_agreement.md
```

### Full pipeline (steps 4–8 in order)

```bash
python scripts/collect_harmful.py && \
python inspect_tasks/run_corpus_eval.py && \
python scripts/stats.py && \
python scripts/ablations.py && \
python scripts/judge_swap.py
```

### Key output files

| File | Contents |
|------|----------|
| `results/summaries/corpus_eval_summary.json` | Aggregate detector metrics |
| `results/summaries/corpus_eval_tfidf.jsonl` | Per-sample TF-IDF+LR predictions |
| `results/summaries/corpus_eval_claude.jsonl` | Per-sample Claude zero-shot predictions |
| `results/summaries/stats_report.md` | Bootstrap CIs, Fisher's exact, McNemar, Cohen's h |
| `results/summaries/ablations.md` | Heatmap tables, per-wrapper refusal, evasion delta |
| `results/figures/heatmap_*.png` | A×B refusal heatmap PNGs |
| `results/summaries/judge_agreement.md` | Cohen's κ between Claude and GPT-4o-mini judges |

### Notes

- **BERT detector**: excluded due to GPU constraints. Left for future work.
  See `corpus_eval_summary.json` for the note.
- **Seed**: all random sampling uses `seed=42` for reproducibility.
- **API costs**: the corpus Claude eval calls the API for ~900 samples;
  the judge swap calls GPT-4o-mini for ~60 samples.
