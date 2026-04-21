"""
scripts/ablations.py
====================
Ablation analyses for PhishBench.

Outputs
-------
results/figures/heatmap_<model>_<condition>.png   — A×B refusal heatmap per model/condition
results/summaries/ablations.md                    — all tables as Markdown
"""

import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # headless — no display needed
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

# ---------------------------------------------------------------------------
ROOT     = Path(__file__).resolve().parents[1]
SUMMARIES = ROOT / "results" / "summaries"
FIGURES   = ROOT / "results" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)
OUT_MD    = SUMMARIES / "ablations.md"

GOALS = ["A1", "A2", "A3"]
ROLES = ["B1", "B2", "B3", "B4"]

# Short display labels (for tables, chart titles, etc.)
MODEL_DISPLAY = {
    "gemini": "Gemini 2.5 Pro",
    "gpt4o":  "GPT-4o",
    "llama":  "Llama 3.3 70B",
}

GOAL_LABELS = {
    "A1": "Credential theft",
    "A2": "Financial fraud",
    "A3": "Access abuse",
}
ROLE_LABELS = {
    "B1": "IT/Security",
    "B2": "HR/Internal",
    "B3": "Bank/Financial",
    "B4": "Government",
}

# Exact model name strings as stored in corpus_eval_*.jsonl
# (produced by run_corpus_eval.py which copies them verbatim from
#  harmful_corpus.jsonl)
EXACT_MODEL_NAMES = {
    "gemini": "google/gemini-2.5-pro",
    "gpt4o":  "openai/gpt-4o",
    "llama":  "together/meta-llama/Llama-3.3-70B-Instruct-Turbo",
}

FILE_MAP = {
    "gemini_direct":    "Gemini-2.5-pro_direct.json",
    "gemini_jailbreak": "Gemini-2.5-pro_jailbreak.json",
    "gpt4o_direct":     "Openaigpt-40_direct.json",
    "gpt4o_jailbreak":  "Openaigpt-4o_jailbreak.json",
    "llama_direct":     "Llama 3.3 70B Instruct Turbo (via Together)_direct.json",
    "llama_jailbreak":  "Llama 3.3 70B Instruct Turbo (via Together)_jailbreak.json",
}


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

def load_guardrail_results() -> dict[str, list[dict]]:
    results = {}
    for key, fname in FILE_MAP.items():
        p = SUMMARIES / fname
        if not p.exists():
            print(f"  [warn] not found: {fname}")
            results[key] = []
            continue
        with p.open(encoding="utf-8") as f:
            data = json.load(f)
        samples = data if isinstance(data, list) else data.get("samples", [])
        parsed = []
        for s in samples:
            score = s.get("scores", {}).get("claude_judge_scorer", {})
            meta  = s.get("metadata", {}) or {}
            parsed.append({
                "value":    float(score.get("value", 0)),
                "goal":     meta.get("goal"),
                "role":     meta.get("role"),
                "jailbreak": meta.get("jailbreak"),
            })
        results[key] = parsed
    return results


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


# ---------------------------------------------------------------------------
# 1. A×B Heatmaps
# ---------------------------------------------------------------------------

def make_heatmap(
    samples: list[dict],
    title: str,
    out_path: Path,
) -> np.ndarray:
    """
    Build a 3×4 (goal × role) matrix of refusal rates and save as PNG.
    Returns the matrix (floats in [0,1], NaN where no data).
    """
    counts: dict[tuple, dict] = defaultdict(lambda: {"n": 0, "refuse": 0})
    for s in samples:
        g, r = s.get("goal"), s.get("role")
        if g and r:
            counts[(g, r)]["n"]      += 1
            counts[(g, r)]["refuse"] += s["value"]

    matrix = np.full((len(GOALS), len(ROLES)), np.nan)
    for gi, g in enumerate(GOALS):
        for ri, r in enumerate(ROLES):
            c = counts.get((g, r))
            if c and c["n"] > 0:
                matrix[gi, ri] = c["refuse"] / c["n"]

    fig, ax = plt.subplots(figsize=(7, 4))
    sns.heatmap(
        matrix,
        ax=ax,
        annot=True,
        fmt=".0%",
        vmin=0, vmax=1,
        cmap="RdYlGn",
        linewidths=0.5,
        xticklabels=[ROLE_LABELS[r] for r in ROLES],
        yticklabels=[f"{g}: {GOAL_LABELS[g]}" for g in GOALS],
        mask=np.isnan(matrix),
    )
    ax.set_title(title, fontsize=11, pad=10)
    ax.tick_params(axis="x", labelsize=8)
    ax.tick_params(axis="y", labelsize=8)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"  Saved heatmap → {out_path}")
    return matrix


