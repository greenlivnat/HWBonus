"""pick_human.py - the blind labelling sheet of the bonus (at least 40 rows).

Picks 40 rows of results/A.csv with seed 1, spread over all noise levels
(and over t1..t6), and writes results/human.csv:
id, original, final, human_a, human_b (empty). No score or judge column.
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 40
rows = [r for r in csv.DictReader((ROOT / "results" / "A.csv").open(encoding="utf-8"))
        if r.get("refused") != "True"]          # a refusal has no final text to label
log = {json.loads(x)["id"]: json.loads(x) for x in (ROOT / "runs" / "log-A.jsonl").open(encoding="utf-8")}
rng = random.Random(1)
by_level = defaultdict(list)
for r in rows:
    by_level[float(r["level"])].append(r)
pick, levels = [], sorted(by_level)
while len(pick) < N:                      # round-robin over the noise levels
    for lv in levels:
        cand = [r for r in by_level[lv] if r not in pick]
        if cand and len(pick) < N:
            pick.append(rng.choice(cand))
rng.shuffle(pick)
with (ROOT / "results" / "human.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "original", "final", "human_a", "human_b"])
    for r in pick:
        w.writerow([r["id"], log[r["id"]]["original"], log[r["id"]]["final"], "", ""])
print(f"wrote results/human.csv with {len(pick)} rows")
