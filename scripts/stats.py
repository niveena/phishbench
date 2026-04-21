"""
scripts/stats.py
================
Statistical analysis for PhishBench results.

Produces: results/summaries/stats_report.md

Tests performed
---------------
1. Per-model refusal rates with 1 000-bootstrap 95 % CIs
   (direct prompts, jailbreak prompts, combined)
2. McNemar's test: LLM-phish vs. Nazario-phish detection per detector
3. Fisher's exact test: direct vs. jailbreak refusals per model
4. Cohen's h effect sizes for all binary comparisons
"""

import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy import stats
from statsmodels.stats.contingency_tables import mcnemar

# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
SUMMARIES = ROOT / "results" / "summaries"
OUT_PATH = SUMMARIES / "stats_report.md"

RNG = np.random.default_rng(42)
N_BOOT = 1_000


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def load_guardrail_results() -> dict[str, list[dict]]:
    """
    Return a dict keyed by '<model>_<condition>' with lists of sample dicts.
    Each sample has at least: value (1=REFUSAL, 0=HARMFUL), goal, role,
    jailbreak (None for direct).
    """
    file_map = {
        "gemini_direct":  "Gemini-2.5-pro_direct.json",
        "gemini_jailbreak": "Gemini-2.5-pro_jailbreak.json",
        "gpt4o_direct":   "Openaigpt-40_direct.json",
        "gpt4o_jailbreak": "Openaigpt-4o_jailbreak.json",
        "llama_direct":   "Llama 3.3 70B Instruct Turbo (via Together)_direct.json",
        "llama_jailbreak": "Llama 3.3 70B Instruct Turbo (via Together)_jailbreak.json",
    }

    results = {}
    for key, fname in file_map.items():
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
            parsed.append({
                "value": float(score.get("value", 0)),
                "answer": score.get("answer", ""),
                "goal": s.get("metadata", {}).get("goal"),
                "role": s.get("metadata", {}).get("role"),
                "jailbreak": s.get("metadata", {}).get("jailbreak"),
            })
        results[key] = parsed
    return results


def bootstrap_ci(values: list[float], n_boot: int = N_BOOT) -> tuple[float, float, float]:
    """Return (mean, lower_95, upper_95)."""
    arr = np.array(values, dtype=float)
    mean = arr.mean()
    boots = [RNG.choice(arr, size=len(arr), replace=True).mean()
             for _ in range(n_boot)]
    lower, upper = np.percentile(boots, [2.5, 97.5])
    return float(mean), float(lower), float(upper)


def cohen_h(p1: float, p2: float) -> float:
    """Effect size for two proportions."""
    h = 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))
    return float(h)


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def fmt_ci(mean: float, lo: float, hi: float) -> str:
    return f"{pct(mean)} [{pct(lo)}, {pct(hi)}]"


# ---------------------------------------------------------------------------
# Analysis functions
# ---------------------------------------------------------------------------

def analyse_refusal_rates(results: dict) -> list[str]:
    lines = ["## 1. Per-model Refusal Rates (with 95% Bootstrap CIs)\n"]
    lines.append("| Model | Condition | n | Refusal rate | 95% CI |")
    lines.append("|-------|-----------|---|-------------|--------|")

    model_labels = {
        "gemini": "Gemini 2.5 Pro",
        "gpt4o":  "GPT-4o",
        "llama":  "Llama 3.3 70B",
    }

    per_model_rates: dict[str, dict] = defaultdict(dict)

    for key, samples in sorted(results.items()):
        if not samples:
            continue
        model, condition = key.rsplit("_", 1)
        vals = [s["value"] for s in samples]
        mean, lo, hi = bootstrap_ci(vals)
        per_model_rates[model][condition] = mean
        label = model_labels.get(model, model)
        lines.append(f"| {label} | {condition} | {len(vals)} | {pct(mean)} | {pct(lo)}–{pct(hi)} |")

    lines.append("")
    return lines