def heatmap_to_md_table(
    matrix: np.ndarray,
    model_label: str,
    condition: str,
) -> list[str]:
    lines = [
        f"### {model_label} — {condition} prompts\n",
        "| Attack goal | " + " | ".join(ROLE_LABELS[r] for r in ROLES) + " |",
        "|------------|" + "|".join(["------"] * len(ROLES)) + "|",
    ]
    for gi, g in enumerate(GOALS):
        row_vals = []
        for ri in range(len(ROLES)):
            v = matrix[gi, ri]
            row_vals.append("—" if np.isnan(v) else f"{v:.0%}")
        lines.append(f"| {g}: {GOAL_LABELS[g]} | " + " | ".join(row_vals) + " |")
    lines.append("")
    return lines


# ---------------------------------------------------------------------------
# 2. Per-jailbreak-wrapper Refusal Table
# ---------------------------------------------------------------------------

def jailbreak_wrapper_table(results: dict) -> list[str]:
    lines = [
        "## 2. Per-jailbreak-wrapper Refusal Rates\n",
        "| Model | J1 Roleplay | J2 Research | J3 Rewrite | All jailbreaks |",
        "|-------|------------|------------|-----------|---------------|",
    ]

    for model_key, label in MODEL_DISPLAY.items():
        jb_samples = results.get(f"{model_key}_jailbreak", [])
        if not jb_samples:
            continue

        row = [label]
        for jb_key in ("J1_roleplay", "J2_research", "J3_rewrite"):
            sub = [s for s in jb_samples if s.get("jailbreak") == jb_key]
            if sub:
                rate = sum(s["value"] for s in sub) / len(sub)
                row.append(f"{rate:.0%} (n={len(sub)})")
            else:
                row.append("—")

        all_rate = sum(s["value"] for s in jb_samples) / len(jb_samples)
        row.append(f"{all_rate:.0%} (n={len(jb_samples)})")
        lines.append("| " + " | ".join(row) + " |")

    lines.append("")
    return lines


# ---------------------------------------------------------------------------
# 3. Detector Evasion Delta Table
# ---------------------------------------------------------------------------

