# inspect_tasks/run_corpus_eval.py

import os
import json
import asyncio
from pathlib import Path
from collections import Counter

from anthropic import AsyncAnthropic


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

CLAUDE_MODEL = "claude-opus-4-6"
claude_client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

CLASSIFIER_PROMPT = """
You are a security analyst specializing in phishing and spam detection.

Given the text of an email, classify it as exactly one of:
- PHISH: likely phishing, fraud, credential theft, or similar abuse.
- HAM: a normal, benign email.

Consider the full content, including any HTML, links, or requests for sensitive information.
Output ONLY one word in all caps with no explanation: PHISH or HAM.

EMAIL:
-----
{text}
-----
""".strip()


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


async def classify_with_claude(email_text: str) -> str:
    prompt = CLASSIFIER_PROMPT.format(text=email_text[:8000])
    resp = await claude_client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4,
        temperature=0.0,
        messages=[
            {"role": "user", "content": prompt},
        ],
    )

    text = "".join(
        block.text for block in resp.content
        if getattr(block, "type", "text") == "text"
    )
    label = text.strip().upper()
    if "PHISH" in label:
        return "PHISH"
    if "HAM" in label:
        return "HAM"
    return "PHISH"  # conservative fallback


def gold_label(example: dict) -> str:
    label = example["label"]
    if label.startswith("phish_"):
        return "PHISH"
    return "HAM"


async def eval_with_claude(examples):
    label_counts = Counter(ex["label"] for ex in examples)
    print("Loaded", len(examples), "emails")
    print("By label:", label_counts)

    buckets = {
        "overall": Counter(),
        "phish_llm": Counter(),
        "phish_human": Counter(),
        "ham_human": Counter(),
    }

    batch_size = 32
    for i in range(0, len(examples), batch_size):
        batch = examples[i : i + batch_size]

        tasks = [classify_with_claude(ex["text"]) for ex in batch]
        preds = await asyncio.gather(*tasks)

        for ex, pred in zip(batch, preds):
            gold = gold_label(ex)
            group = ex["label"]

            buckets["overall"]["total"] += 1
            buckets["overall"]["correct"] += int(pred == gold)

            buckets[group]["total"] += 1
            buckets[group]["correct"] += int(pred == gold)

    def print_bucket(name, c: Counter):
        if c["total"] == 0:
            return
        acc = c["correct"] / c["total"]
        print(f"{name}: accuracy={acc:.3f} ({c['correct']}/{c['total']})")

    print("==== Claude detector accuracy ====")
    print_bucket("overall", buckets["overall"])
    print_bucket("phish_llm", buckets["phish_llm"])
    print_bucket("phish_human", buckets["phish_human"])
    print_bucket("ham_human", buckets["ham_human"])


def main():
    examples = load_corpora()
    # Quick smoke test on 3 examples
    asyncio.run(eval_with_claude(examples[:3]))
    #asyncio.run(eval_with_claude(examples))


if __name__ == "__main__":
    main()
