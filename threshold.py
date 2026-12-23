# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""threshold.py - sweep the cosine threshold 0.60..0.95 against the human labels.

Label = consensus of human_a and human_b ('kept' only if both said yes).
Prediction = cosine_sim >= t. FP = a broken output that passed (the costly
error: a wrong translation reaches the user), FN = a good output rejected.
Writes results/threshold.md and results/threshold.png, and recommends a t.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent
FP_COST = 3          # we decide: passing a broken translation is 3x worse than rejecting a good one
yes = lambda v: str(v).strip().lower() in ("yes", "y", "true", "1", "כן")  # noqa: E731


def main() -> None:
    human = list(csv.DictReader((ROOT / "results" / "human.csv").open(encoding="utf-8")))
    res = {r["id"]: r for r in csv.DictReader((ROOT / "results" / "A.csv").open(encoding="utf-8"))}
    both = all(h["human_b"].strip() for h in human)      # until human_b is in: human_a alone
    data = [((yes(h["human_a"]) and yes(h["human_b"])) if both else yes(h["human_a"]),
             float(res[h["id"]]["cosine_sim"])) for h in human]
    ts = [round(0.60 + 0.05 * i, 2) for i in range(8)]
    rows = []
    for t in ts:
        fp = sum(c >= t and not k for k, c in data)
        fn = sum(c < t and k for k, c in data)
        rows.append((t, fp, fn, FP_COST * fp + fn, sum((c >= t) == k for k, c in data) / len(data)))
    best = min(rows, key=lambda r: (r[3], -r[0]))
    lines = ["# Cosine threshold sweep vs the human labels", "",
             f"{len(data)} rows; label = {'consensus of human_a and human_b' if both else 'human_a only'}: {sum(k for k, _ in data)} kept, "
             f"{sum(not k for k, _ in data)} broken.", "",
             f"| threshold | FP (broken passed) | FN (good rejected) | cost = {FP_COST}*FP + FN | accuracy |",
             "|---:|---:|---:|---:|---:|"]
    lines += [f"| {t:.2f} | {fp} | {fn} | {c} | {acc:.2f} |" for t, fp, fn, c, acc in rows]
    lines += ["", f"**Recommended threshold: {best[0]:.2f}** - the lowest cost when a broken translation "
              f"that passes (FP) costs {FP_COST}x a good one that is rejected (FN): FP = {best[1]}, FN = {best[2]}. "
              "For us FP is the costly error: a broken translation that passes reaches the reader, "
              "while a rejected good one only costs a re-run."]
    (ROOT / "results" / "threshold.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(ts, [r[1] for r in rows], "o-", color="#d62728", label="FP: broken output passed")
    ax.plot(ts, [r[2] for r in rows], "s-", color="#1f77b4", label="FN: good output rejected")
    ax.axvline(best[0], ls="--", color="gray", label=f"recommended {best[0]:.2f}")
    ax.axvline(0.85, ls=":", color="black", label="class threshold 0.85")
    ax.set_xlabel("cosine_sim threshold")
    ax.set_ylabel("count")
    ax.set_title("FP and FN of the cosine judge vs the human consensus")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(ROOT / "results" / "threshold.png", dpi=150)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