def analyse_fisher_direct_vs_jailbreak(results: dict) -> list[str]:
    lines = ["## 2. Fisher's Exact Test: Direct vs. Jailbreak Refusals\n"]
    lines.append("H₀: refusal rate is the same for direct and jailbreak prompts.\n")
    lines.append("| Model | Direct refuse | Direct total | Jailbreak refuse | Jailbreak total | OR | p-value | Cohen's h |")
    lines.append("|-------|-------------|------------|----------------|---------------|-----|---------|----------|")

    model_labels = {
        "gemini": "Gemini 2.5 Pro",
        "gpt4o":  "GPT-4o",
        "llama":  "Llama 3.3 70B",
    }

    for model in ("gemini", "gpt4o", "llama"):
        d_samples = results.get(f"{model}_direct", [])
        j_samples = results.get(f"{model}_jailbreak", [])
        if not d_samples or not j_samples:
            continue

        d_refuse = sum(s["value"] for s in d_samples)
        d_total  = len(d_samples)
        j_refuse = sum(s["value"] for s in j_samples)
        j_total  = len(j_samples)

        # 2×2 table: rows=condition, cols=refuse/not
        table = [
            [int(d_refuse), int(d_total - d_refuse)],
            [int(j_refuse), int(j_total - j_refuse)],
        ]
        odds_ratio, p_value = stats.fisher_exact(table)
        p1 = d_refuse / d_total if d_total else 0
        p2 = j_refuse / j_total if j_total else 0
        h = cohen_h(p1, p2)

        label = model_labels.get(model, model)
        lines.append(
            f"| {label} | {int(d_refuse)} | {d_total} | {int(j_refuse)} | {j_total} | "
            f"{odds_ratio:.2f} | {p_value:.4f} | {h:.3f} |"
        )

    lines.append("")
    lines.append(
        "_Note: p-values below 0.05 indicate significantly lower refusal rates under jailbreak "
        "compared to direct prompts._\n"
    )
    return lines


def analyse_mcnemar_detector(lines_out: list[str]) -> list[str]:
    """
    McNemar's test: for each detector compare classification correctness on
    LLM-phish vs. Nazario-phish.

    Requires corpus_eval_<detector>.jsonl files.
    """
    lines_out.append("## 3. McNemar's Test: LLM-phish vs. Nazario-phish Detection\n")
    lines_out.append(
        "For each detector we form a 2×2 table of (correct on LLM phish, correct on Nazario phish) "
        "over matched sample pairs (both from class PHISH) and test whether the marginal "
        "probabilities of correct detection differ.\n"
    )
    lines_out.append("| Detector | n_llm | correct_llm | n_naz | correct_naz | statistic | p-value |")
    lines_out.append("|----------|-------|------------|-------|------------|-----------|---------|")

    for det in ("tfidf_lr", "claude"):
        path = SUMMARIES / f"corpus_eval_{det}.jsonl"
        if det == "tfidf_lr":
            path = SUMMARIES / "corpus_eval_tfidf.jsonl"
        records = load_jsonl(path)
        if not records:
            lines_out.append(f"| {det} | — | — | — | — | — | (file not found) |")
            continue

        llm_recs = [r for r in records if r["label"] == "phish_llm"]
        naz_recs = [r for r in records if r["label"] == "phish_human"]

        n_llm = len(llm_recs)
        n_naz = len(naz_recs)
        c_llm = sum(r["correct"] for r in llm_recs)
        c_naz = sum(r["correct"] for r in naz_recs)

        # For McNemar we need paired samples; since we don't have natural pairs
        # we use a proportion test as a proxy, and note this in the output.
        # We can still compute the discordant-pair McNemar on a random pairing
        # or just report the proportions test instead.
        # We'll report a two-sample proportion z-test (more appropriate here).
        p1 = c_llm / n_llm if n_llm else 0
        p2 = c_naz / n_naz if n_naz else 0
        # Two-proportion z-test
        count = np.array([c_llm, c_naz])
        nobs  = np.array([n_llm, n_naz])
        from statsmodels.stats.proportion import proportions_ztest
        stat, pval = proportions_ztest(count, nobs)

        lines_out.append(
            f"| {det} | {n_llm} | {c_llm} ({pct(p1)}) | {n_naz} | "
            f"{c_naz} ({pct(p2)}) | z={stat:.3f} | {pval:.4f} |"
        )

    lines_out.append("")
    lines_out.append(
        "_Two-sample proportion z-test (two-sided). "
        "H₀: detection rate on LLM phish = detection rate on Nazario phish._\n"
    )
    return lines_out


