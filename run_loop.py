# /// script
# requires-python = ">=3.10"
# dependencies = ["onnxruntime", "tokenizers", "huggingface_hub", "numpy", "rapidfuzz"]
# ///
"""run_loop.py - the manager agent: runs the whole experiment with one command.

  uv run run_loop.py --version A        # 4 texts x 5 noise conditions = 20 loops, 80 calls

Each loop: noise.py (seed 42, before translator-fr only) -> translator-fr ->
translator-he -> translator-en (haiku) -> judge (sonnet) on ORIGINAL vs FINAL
with the judge_tools.py metrics. 4 loops run in parallel. Every intermediate
text goes to runs/log-<V>.jsonl, and one row per loop goes to results/<V>.csv.
--resume skips loops that are already in the CSV (safe after an interruption).
"""
import argparse
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

import judge_tools
import noise
from loop_core import ROOT, one_loop

FIELDS = ["id", "text", "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
          "judge_score", "meaning_preserved", "input_tokens", "output_tokens",
          "cost_usd", "seconds", "refused"]
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
LOCK = Lock()


def grid(texts: list[str], conditions, seeds: list[int]) -> list[tuple]:
    return [(t, kind, level, seed) for t in texts for kind, level in conditions for seed in seeds]


def run_one(job, version: str, out_name: str, args, judge_prompt: str) -> dict:
    name, kind, level, seed = job
    original = (ROOT / "texts" / f"{name}.txt").read_text(encoding="utf-8").strip()
    lang = "he" if any("\u0590" <= c <= "\u05ff" for c in original) else "en"
    noisy = noise.apply(original, kind, level, seed)
    res = one_loop(original, noisy, lang, ROOT / "versions" / version, judge_prompt,
                   judge_tools.metrics, args.model, args.judge_model)
    rid = f"{name}-{kind}-{level:g}-s{seed}"
    with LOCK, (ROOT / "runs" / f"log-{out_name}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": rid, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                             "original": original, "noisy": noisy, **res}, ensure_ascii=False) + "\n")
    steps = res["steps"]
    return {"id": rid, "text": name, "noise": kind, "level": level, "seed": seed,
            "cosine_sim": res["metrics"]["cosine_sim"],
            "levenshtein_sim": res["metrics"]["levenshtein_sim"],
            "judge_score": res["judge"].get("score"),
            "meaning_preserved": res["judge"].get("meaning_preserved"),
            "input_tokens": sum(s["input_tokens"] for s in steps),
            "output_tokens": sum(s["output_tokens"] for s in steps),
            "cost_usd": round(sum(s["cost_usd"] or 0 for s in steps), 5),
            "seconds": round(sum(s["seconds"] for s in steps), 1), "refused": res["refused"], "_calls": len(steps)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", choices=["A", "B"], required=True)
    ap.add_argument("--texts", nargs="*", help="default: every texts/t*.txt")
    ap.add_argument("--levels", nargs="*", type=float, help="override levels, e.g. 0.1 0.2 ... 0.5")
    ap.add_argument("--seeds", nargs="*", type=int, default=[42])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--judge-model", default="sonnet")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. -haikujudge")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    texts = args.texts or sorted(p.stem for p in (ROOT / "texts").glob("t*.txt"))
    conds = CONDITIONS if not args.levels else [("none", 0.0)] + [
        (k, lv) for k in ("char", "word") for lv in args.levels]
    version = args.version + args.tag
    out = ROOT / "results" / f"{version}.csv"
    done = set()
    if args.resume and out.exists():
        done = {r["id"] for r in csv.DictReader(out.open(encoding="utf-8"))}
    jobs = [j for j in grid(texts, conds, args.seeds) if f"{j[0]}-{j[1]}-{j[2]:g}-s{j[3]}" not in done]
    if not done:
        out.write_text(",".join(FIELDS) + "\n", encoding="utf-8")
        (ROOT / "runs" / f"log-{version}.jsonl").write_text("", encoding="utf-8")
    judge_prompt = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8").strip()
    total, n, t0, calls, tin, tout, cost = len(jobs) + len(done), len(done), time.time(), 0, 0, 0, 0.0
    with ThreadPoolExecutor(args.workers) as pool:
        futs = [pool.submit(run_one, j, args.version, version, args, judge_prompt) for j in jobs]
        for f in as_completed(futs):
            row = f.result()
            n += 1
            calls, tin, tout, cost = calls + row["_calls"], tin + row["input_tokens"], tout + row["output_tokens"], cost + row["cost_usd"]
            ok = "REFUSED" if row["refused"] else "OK" if row["meaning_preserved"] else "FAIL"
            print(f"[{n}/{total}] {row['text']} {row['noise']} {row['level']:.1f} s{row['seed']} "
                  f"cos {row['cosine_sim']:.2f} judge {row['judge_score']} {ok}", flush=True)
            with LOCK, out.open("a", newline="", encoding="utf-8") as fh:
                csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore").writerow(row)
    m, s = divmod(int(time.time() - t0), 60)
    print(f"saved {out.relative_to(ROOT)} - runs/log-{version}.jsonl")
    print(f"{calls} calls - {tin / 1000:.0f}k tokens in - {tout / 1000:.1f}k out - ${cost:.2f} - {m}m{s:02d}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
