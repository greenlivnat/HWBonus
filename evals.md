# evals.md: from a class experiment to a real one (bonus)

The same method as the class exercise, with far more data, so that the numbers can be trusted.
Everything here can be reproduced: fixed seeds, saved prompt versions, and every intermediate text in `runs/log-*.jsonl`.

## 1. Setup

| | Class | **This experiment** |
|---|---|---|
| Texts | 4 | **6**: [t1-t5](texts/) in English, **[t6](texts/t6.txt) in Hebrew** (its loop is HE -> EN -> FR -> HE) |
| Noise | 5 states | **11 states**: none, char 10-50%, word 10-50% ([noise.py](noise.py), Hebrew keyboard and Hebrew words for t6) |
| Repeats | 1 | **3 seeds (42, 43, 44)**: 6 x 11 x 3 = **198 loops per version** |
| Human labels | 10 | **40** blind rows ([results/human.csv](results/human.csv)) |
| Cosine threshold | 0.85 fixed | **swept 0.60-0.95** against the humans ([threshold.py](threshold.py)) |
| A/B | 1 | **2**: prompt version A vs B, and the judge model sonnet vs haiku |
| 10/90 | - | tokens and cost of the product vs the testing ([audit.py](audit.py)) |

* **Agents:** 3 translators on haiku ([.claude/agents/](.claude/agents/), prompts in [versions/A](versions/A) and [versions/B](versions/B)), and a judge on sonnet ([versions/judge.md](versions/judge.md)). Every call is a fresh `claude -p` with a clean context window ([loop_core.py](loop_core.py)).
* **Judge metrics:** [judge_tools.py](judge_tools.py) uses `paraphrase-multilingual-MiniLM-L12-v2` (the official ONNX export with mean pooling, which reproduces the booklet's table exactly: 0.73/0.98/0.02 and 0.76/0.68/0.32) and Levenshtein (rapidfuzz).
* **Run:** `uv run run_loop.py --version A --levels 0.1 0.2 0.3 0.4 0.5 --seeds 42 43 44 --resume` (the same for B; `--resume` makes an interrupted run safe to restart).

## 2. Results

![noise-A](results/noise-A.png)

[results/noise-A.png](results/noise-A.png) ([noise-B.png](results/noise-B.png)): the mean over the 6 texts, with error bars = sd over the 3 seed repeats.

* **Word noise breaks the loop much faster than letter noise.** Already at 10% word noise, the judge drops from 3.9/5 to 1.2/5, while cosine is still 0.76.
  With letter noise, the translators "repair" the typos: cosine stays at or above 0.87 up to 30%.
* **The repeats are tight.** The sd over seeds is small next to the effect of the noise, so the curves are not the luck of one run.
* **The judge is the strictest metric at every level.** Cosine and Levenshtein stay "optimistic" well after the meaning is gone.
* **Hebrew (t6):** its mean judge score is the lowest of all the texts (1.30 against 1.58-2.82), but its mean cosine (0.71) looks normal. Two extra translation hops through a different script lose details that the embedding does not see.
* **Refusals, a failure mode we did not plan for.** Under heavy word noise (30-50%) the first translator sometimes **refused** to translate ("API Error: ... can't help with this", `[bio]`): the word salad ("tornado noodle volcano...") in health and sport texts looked suspicious to the safety classifier.
  Version A: **18 of 198** loops; version B: **7 of 198**. Each refusal is recorded as a failure (`refused=True`, judge 1, meaning lost), because the product gave no translation.

**Raw data:** [results/A.csv](results/A.csv), [results/B.csv](results/B.csv), [results/A-haikujudge.csv](results/A-haikujudge.csv), [runs/](runs/).

## 3. The threshold, chosen with a reason

[results/threshold.md](results/threshold.md) and [results/threshold.png](results/threshold.png):

![threshold](results/threshold.png)

| threshold | FP (broken passed) | FN (good rejected) |
|---:|---:|---:|
| 0.75 | 20 | 0 |
| 0.85 (class) | 11 | 1 |
| 0.90 | 5 | 2 |
| **0.95** | **3** | **3** |

**We recommend 0.95, because for us FP is the costlier error.** A broken translation that passes reaches the reader, while a good one that is rejected only costs a re-run. With a cost of 3 x FP + FN, 0.95 is the minimum.
The class threshold of 0.85 let through 11 of the 32 broken outputs.

## 4. Judges vs the humans

[results/confusion.md](results/confusion.md) and [results/confusion.png](results/confusion.png), on the 40 labelled rows (positive = meaning kept):

| judge | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent (sonnet) | 6 | 4 | 2 | 28 | **0.85** | 0.60 | 0.75 |
| judge agent (haiku) | 6 | 5 | 2 | 27 | 0.82 | 0.55 | 0.75 |
| cosine >= 0.85 | 7 | 11 | 1 | 21 | 0.70 | 0.39 | 0.88 |
| cosine >= 0.95 | 5 | 3 | 3 | 29 | **0.85** | 0.62 | 0.62 |

The rubric judge and a strict cosine threshold have the same accuracy, but they fail on different rows. 3 of sonnet's 4 FP are light letter noise in t1 and t5, where small details changed.
Human agreement: [results/agreement.md](results/agreement.md) (section 6).

## 5. Two A/B tests: null hypothesis, p and effect size

Paired permutation test, 10,000 sign flips, seed 0, one-sided ([ab_test.py](ab_test.py)), 198 pairs each.

| test (one change only) | H0 | judge_score | p | effect size | cosine | p |
|---|---|---|---:|---:|---|---:|
| **1. prompt** A -> B ([results/ab.md](results/ab.md)) | B is not better than A | 1.87 -> 1.81 | 0.928 | -0.10 | 0.68 -> 0.70 | 0.136 |
| **2. judge model** sonnet -> haiku, same translations ([results/ab-judge.md](results/ab-judge.md)) | haiku is not more lenient | 1.87 -> 1.74 | 1.000 | -0.29 | identical | 1.000 |

* **Test 1: we cannot reject H0.** The longer "professional translator" prompt did not improve quality, as in class (p = 0.91 there too): the same conclusion, now on 10x more data.
* **Test 2: we cannot reject H0.** The difference goes the **other way**: haiku is the *stricter* judge (-0.13 points, effect -0.29), not the more lenient one. We pre-registered a one-sided test, so we report it as "not rejected" and do not switch hypotheses after seeing the data.
  Against the humans, haiku is slightly worse (accuracy 0.82 vs 0.85). The cosine column is identical by construction, which is a sanity check that only the judge changed.
* **Exploratory, not pre-registered:** B refused less often than A (13 vs 2 discordant loops; exact McNemar p = 0.007). This suggests that a role-and-task prompt makes the translator less likely to treat word salad as suspicious. It needs a fresh confirmatory run before it can be claimed.

## 6. Agreement between the two human labelers

[agreement.py](agreement.py) -> [results/agreement.md](results/agreement.md): agreement % and Cohen's kappa between human_a and human_b, on the same 40 blind rows.

## 7. 10/90 audit: the product vs the testing

[results/audit.md](results/audit.md):

| part | calls | cost $ |
|---|---:|---:|
| **product**: translators, version A | 562 | **0.36** |
| testing: sonnet judge (A) | 180 | 1.68 |
| testing: version B (translators + judge) | 773 | 2.22 |
| testing: haiku re-judging | 198 | 0.13 |
| **testing total** | | **4.04** |

**Testing = 92% of the cost**, so the "90" of 10/90 holds in money too. That is about $11 of testing for every $1 of product, and the judge (sonnet) is the expensive part: one judge call costs about 14 translator calls.
The haiku judge costs about 1/14 of sonnet's and loses 3 points of accuracy, a real trade-off for a production check.

## 8. Limits

* 6 texts from one field (sport). The Hebrew result rests on a single text (t6).
* The human labels cover 40 of the 198 rows.
* 3 seeds vary only the noise. With noise "none", the 3 repeats differ only through the model's own randomness.
* The refusal finding is exploratory (section 5), and refusals depend on the provider's safety classifier, which may change.
* Cosine thresholds were tuned on the same 40 rows they are evaluated on. A held-out set would be needed for an unbiased choice.
