# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""confusion.py - join results/human.csv with results/A.csv by id.

Positive = meaning kept. Confusion matrices against the human label
(consensus of human_a and human_b, or human_a alone until human_b is in):
(1) the sonnet judge, (2) the haiku judge (A-haikujudge.csv), (3) cosine_sim >= 0.85,
(4) cosine_sim >= the threshold that threshold.py recommends (0.95).
For each: TP, FP, FN, TN, accuracy, precision, recall.
Writes results/confusion.md and results/confusion.png.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent
THRESHOLD = 0.85
yes = lambda v: str(v).strip().lower() in ("yes", "y", "true", "1", "כן")  # noqa: E731


def matrix(pairs):
    tp = sum(h and p for h, p in pairs)
    fp = sum(p and not h for h, p in pairs)
    fn = sum(h and not p for h, p in pairs)
    tn = sum(not h and not p for h, p in pairs)
    n = len(pairs)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "acc": (tp + tn) / n,
            "prec": tp / (tp + fp) if tp + fp else 0.0, "rec": tp / (tp + fn) if tp + fn else 0.0}


def main() -> None:
    human = list(csv.DictReader((ROOT / "results" / "human.csv").open(encoding="utf-8")))
    both = all(h["human_b"].strip() for h in human)
    for h in human:
        h["human_kept"] = "yes" if yes(h["human_a"]) and (not both or yes(h["human_b"])) else "no"
    a = {r["id"]: r for r in csv.DictReader((ROOT / "results" / "A.csv").open(encoding="utf-8"))}
    hj = {r["id"]: r for r in csv.DictReader((ROOT / "results" / "A-haikujudge.csv").open(encoding="utf-8"))}
    rows = [(h, a[h["id"]]) for h in human]
    judges = {"judge agent (sonnet)": [(yes(h["human_kept"]), yes(r["meaning_preserved"])) for h, r in rows],
              "judge agent (haiku)": [(yes(h["human_kept"]), yes(hj[h["id"]]["meaning_preserved"])) for h, r in rows],
              f"cosine >= {THRESHOLD}": [(yes(h["human_kept"]), float(r["cosine_sim"]) >= THRESHOLD) for h, r in rows],
              "cosine >= 0.95": [(yes(h["human_kept"]), float(r["cosine_sim"]) >= 0.95) for h, r in rows]}
    res = {k: matrix(v) for k, v in judges.items()}
    lines = ["# Confusion matrices: judges vs the human label (positive = meaning kept)", "",
             f"{len(rows)} blind human labels (`results/human.csv`, "
             f"{'consensus of human_a and human_b' if both else 'human_a'}).", "",
             "| judge | TP | FP | FN | TN | acc | prec | rec |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, m in res.items():
        lines.append(f"| {k} | {m['TP']} | {m['FP']} | {m['FN']} | {m['TN']} | {m['acc']:.2f} | {m['prec']:.2f} | {m['rec']:.2f} |")
    lines += ["", "False positives (the judge said 'kept', the human said 'broken'):", ""]
    for k, v in judges.items():
        bad = [h["id"] for (h, r), (hk, p) in zip(rows, v) if p and not hk]
        lines.append(f"* {k}: {', '.join(bad) if bad else 'none'}")
    best = max(res, key=lambda k: res[k]["acc"])
    lines += ["", f"**Agrees more with the humans: {best}** (accuracy {res[best]['acc']:.2f})."]
    (ROOT / "results" / "confusion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fig, axes = plt.subplots(1, len(res), figsize=(4.6 * len(res), 4))
    for ax, (k, m) in zip(axes, res.items()):
        grid = [[m["TP"], m["FN"]], [m["FP"], m["TN"]]]
        ax.imshow(grid, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{['TP', 'FN', 'FP', 'TN'][2 * i + j]}\n{grid[i][j]}", ha="center", va="center", fontsize=13)
        ax.set_xticks([0, 1], ["judge: kept", "judge: broken"])
        ax.set_yticks([0, 1], ["human: kept", "human: broken"])
        ax.set_title(f"{k}  (acc {m['acc']:.2f})")
    fig.tight_layout()
    fig.savefig(ROOT / "results" / "confusion.png", dpi=150)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
