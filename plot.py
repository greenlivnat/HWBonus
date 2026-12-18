# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""plot.py [A|B] - results/noise-<V>.png: two panels (char noise, word noise),
x = noise level 0-40%, y = score 0-1, three lines: cosine_sim, levenshtein_sim,
judge_score/5. Mean over texts; error bars = sd of the per-seed means
(seeds 42, 43, 44)."""
import csv
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent
METRICS = [("cosine_sim", "cosine_sim", 1), ("levenshtein_sim", "levenshtein_sim", 1),
           ("judge_score", "judge_score / 5", 5)]


def load(version: str) -> list[dict]:
    rows = list(csv.DictReader((ROOT / "results" / f"{version}.csv").open(encoding="utf-8")))
    return [r for r in rows if r["judge_score"] not in ("", "None")]


def series(rows, kind, key, div):
    """Mean per noise level. Error bar = sd of the per-seed means (the 3 repeats);
    with a single seed, the sd over texts."""
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["noise"] in (kind, "none"):
            by[float(r["level"])][r.get("seed", "42")].append(float(r[key]) / div)
    xs, ys, sds = sorted(by), [], []
    for x in xs:
        seed_means = [st.mean(v) for v in by[x].values()]
        ys.append(st.mean(seed_means))
        sds.append(st.stdev(seed_means) if len(seed_means) > 1 else st.pstdev(next(iter(by[x].values()))))
    return [x * 100 for x in xs], ys, sds


def main(version: str = "A") -> None:
    rows = load(version)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, kind in zip(axes, ("char", "word")):
        for (key, label, div), color in zip(METRICS, ("#1f77b4", "#ff7f0e", "#2ca02c")):
            x, y, sd = series(rows, kind, key, div)
            ax.errorbar(x, y, yerr=sd, marker="o", capsize=3, color=color, label=label)
        ax.set_title(f"{kind} noise")
        ax.set_xlabel("noise level (%)")
        ax.grid(alpha=0.3)
        ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("score (0-1)")
    axes[0].legend(loc="lower left")
    fig.suptitle(f"Version {version}: quality vs noise (mean over texts; error bar = sd over the seed repeats)")
    fig.tight_layout()
    out = ROOT / "results" / f"noise-{version}.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