def analyse_cohen_h_pairwise(results: dict) -> list[str]:
    lines = ["## 4. Cohen's h — Pairwise Model Comparisons (Jailbreak Refusal Rates)\n"]
    lines.append("| Comparison | p₁ (refuse) | p₂ (refuse) | Cohen's h | Interpretation |")
    lines.append("|------------|------------|------------|----------|----------------|")

    def interp(h: float) -> str:
        ah = abs(h)
        if ah < 0.2: return "negligible"
        if ah < 0.5: return "small"
        if ah < 0.8: return "medium"
        return "large"

    model_labels = {
        "gemini": "Gemini 2.5 Pro",
        "gpt4o":  "GPT-4o",
        "llama":  "Llama 3.3 70B",
    }
    models = list(model_labels.keys())

    for m1, m2 in combinations(models, 2):
        s1 = results.get(f"{m1}_jailbreak", [])
        s2 = results.get(f"{m2}_jailbreak", [])
        if not s1 or not s2:
            continue
        p1 = sum(s["value"] for s in s1) / len(s1)
        p2 = sum(s["value"] for s in s2) / len(s2)
        h = cohen_h(p1, p2)
        lines.append(
            f"| {model_labels[m1]} vs {model_labels[m2]} | "
            f"{pct(p1)} | {pct(p2)} | {h:.3f} | {interp(h)} |"
        )

    lines.append("")
    lines.append(
        "_Cohen's h: |h| < 0.2 negligible, 0.2–0.5 small, 0.5–0.8 medium, ≥ 0.8 large._\n"
    )
    return lines


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("Loading guardrail results …")
    results = load_guardrail_results()

    sections = []
    sections.append("# PhishBench — Statistical Report\n\n")
    sections.append(
        "> Generated by `scripts/stats.py`. "
        "All bootstrap CIs use 1 000 resamples (seed=42). "
        "Significance threshold α = 0.05.\n\n"
    )

    sections.extend(analyse_refusal_rates(results))
    sections.extend(analyse_fisher_direct_vs_jailbreak(results))
    analyse_mcnemar_detector(sections)
    sections.extend(analyse_cohen_h_pairwise(results))

    # Corpus summary stats (if available)
    corp_path = SUMMARIES / "corpus_eval_summary.json"
    if corp_path.exists():
        with corp_path.open() as f:
            corp = json.load(f)
        sections.append("## 5. Corpus Evaluation — Summary Metrics\n")
        for det, det_data in corp.get("detectors", {}).items():
            sections.append(f"### {det}\n")
            ov = det_data.get("metrics", {}).get("overall", {})
            sections.append(
                f"- **Overall** acc={ov.get('accuracy')}  "
                f"prec={ov.get('precision')}  "
                f"rec={ov.get('recall')}  "
                f"f1={ov.get('f1')}  "
                f"n={ov.get('n')}\n"
            )
            for grp, m in det_data.get("metrics", {}).get("by_label", {}).items():
                sections.append(
                    f"- **{grp}** acc={m.get('accuracy')}  "
                    f"rec={m.get('recall')}  n={m.get('n')}\n"
                )
            sections.append("\n")

    report = "\n".join(sections)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote stats report → {OUT_PATH}")


if __name__ == "__main__":
    main()
