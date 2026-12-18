# /// script
# requires-python = ">=3.10"
# ///
"""ab_test.py [A B] [--out results/ab.md] - paired permutation test.

Pairs A.csv and B.csv by (text, noise, level, seed). H0: B is not better than A.
On judge_score and on cosine_sim: 10,000 random sign flips, seed 0, one-sided p.
Reports mean A, mean B, mean difference, p, effect size (mean diff / sd diff).
"""
import argparse
import csv
import random
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name: str) -> dict:
    rows = csv.DictReader((ROOT / "results" / f"{name}.csv").open(encoding="utf-8"))
    return {(r["text"], r["noise"], r["level"], r.get("seed", "42")): r for r in rows
            if r["judge_score"] not in ("", "None")}


def perm_test(diffs: list[float], n: int = 10_000, seed: int = 0) -> float:
    """One-sided p: share of sign-flipped means >= the observed mean."""
    rng = random.Random(seed)
    obs = st.mean(diffs)
    hits = sum(st.mean(d if rng.random() < 0.5 else -d for d in diffs) >= obs - 1e-12 for _ in range(n))
    return hits / n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", nargs="?", default="A")
    ap.add_argument("b", nargs="?", default="B")
    ap.add_argument("--out", default="results/ab.md")
    ap.add_argument("--what", default="version B is not better than version A")
    args = ap.parse_args()
    A, B = load(args.a), load(args.b)
    keys = sorted(set(A) & set(B))
    lines = [f"H0: {args.what}", f"pairs: {len(keys)} (texts x noise conditions x seeds)"]
    verdict = []
    for metric in ("judge_score", "cosine_sim"):
        a = [float(A[k][metric]) for k in keys]
        b = [float(B[k][metric]) for k in keys]
        d = [y - x for x, y in zip(a, b)]
        p = perm_test(d)
        sd = st.stdev(d) if len(d) > 1 else 0.0
        eff = st.mean(d) / sd if sd else 0.0
        lines.append(f"{metric} A {st.mean(a):.2f} B {st.mean(b):.2f} diff {st.mean(d):+.2f} p = {p:.3f}"
                     f"  effect size {eff:+.2f}")
        verdict.append(f"on {metric} we {'reject H0 (p<0.05)' if p < 0.05 else 'cannot reject H0: the difference may be chance'}")
    lines.append("Conclusion: " + "; ".join(verdict) + ".")
    text = "\n".join(lines) + "\n"
    (ROOT / args.out).write_text("```\n" + text + "```\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
