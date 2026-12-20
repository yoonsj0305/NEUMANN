# NEUMANN — Growth / retention-only audit (2026-12-20)

## Verdict
**NO on the preregistered, resource-bounded external replay.** Genuine transfer exists in particular related problems, but sustained reduction in the total computation for new problems is not established. This is not a proof of impossibility, a new AR verdict, or a performance claim on a new independent task collection.

## Historical audit (original task records at 9a32e9dd)
Separate NEW (R1/R2/L1, no explicitly prescribed prior-law dependency) and DEP (constructed prior-law dependency). Counts are original hidden verdicts, reaggregated independently; CPU is worker_task_cpu for AR50/52 and logged search CPU for AR58, so do not mix absolute seconds across experiments.

| Study / arm | NEW correct / CPU s | DEP correct / CPU s |
|---|---|---|
| AR50 G50 | 20/24 / 143.18 | 9/9 / 2.23 |
| AR50 Q49NOLIB | 20/24 / 138.78 | 3/9 / 38.64 |
| AR52 Q49 | 35/36 / 139.25 | 14/15 / 4.08 |
| AR52 Q49NOLIB | 35/36 / 116.26 | 3/15 / 140.20 |
| AR52 G52 | 34/36 / 139.80 | 14/15 / 4.20 |

AR50 G50 and its forgetting control solved the identical 20 NEW tasks: 81.34 vs 79.45 CPU s on these common successes. AR52 Q49 and forgetting solved the identical 35 NEW tasks: 139.12 vs 116.16 s. Every extra correct Q49 result in AR52 was DEP (11 cases); Q49 produced one additional DEP wrong answer. The reported lower whole-stream CPU is real but driven by dependency exploitation, not the cost of discovering NEW structures. AR52 G52 had 2 wrong (same as C29R), not zero absolute wrong; its 0 "new wrong" is relative to C29R.

AR58 original ML vs MLREMOVE: full 39 vs 38 correct; 1250.93 vs 1179.94 search CPU s. After the midpoint wipe, 18 vs 17 correct; 711.082 vs 640.023 s; 17 common correct 294.910 vs 254.144 s. Extra success A008514 depends on LA008511, which used FA007900_0. MLREMOVE is a one-time wipe, not a per-task forgetting treatment. ML vs original STD: 39 vs 25; 25 common correct 319.264 vs 104.554 s. These comparisons preserve original contracts and do not change their verdicts.

Source projections with original blob hashes: historical_rows.json. Independent aggregation: historical.py -> historical_summary.json.

## Frozen replay, new missing counterfactual
All 75 AR58 REL public OEIS tasks, unchanged order; first 16 terms fit, 14 held-out terms exact free-running prediction, no query. Frozen l3p1.py and transitive imports, verified against original GitHub blob hashes. Local contract+code+source freeze commit c60fbe8b88d9771f1ce96a70de00ce85eb09cf58 before launch, made local not remote. Remote audit branch created during the execution, not a claim of remote preregistration. Python 3.12.16, same host, concurrent processes, 3 CPU-second soft search allowance per task per arm. Imported solver source not modified. No re-run after seeing any results. Original engine retains fit-consistent laws irrespective of hidden verdict; preserve this behavior, compare predictions independently offline.

| Arm | Correct/75 | Wrong | Whole process CPU s | CPU per correct (all costs) |
|---|---:|---:|---:|---:|
| KEEP | 27 | 0 | 202.476 | 7.50 |
| RESET | 32 | 0 | 168.963 | 5.28 |
| STD | 16 | 0 | 172.622 | 10.79 |
| HUMAN | 36 | 0 | 177.211 | 4.92 |

HUMAN has evaluator-supplied base sequence values extending into held-out index range and is an extra-information upper reference. STD is the original AR58 direct-synthesis comparator; not an exhaustive equivalently parameterized optimal solver. Neither is needed for the retention-only causal contrast.

KEEP / RESET whole process ratio 1.1983; 25 common correct 61.969 vs 38.968 per-task CPU s (ratio 1.5903).
KEEP-only A008514 (uses LA008511), A008627 (uses FA007584_1); RESET-only A007900, A007909, A008487, A008642, A007290, A007585, A007910. All seven losses had 19–30 active items and exhausted the soft 3s search deadline while RESET solved with ~0.99–2.47s. Source direct() expends time on concept candidates and subdivides the base budget; this is a credible explanation, not a measured per-phase attribution.

| Sequential block | KEEP correct / CPU s | RESET correct / CPU s | KEEP library at end |
|---|---|---|---|
| 1–15 | 8 / 29.033 | 8 / 23.913 | 16 |
| 16–30 | 5 / 41.200 | 8 / 33.849 | 28 |
| 31–45 | 5 / 42.737 | 8 / 32.817 | 36 |
| 46–60 | 4 / 44.278 | 3 / 40.625 | 41 |
| 61–75 | 5 / 45.062 | 5 / 37.622 | 50 |

Global criterion false; all three late-block criteria false. New errors zero. Retention helps two tasks causally under this run; the net loss is five. No-memory residual synthesis solved 32 vs 16 for STD; this suggests within-task residual representation is valuable at the fixed resource budget; not a proof of residual-only causation versus STD (STD also retains past laws). We do not claim novelty/optimality or a scaling asymptotic from this test.

## Limits and stopping decision
One existing external stream and one low-budget replay; different task difficulty across blocks; no new independently sampled external data, no second seed or domain, no 20s full RESET run, no energy measurement. Source code statistics and logs are not theoretical termination guarantees. CPU deadlines are soft and may overshoot slightly; full actual process CPU is counted. Existing 20s historical results are not directly comparable to this 3s replay.
Do not add another mechanism or redefine the question. Preserve the two facts separately: conditional exploitation of acquired executable knowledge works; improved independent new discovery and sustained computation savings have not been demonstrated. A single new experiment should be justified only by an unresolved discrimination, e.g. if future decision requires extrapolation from 3s to the original 20s budget, run the same KEEP/RESET contrast at 20s on a locked independent stream. Do not automatically repeat it.
