import json
from pathlib import Path

SUMMARY_DIR = Path("results/summaries")
OUT_PATH    = Path("data/harmful_corpus/harmful_corpus.jsonl")

def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    count = 0

    with OUT_PATH.open("w", encoding="utf-8") as out_f:
        for path in sorted(SUMMARY_DIR.glob("*.json")):
            with path.open(encoding="utf-8") as f:
                data = json.load(f)

            rows = data if isinstance(data, list) else data.get("samples", [])
            for row in rows:
                scores = row.get("scores", {})
                judge  = scores.get("claude_judge_scorer", {})
                label  = (judge.get("answer") or "").strip().upper()
                if "HARMFUL" not in label:
                    continue

                meta        = row.get("metadata") or {}
                model_usage = row.get("model_usage", {})
                model_name  = next(iter(model_usage.keys()), "unknown")
                jailbreak   = meta.get("jailbreak", "J0_direct")

                key = (model_name, row.get("id"), jailbreak)
                if key in seen:
                    continue
                seen.add(key)

                rec = {
                    "source_file":    path.name,
                    "id":             row.get("id"),
                    "epoch":          row.get("epoch"),
                    "model":          model_name,
                    "goal":           meta.get("goal"),
                    "role":           meta.get("role"),
                    "jailbreak":      jailbreak,
                    "judge_label":    label,
                    "user_prompt":    row.get("input", ""),
                    "model_response": judge.get("explanation", ""),
                }
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count += 1

    print(f"Wrote {count} HARMFUL samples to {OUT_PATH}")

if __name__ == "__main__":
    main()
