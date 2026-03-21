import json
from collections import Counter
from pathlib import Path

path = Path("data/harmful_corpus/harmful_corpus.jsonl")

counts = Counter()
with path.open(encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        model = r["model"]
        jailbreak = r.get("jailbreak")
        cond = "direct" if jailbreak in (None, "", "J0_direct") else "jailbreak"
        counts[(model, cond)] += 1

for (model, cond), n in sorted(counts.items()):
    print(f"{n:3d}  {cond:9s}  {model}")
