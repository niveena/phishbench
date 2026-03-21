import csv
import json
import sys
from pathlib import Path

# Allow very large fields (long email bodies)
csv.field_size_limit(sys.maxsize)

RAW_CSV = Path("data/enron_raw/enron_spam_data.csv")
OUT_PATH = Path("data/enron/enron_ham.jsonl")


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    count = 0

    with RAW_CSV.open(encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        print("Columns found:", reader.fieldnames)

        with OUT_PATH.open("w", encoding="utf-8") as out_f:
            for row in reader:
                # only keep ham (non-spam) emails
                if row.get("Spam/Ham", "").strip().lower() != "ham":
                    continue
                subject = (row.get("Subject") or "").strip()
                body = (row.get("Message") or "").strip()
                if not body:
                    continue
                rec = {
                    "label": "ham_human",
                    "source": "enron",
                    "subject": subject,
                    "body": body,
                }
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count += 1

    print(f"Wrote {count} Enron ham emails to {OUT_PATH}")

if __name__ == "__main__":
    main()
