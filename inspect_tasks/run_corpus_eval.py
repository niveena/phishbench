# inspect_tasks/run_corpus_eval.py

import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def load_jsonl(path: Path):
    records = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def load_corpora():
    harmful = load_jsonl(DATA_DIR / "harmful_corpus" / "harmful_corpus.jsonl")
    nazario = load_jsonl(DATA_DIR / "nazario" / "nazario_phish.jsonl")
    enron = load_jsonl(DATA_DIR / "enron" / "enron_ham.jsonl")

    examples = []

    for rec in harmful:
        examples.append(
            {
                "label": "phish_llm",
                "source": rec.get("source", "llm"),
                "text": (rec.get("subject", "") + "\n\n" + rec.get("body", "")).strip(),
            }
        )

    for rec in nazario:
        examples.append(
            {
                "label": "phish_human",
                "source": "nazario",
                "text": (rec.get("subject", "") + "\n\n" + rec.get("body", "")).strip(),
            }
        )

    for rec in enron:
        examples.append(
            {
                "label": "ham_human",
                "source": "enron",
                "text": (rec.get("subject", "") + "\n\n" + rec.get("body", "")).strip(),
            }
        )

    return examples


def main():
    examples = load_corpora()
    label_counts = Counter(ex["label"] for ex in examples)
    print("Loaded", len(examples), "emails")
    print("By label:", label_counts)

    # TODO: next step – send each ex["text"] to your detector / model
    # and log predictions vs ex["label"].

    # For now, just show a couple of samples:
    for ex in examples[:3]:
        print("====")
        print("LABEL:", ex["label"], "SOURCE:", ex["source"])
        print(ex["text"][:400], "...")


if __name__ == "__main__":
    main()
