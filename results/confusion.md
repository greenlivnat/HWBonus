# Confusion matrices: judges vs the human label (positive = meaning kept)

40 blind human labels (`results/human.csv`, human_a).

| judge | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent (sonnet) | 6 | 4 | 2 | 28 | 0.85 | 0.60 | 0.75 |
| judge agent (haiku) | 6 | 5 | 2 | 27 | 0.82 | 0.55 | 0.75 |
| cosine >= 0.85 | 7 | 11 | 1 | 21 | 0.70 | 0.39 | 0.88 |
| cosine >= 0.95 | 5 | 3 | 3 | 29 | 0.85 | 0.62 | 0.62 |

False positives (the judge said 'kept', the human said 'broken'):

* judge agent (sonnet): t5-char-0.2-s43, t1-char-0.1-s43, t5-char-0.1-s44, t6-none-0-s42
* judge agent (haiku): t5-char-0.2-s43, t1-char-0.1-s43, t3-word-0.1-s42, t5-char-0.1-s44, t6-none-0-s42
* cosine >= 0.85: t5-char-0.2-s43, t2-char-0.3-s43, t1-char-0.1-s43, t4-char-0.2-s42, t2-char-0.2-s42, t5-char-0.1-s44, t1-char-0.4-s43, t6-none-0-s43, t1-char-0.5-s42, t4-char-0.5-s44, t6-none-0-s42
* cosine >= 0.95: t5-char-0.2-s43, t1-char-0.1-s43, t6-none-0-s42

**Agrees more with the humans: judge agent (sonnet)** (accuracy 0.85).
