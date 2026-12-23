# /// script
# requires-python = ">=3.10"
# ///
"""audit.py - the 10/90 audit: what did the PRODUCT cost vs the TESTING around it?

Product  = the translator calls of version A (what a user would actually pay for).
Testing  = every judge call, every call of the B version and any re-judging
           (runs/log-*.jsonl), plus the step-4 demo session if present.
Prints a markdown table (tokens, cost, seconds) and the testing share.
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> str:
    tot = defaultdict(lambda: defaultdict(float))
    for log in sorted((ROOT / "runs").glob("log-*.jsonl")):
        name = log.stem[4:]
        for line in log.open(encoding="utf-8"):
            d = json.loads(line)
            for s in d.get("steps", []):
                kind = "product" if name == "A" and s["step"] != "judge" else "testing"
                key = f"{kind}: {'judge' if s['step'] == 'judge' else 'translators'} ({name})"
                for f in ("input_tokens", "output_tokens", "cost_usd", "seconds"):
                    tot[key][f] += s.get(f) or 0
                tot[key]["calls"] += 1
            if "raw" in d:                                   # rejudge logs have no steps
                tot[f"testing: judge ({name})"]["calls"] += 1
        res = ROOT / "results" / f"{name}.csv"
        if name.endswith("judge") and res.exists():          # rejudge costs live in its CSV
            import csv
            for r in csv.DictReader(res.open(encoding="utf-8")):
                for f in ("input_tokens", "output_tokens", "cost_usd", "seconds"):
                    tot[f"testing: judge ({name})"][f] += float(r[f] or 0)
    for f in ("step4-a", "step4-b"):
        p = ROOT / "runs" / f"{f}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            tot["testing: step-4 demo session"]["cost_usd"] += d.get("total_cost_usd", 0)
            tot["testing: step-4 demo session"]["calls"] += 1
    rows = ["| part | calls | tokens in | tokens out | cost $ | seconds |", "|---|---:|---:|---:|---:|---:|"]
    sums = defaultdict(float)
    for k in sorted(tot):
        v = tot[k]
        rows.append(f"| {k} | {v['calls']:.0f} | {v['input_tokens']:,.0f} | {v['output_tokens']:,.0f} | "
                    f"{v['cost_usd']:.3f} | {v['seconds']:,.0f} |")
        sums[k.split(":")[0]] += v["cost_usd"]
    share = sums["testing"] / (sums["testing"] + sums["product"]) if sums["product"] else 0
    rows += ["", f"**Product ${sums['product']:.2f} vs testing ${sums['testing']:.2f}: "
             f"testing = {share:.0%} of the cost.**"]
    text = "\n".join(rows)
    (ROOT / "results" / "audit.md").write_text("# 10/90 audit\n\n" + text + "\n", encoding="utf-8")
    print(text)
    return text


if __name__ == "__main__":
    main()
