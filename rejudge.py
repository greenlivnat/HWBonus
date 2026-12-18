# /// script
# requires-python = ">=3.10"
# ///
"""rejudge.py - the second A/B test: ONE change only, the judge model.

Takes the very same final translations of version A (runs/log-A.jsonl) and
judges them again with --judge-model haiku instead of sonnet. Translators,
texts, noise and seeds are identical, so any difference comes from the judge.
Writes results/A-haikujudge.csv (same columns as A.csv) and runs/log-A-haikujudge.jsonl.

  uv run rejudge.py [--judge-model haiku] [--workers 4]
"""
import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from loop_core import call, parse_judge

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge-model", default="haiku")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    tag = f"A-{a.judge_model}judge"
    prompt = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8").strip()
    logs = {json.loads(x)["id"]: json.loads(x) for x in (ROOT / "runs" / "log-A.jsonl").open(encoding="utf-8")}
    rows = list(csv.DictReader((ROOT / "results" / "A.csv").open(encoding="utf-8")))

    def judge(row: dict) -> tuple[dict, dict]:
        lg = logs[row["id"]]
        j = call(prompt, f"ORIGINAL:\n{lg['original']}\n\nFINAL:\n{lg['final']}\n\n"
                         f"judge_tools.py metrics: {json.dumps(lg['metrics'])}", a.judge_model)
        verdict = parse_judge(j["text"])
        new = dict(row, judge_score=verdict.get("score"), meaning_preserved=verdict.get("meaning_preserved"),
                   input_tokens=j["input_tokens"], output_tokens=j["output_tokens"],
                   cost_usd=round(j["cost_usd"] or 0, 5), seconds=j["seconds"])
        return new, {"id": row["id"], "judge_model": a.judge_model, "raw": j["text"], "judge": verdict}

    with ThreadPoolExecutor(a.workers) as pool:
        out = list(pool.map(judge, rows))
    with (ROOT / "results" / f"{tag}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(r for r, _ in out)
    with (ROOT / "runs" / f"log-{tag}.jsonl").open("w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(lg, ensure_ascii=False) + "\n" for _, lg in out)
    print(f"saved results/{tag}.csv ({len(out)} rows) - ${sum(float(r['cost_usd']) for r, _ in out):.2f}")


if __name__ == "__main__":
    main()
