# Observed-prefix constraints: EXT-1 development diagnostic (2026-11-30)
Base: `2a9ccfa76bb341331afcf82fa7e8c4fed8d254c1`. Separate research branch; no change to main, stage3/a, frozen EXT-1 or official verdicts.

## Question
Can observable intermediate subproblem outputs remove redundant fold hypotheses and expression evaluations before whole-program testing, without changing outputs? Known binary multiplication target, restricted grammar, synthetic development data, not a new held-out family. No claim of novelty over classical constraint-driven synthesis.

## Protocol and reproducibility
Use the actual frozen EXT-1 `checks/add2_module.json` (113 entries) and TF-0 `modules/mul1.json` (5,160 entries), not arithmetic substitutes. The test code implements their pure-data decoder in JavaScript; the reference oracle uses BigInt only to generate inputs/labels and score, not to execute candidate programs. Decoder does not implement arbitrary modules/registers. 196 exhaustive observed input pairs (both little-endian binary strings length 1–3 including zero/leading zeros). Each candidate fold orientation derives transitions by joining observed outputs on the corresponding shorter subproblem; no oracle calls inside search. Fixed candidate language: a, acc, e, constants 0/1, concat and the two table-module calls; binary depth <=2, size <=7, two fold directions, initial state 0/1. This is an externally supplied hypothesis class and richer short-input coverage than the official original dataset. No target expression given to candidate search. Freeze selections before generating seeded independent synthetic inputs with total length 11–20,21–30,31–40; 120 per bin. The original official dataset is not used for scoring here.

The connector's V8 runtime executed the JS function with fetched pinned original module JSON. Source is also runnable in Node:
```
node stage3/research/prefix_constraints/prefix_constraints_v3.cjs stage3/results/EXT-1/checks/add2_module.json stage3/results/EXT-1/modules/mul1.json
```
Node CLI itself was not separately run; no GitHub CI claim. Wall times are single-run V8 observations, not process CPU, peak RSS, energy, or hardware-independent metrics. Source files were committed after each run; config commits preceded runs, so this is a transparent development diagnostic, not blind source-hash preregistration.

## Results (all first results retained)
| Arm | Evaluated candidates | AST eval nodes | module calls | uncached calls | holdout exact | wall ms (single run) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First direct (adapter bug) | 76820 | 772943 | 177330 | 699 | 0/360, no model | 195 |
| First transition (adapter bug) | 76820 | 574781 | 134343 | 434 | 0/360, no model | 98 |
| Corrected direct | 36831 | 515586 | 113164 | 567 | 360/360 | 116 |
| Corrected transition | 36831 | 283290 | 63980 | 358 | 360/360 | 64 |
| Support experiment direct | 36831 | 515586 | 113164 | 567 | 360/360 | 118 |
| Support experiment constrained | 1091 | 13932 | 3354 | 195 | 360/360 | 28 |

First run wrong operator token classification in standalone decoder: `g_adapter.install()` maps *,-,^ to + class and candidate separators. Fix this only for second run; preserve first. Corrected module smoke: add2 196/196 exact, mul1 22/28 exact. Six mismatches are noncanonical inputs multiplied by 1 (retaining leading zeros); all 28/28 numerically equal, no missing module output in those 28. **Original exact module smoke gate failed; do not retroactively waive.** Composite search and all synthetic holdout outputs exact after correction; no missing outputs. Smoke details stored separately.

Third experiment: for each proposed fold orientation/init, the same (a,acc,e) giving different observed y rules out that hypothesis if acc is the observed subproblem output. Three of four hypotheses contradicted. For surviving orientation, each input variable is necessary (witness pairs differing only in it with different observed outputs). Reject expression missing required syntactic dependency. This is sound within the proposed observed-state hypothesis and pure deterministic grammar; does not prove other hidden-state representations impossible.

Same 36,831 candidates iterated in both arms; actual evaluations 1,091 instead of 36,831 (97.0% fewer). 27,623 skipped by inconsistent variant, 8,117 by missing support. 37.0x fewer evaluated AST nodes (not total computation); 33.7x fewer module calls; 2.91x fewer uncached module calls; preprocessing 784 transition rows, 2,352 projected signatures, 9,208 cached AST-mask visits. These are distinct units, not interchangeable FLOPs. Candidate bank is still materialized, no measured memory win. Including OOD evaluation both arms add identical 30,751 AST evaluations and 4,158 uncached module calls; no end-to-end 37x claim. No independent strong classical synthesis baseline yet. Single-run 118 vs 28 ms is illustrative, not reliable total-cost ratio.
Selected automatically in both corrected arms: reverse traversal of X2, init 0, binary_addition(concat(0,acc),mul1(a,e)). Known Horner solution; same fixed depth grammar in both arms. 120/120 in every length bin. The same known target motivated the hypothesis; this is not autonomous new representation or generic transfer.

## Decision
Support pruning exceeds the scoped AST-evaluation gate while retaining synthetic composite exactness. No Q3/Q6, EXT-1, frontier, low-spec hardware, universal 10x or safety certification. Exact standalone component gate remains failed. Next required experiment: port the generic consistency/support rule to actual ext1.Module and native reference decoder, use original frozen dataset (shorter subproblem witnesses may be sparse; do not query oracle without charging), include a competitive top-down/constraint baseline, record CPU/RSS and total cost, then freeze and evaluate independent unrelated families. If witness coverage insufficient, return UNKNOWN/fallback instead of forcing a decomposition. No new problem-specific solver, no grammar enlargement, no modifications to official Stage3 pipeline until separate review.
