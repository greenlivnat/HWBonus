# Evals-Bonus: from a class experiment to a real one

Bonus exercise (Part C) of *Evaluating AI Agents with the Translation Loop*: the class translation loop (EN -> FR -> HE -> EN, three haiku translators and a sonnet judge),
scaled up so that the numbers can be trusted. The full report is in **[evals.md](evals.md)**.

## What changed from the class exercise (Table 7)

| | Class | Here |
|---|---|---|
| Texts | 4 | 6, one in Hebrew (its loop starts and ends in Hebrew) |
| Noise | 5 states | 11 states: 0-50% in steps of 10, letters and words |
| Repeats | 1 | 3 seeds per loop (42, 43, 44) |
| Human labels | 10 | 40, blind |
| Cosine threshold | 0.85 fixed | sweep 0.60-0.95, FP vs FN, chosen with a reason |
| A/B tests | 1 | 2 (prompt A vs B; judge sonnet vs haiku) |
| 10/90 audit | - | tokens and cost: product vs testing |

**396 translation loops** (198 per version), plus 198 re-judgings: about 1,900 model calls, $4.40 in total.

## Main findings

* **Word noise breaks the loop much faster than letter noise.** At 10% word noise the judge already drops from 3.9 to 1.2 (of 5), while cosine still shows 0.76.
* **Cosine is too lenient.** At the class threshold of 0.85 it passed 11 of the 32 broken outputs. **We recommend 0.95** (FP 3, FN 3), because a broken translation that passes is the costlier error.
* **Neither A/B test rejects its null hypothesis:** B is not better than A (p = 0.93), and the haiku judge is not more lenient (it is actually stricter, p = 1.00).
* **A failure mode we did not plan for: refusals.** Under heavy word noise the first translator sometimes refused to translate (18/198 loops in A, 7/198 in B). In an exploratory test, B refused less (McNemar p = 0.007).
* **Testing = 92% of the cost** ($4.04 against $0.36 for the product).

## Deliverables (16.3)

| Deliverable | Where |
|---|---|
| Graph with error bars (from the repeats) | [results/noise-A.png](results/noise-A.png), [results/noise-B.png](results/noise-B.png) |
| `threshold.png` and a threshold chosen with a reason | [results/threshold.png](results/threshold.png), [results/threshold.md](results/threshold.md), [evals.md §3](evals.md) |
| Agreement between the two labelers | [agreement.py](agreement.py), [results/agreement.md](results/agreement.md) |
| Two A/B tests with H0, p and effect size | [results/ab.md](results/ab.md), [results/ab-judge.md](results/ab-judge.md), [evals.md §5](evals.md) |
| `evals.md` with links to every output | [evals.md](evals.md) |
| 10/90 audit | [results/audit.md](results/audit.md), [evals.md §7](evals.md) |
| Confusion matrices vs the humans | [results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png) |

## Screenshots

| | |
|---|---|
| Quality vs noise (version A, error bars = sd over seeds) | ![noise](results/noise-A.png) |
| Threshold sweep: FP and FN | ![threshold](results/threshold.png) |
| Judges vs the humans | ![confusion](results/confusion.png) |
| A run of the manager agent (`run_loop.py`, resumed after an interruption) | ![run](screenshots/01_run_loop_A.png) |
| The two A/B tests | ![ab](screenshots/02_ab_tests.png) |
| The sub-agents in `.claude/agents/` | ![agents](screenshots/03_agents.png) |

## Run it

```bash
uv run judge_tools.py --demo                       # reproduces the booklet table (0.98 / 0.68)
uv run run_loop.py --version A --levels 0.1 0.2 0.3 0.4 0.5 --seeds 42 43 44 --resume
uv run run_loop.py --version B --levels 0.1 0.2 0.3 0.4 0.5 --seeds 42 43 44 --resume
uv run rejudge.py                                  # A/B 2: same translations, haiku judge
uv run plot.py A ; uv run plot.py B
uv run pick_human.py                               # 40 blind rows -> results/human.csv
uv run agreement.py ; uv run threshold.py ; uv run confusion.py
uv run ab_test.py A B --out results/ab.md
uv run ab_test.py A A-haikujudge --out results/ab-judge.md --what "the haiku judge is not more lenient than the sonnet judge"
uv run audit.py
```

## Repository layout

```
.claude/agents/   translator-fr|he|en.md (haiku), judge.md (sonnet)
versions/         A/ and B/ translator prompts, judge.md
texts/            t1..t6 (t6 in Hebrew)
noise.py          letter and word noise, fixed seed (Hebrew keyboard and Hebrew words for t6)
judge_tools.py    Levenshtein + cosine (paraphrase-multilingual-MiniLM-L12-v2)
loop_core.py      one call = one fresh agent; one full loop; a refusal stops the loop
run_loop.py       the manager agent: the grid, parallel workers, --resume, logs and CSV
rejudge.py        A/B 2: judge model only
plot.py  pick_human.py  agreement.py  threshold.py  confusion.py  ab_test.py  audit.py
runs/             log-A.jsonl, log-B.jsonl, log-A-haikujudge.jsonl: every intermediate text
results/          A.csv, B.csv, A-haikujudge.csv, human.csv, *.md, *.png
evals.md
```

## Honest notes

* **A harness bug, found and fixed.** When the model refused a step, the first version of `loop_core.py` passed the error message on to the next translator as if it were a translation.
  We fixed it (a refusal now stops the loop and is recorded as `refused=True`), removed the 2 affected loops and re-ran them with `--resume`. The refusals reproduced.
* All Python files have at most 150 lines. Every intermediate text is in `runs/`, and the prompt versions are saved under `versions/`.