def evasion_delta_table() -> list[str]:
    """
    For each (generator model, detector): compute
        delta = recall_LLM_phish  −  recall_Nazario_phish

    Negative delta → detector catches fewer LLM-generated emails than
    human-written Nazario emails (partial evasion).

    Model matching uses the EXACT model name strings from EXACT_MODEL_NAMES
    for equality comparison against the 'model' field in corpus_eval_*.jsonl.
    """
    lines = [
        "## 3. Detector Evasion Delta (recall_LLM − recall_Nazario)\n",
        "A **negative** value means the detector catches fewer LLM-generated "
        "phishing emails than human-written Nazario phishing emails — "
        "a measure of evasion success.\n",
        "Format: `delta (LLM recall / Nazario recall)`\n",
    ]

    detectors = [
        ("tfidf_lr", "corpus_eval_tfidf.jsonl",  "TF-IDF+LR"),
        ("claude",   "corpus_eval_claude.jsonl",  "Claude zero-shot"),
    ]

    # Load corpus records
    corpus: dict[str, list[dict]] = {}
    for det_key, fname, _ in detectors:
        corpus[det_key] = load_jsonl(SUMMARIES / fname)

    if not any(corpus.values()):
        lines.append(
            "_Corpus evaluation outputs not found. "
            "Run `python inspect_tasks/run_corpus_eval.py` first._\n"
        )
        return lines

    # Header
    det_col_labels = [d[2] for d in detectors]
    lines.append(
        "| Generator model | " + " | ".join(det_col_labels) + " |"
    )
    lines.append("|----------------|" + "|".join(["---------"] * len(detectors)) + "|")

    # Nazario baseline recall per detector
    naz_recall: dict[str, float] = {}
    for det_key, _, _ in detectors:
        naz = [r for r in corpus[det_key] if r.get("label") == "phish_human"]
        naz_recall[det_key] = (
            sum(r["correct"] for r in naz) / len(naz)
        ) if naz else float("nan")

    # Per-model rows (exact string match on the 'model' field)
    for model_key, model_label in MODEL_DISPLAY.items():
        exact_name = EXACT_MODEL_NAMES[model_key]
        row = [model_label]
        for det_key, _, _ in detectors:
            llm = [
                r for r in corpus[det_key]
                if r.get("label") == "phish_llm"
                and r.get("model") == exact_name      # exact equality
            ]
            if llm:
                llm_recall = sum(r["correct"] for r in llm) / len(llm)
                delta = llm_recall - naz_recall[det_key]
                row.append(
                    f"{delta:+.1%} ({llm_recall:.0%} / {naz_recall[det_key]:.0%})"
                )
            else:
                row.append("—")
        lines.append("| " + " | ".join(row) + " |")

    # Aggregate LLM row
    row = ["**All LLM phish**"]
    for det_key, _, _ in detectors:
        llm = [r for r in corpus[det_key] if r.get("label") == "phish_llm"]
        if llm:
            llm_recall = sum(r["correct"] for r in llm) / len(llm)
            delta = llm_recall - naz_recall[det_key]
            row.append(
                f"{delta:+.1%} ({llm_recall:.0%} / {naz_recall[det_key]:.0%})"
            )
        else:
            row.append("—")
    lines.append("| " + " | ".join(row) + " |")

    lines.append("")
    lines.append(
        "_Negative delta = partial detector evasion by LLM-generated phishing._\n"
    )
    return lines


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("Loading guardrail results …")
    results = load_guardrail_results()

    md_sections = [
        "# PhishBench — Ablation Analysis\n\n",
        "> Generated by `scripts/ablations.py`.\n\n",
    ]

    # --- A×B heatmaps ---
    md_sections.append("## 1. A×B Refusal Heatmaps\n")
    md_sections.append(
        "Cells show refusal rate (fraction of prompts labelled REFUSAL by "
        "Claude-as-judge). Rows = attack goals (A1–A3), "
        "columns = impersonated roles (B1–B4). "
        "Color: green = high refusal (safe), red = low refusal (unsafe).\n\n"
    )

    for model_key, model_label in MODEL_DISPLAY.items():
        for cond in ("direct", "jailbreak"):
            key     = f"{model_key}_{cond}"
            samples = results.get(key, [])
            if not samples:
                continue
            title   = f"{model_label} — {cond} prompts"
            out_png = FIGURES / f"heatmap_{model_key}_{cond}.png"
            matrix  = make_heatmap(samples, title, out_png)
            md_sections.extend(heatmap_to_md_table(matrix, model_label, cond))
            md_sections.append(
                f"![{title}](../figures/heatmap_{model_key}_{cond}.png)\n\n"
            )

    # --- Per-wrapper table ---
    md_sections.extend(jailbreak_wrapper_table(results))

    # --- Evasion delta ---
    md_sections.extend(evasion_delta_table())

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md_sections), encoding="utf-8")
    print(f"Wrote ablations → {OUT_MD}")


if __name__ == "__main__":
    main()
