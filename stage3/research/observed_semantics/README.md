# Dependency-indexed synthesis diagnostic, 2026-12-01

## Decision
The source-evidence constraint mechanism from PR #867 transfers to a new sample of the original binary-multiplication benchmark generation law. The new adaptive witness-ordering hypothesis fails its preregistered gate. The new dependency-indexed generation hypothesis meets its narrowly scoped materialization gate. Do not promote into the official EXT-1 engine or claim Q3/Q6/Q7; no new original frontier-gap task was solved. Existing PRs #868 and #869 remain negative on the 24 ARC2 regression tasks.

## Reproduction and provenance
Based on PR #867, pinned actual learned pure-data add2 and mul1 modules at 2a9ccfa76bb341331afcf82fa7e8c4fed8d254c1. Source and contract commits before execution: 681e90763ed0c8ea24c95e236351810aa4e82a6e, a5df81b42509401926cd9adc5599ebd8cea5a5fd. All raw result JSONs retained. The connector's V8 runtime actually executed the frozen JS; Node CLI not separately tested. Run each script in this directory using Node and the two arguments PATH_TO_ADD2_JSON PATH_TO_MUL1_JSON. Module JSON blob hashes in raw files. No separate CI or original Python EXT-1 run.

The original stage3/e_tasks.py binary_multiplication nondegenerate draw law is replicated: n, split length, uniformly nonzero values with zero padding and little-endian tokens, canonical product. 7,000 fit draws n=3–7 (303 unique); 3,000 selection draws n=8–10, same RNG stream; 120 each for n=11–20,21–30,31–40 generated only after selections. Different RNG, sample size and excluded degenerate n=1–2 fit data; not official EXT-1 split or independent-author fresh evaluation. BigInt used only for data generation/oracle, actual frozen tables for candidate execution. Same restricted depth-2 fold grammar and previously selected modules from known-target PR867. No target expression supplied to search; search class and library informed by prior target knowledge. Intermediate states obtained only by exact joining of shorter observed examples; missing rows omitted. 261 observed transition rows per variant. Three of four recurrence variants contradicted by observed rows, remaining requires all three input variables. Such necessary dependency tests are conditional on the hypothesized recurrence and do not prove other recurrences impossible.

## First run
| arm | evaluated candidates | AST nodes (including selection) | transition checks | selection exact | OOD exact | wall ms (single V8 run) |
|---|---:|---:|---:|---:|---:|---:|
| direct | 36,831 | 845,360 | 0 | 3000/3000 | 360/360 | 493 |
| observed support | 1,091 | 101,379 | 1,461 | 3000/3000 | 360/360 | 159 |
| adaptive witnesses | 1,091 | 100,732 | 1,368 | 3000/3000 | 360/360 | 162 |
| no library | 96 | 648 | 96 | no candidate | 0/360 | 27 |

All successful arms select identical AST. Adaptive order moves 14 counterexamples to front; transition checks decrease 6.37%, below 20% preregistered gate. Do not adopt. No-library control is limited to concat, constants and fold, not a strong classical or neural baseline.

## Second run, same data (development, not independent)
| metric | constrained generate-then-filter | dependency-indexed |
|---|---:|---:|
| materialized bodies | 19,205 | 2,376 |
| pair visits | 19,200 | 2,376 |
| index visits | 640 | 640 |
| expression/variant iterations | 36,831 | 4,363 |
| evaluated candidates | 1,091 | 1,091 |
| AST nodes incl. selection | 101,379 | 101,379 |
| selection exact | 3000/3000 | 3000/3000 |
| OOD per bin | 120/120 each | 120/120 each |
| generation wall ms | 21 | 5 |
| search+generation wall ms | 184 | 151 |

Materialization reduced 87.63%, ratio 8.08x; gate <=20% met. This is a candidate-generation count, NOT RAM, FLOPs, energy or complete cost. All candidate evaluation counters unchanged. Single wall measurements not robust. Indexing eliminates impossible child-support combinations before AST construction; no new operators or target-specific solver dispatch. Fallback: unindexed bounded enumeration when support evidence is absent or insufficient; otherwise abstain if no verified result. This fallback is a proposed integration requirement, not integrated code.

## Next decision
Leave official frozen experiment unchanged until reviewed. Extend the general dependency-indexed generator to typed full grammar with nested fold/map and multiple viable variants, check candidate-set/order equivalence vs exhaustive enumeration on small cases, rerun official implementation check (c) only after separately authorized revised contract. Then run independently authored cross-semantic tasks and actual matched frontier/small-model baselines. No frontier claims from multiplication or random sample generalization. Full hardware costs UNKNOWN.