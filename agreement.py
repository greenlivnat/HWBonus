# /// script
# requires-python = ">=3.10"
# ///
"""agreement.py - human_a vs human_b on results/human.csv: agreement % and Cohen's kappa.

kappa = (p_o - p_e) / (1 - p_e): agreement beyond what two random labelers
with the same yes-rates would reach by chance. Writes results/agreement.md.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
yes = lambda v: str(v).strip().lower() in ("yes", "y", "true", "1", "כן")  # noqa: E731


def kappa(a: list[bool], b: list[bool]) -> tuple[float, float]:
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    p_e = pa * pb + (1 - pa) * (1 - pb)
    return p_o, (p_o - p_e) / (1 - p_e) if p_e < 1 else 1.0


def main() -> None:
    rows = list(csv.DictReader((ROOT / "results" / "human.csv").open(encoding="utf-8")))
    if any(not r["human_a"].strip() or not r["human_b"].strip() for r in rows):
        raise SystemExit("fill human_a and human_b (yes/no) in every row of results/human.csv first")
    a, b = [yes(r["human_a"]) for r in rows], [yes(r["human_b"]) for r in rows]
    p_o, k = kappa(a, b)
    band = ("almost perfect" if k > 0.8 else "substantial" if k > 0.6 else "moderate" if k > 0.4
            else "fair" if k > 0.2 else "slight or none")
    tab = [[sum(x and y for x, y in zip(a, b)), sum(x and not y for x, y in zip(a, b))],
           [sum(y and not x for x, y in zip(a, b)), sum(not x and not y for x, y in zip(a, b))]]
    dis = [r["id"] for r, x, y in zip(rows, a, b) if x != y]
    text = "\n".join([
        "# Agreement between the two human labelers", "",
        f"{len(rows)} rows, labelled blind and independently (`results/human.csv`).", "",
        "| | human_b: kept | human_b: broken |", "|---|---:|---:|",
        f"| **human_a: kept** | {tab[0][0]} | {tab[0][1]} |",
        f"| **human_a: broken** | {tab[1][0]} | {tab[1][1]} |", "",
        f"* agreement: **{p_o:.0%}**", f"* Cohen's kappa: **{k:.2f}** ({band}, Landis and Koch)",
        f"* yes-rate: human_a {sum(a) / len(a):.0%}, human_b {sum(b) / len(b):.0%}",
        f"* disagreements ({len(dis)}): {', '.join(dis) if dis else 'none'}", "",
        "The consensus label used by threshold.py is 'kept' only when BOTH said yes."])
    (ROOT / "results" / "agreement.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
