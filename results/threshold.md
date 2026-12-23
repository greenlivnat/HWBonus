# Cosine threshold sweep vs the human labels

40 rows; label = human_a only: 8 kept, 32 broken.

| threshold | FP (broken passed) | FN (good rejected) | cost = 3*FP + FN | accuracy |
|---:|---:|---:|---:|---:|
| 0.60 | 25 | 0 | 75 | 0.38 |
| 0.65 | 24 | 0 | 72 | 0.40 |
| 0.70 | 23 | 0 | 69 | 0.42 |
| 0.75 | 20 | 0 | 60 | 0.50 |
| 0.80 | 17 | 1 | 52 | 0.55 |
| 0.85 | 11 | 1 | 34 | 0.70 |
| 0.90 | 5 | 2 | 17 | 0.82 |
| 0.95 | 3 | 3 | 12 | 0.85 |

**Recommended threshold: 0.95** - the lowest cost when a broken translation that passes (FP) costs 3x a good one that is rejected (FN): FP = 3, FN = 3. For us FP is the costly error: a broken translation that passes reaches the reader, while a rejected good one only costs a re-run.
