# Frontier capability: relational clause and symmetry induction diagnostic (2026-12-01)

## Decision
Both preregistered original-task capability gates FAIL. Do not promote either engine. The source-only collision audit identifies two distinct limits: fixed observation radius cannot represent some source outputs even with an arbitrary deterministic decoder, and widening the observation makes most changed-cell signatures novel across demonstrations. No new original ARC2 task solved. Q3/Q6/Q7 remain open. Do not continue widening fixed patches or add per-task predicates to chase this cohort.

## Reproducible scope
Same 24 original ARC-AGI-2 public evaluation tasks and source commit f3283f727488ad98fe575ea6a5ac981e4a188e49 as PR869. This is a previously opened regression cohort, not fresh held-out evidence. Source code and contract frozen before each run: 4661faec6bb1f9c422dc496cbf0953f363fa9f05 and 86c5c98b12128f9d9db2d4139ba64d305b9ff014. All predictions committed before scoring: cf1956fae3aff649bcc64392ee19ae864eca7f20 and 07708d425ba0e1c28be4eaff553926b64eec4123. V8 connector runtime actually executed each frozen function. To reproduce locally, import induce.cjs or orbit.cjs and call induce({train:original.train,test:original.test.map(p=>({input:p.input}))},radius), then compare returned chosen[i].grid with original test output, counting null or unsupported as failures. Node CLI, CI and Python runtime integration not tested. Harness retrieves full JSON but passes no test outputs into solver; no independent cryptographic isolation. No teacher or paid inference, no target-specific routing. Code is a development-only grid representation, not a universal invented representation.

## Experiment 1: sparse relational edits
Learn conjunctions of relative input-coordinate equality/inequality tests by bounded beam search, covering changed cells without contradicting source labels. Default identity. Fixed caps: radius1 or radius4, 12 clauses per label, at most 4 literals, 96 atom pool, beam6; fit raw and palette-rank modes, choose by source fit and source leave-one-demonstration-out (LOO). Predict only if every source demonstration is exactly fitted. No shape-changing support.

## Experiment 2: symmetry quotient
Canonicalize each input patch under D4 geometric orientations, use the identical radius4 learner and limits. Fixed D4 supplied by developer, not invented. This is a separate, post-first-result development hypothesis, not independent validation.

| Metric | Local radius1 | Wide radius4 | D4 quotient radius4 |
|---|---:|---:|---:|
| Original exact tasks | 0/24 | 0/24 | 0/24 |
| Source-exact tasks / submitted | 1 | 4 | 3 |
| Unsupported shape | 9 | 9 | 9 |
| Changed source cells correct | 404/1676 | 491/1676 | 488/1676 |
| Exact LOO demonstrations (source-exact only) | 0 | 0 | 0 |
| Bitset intersections | 1266490 | 1771644 | 1824296 |
| Clause trials | 578247 | 450336 | 480198 |
| Sum measured V8 wall ms | 11417 | 12738 | 14387 |

Prior PR869 historical GPT-5.6 Max 22/24, Low 10/24, effort-gap 13/24. All new arms recover 0/13. Historical external model marks not freshly executed, not a small vs frontier model pair; no matched complete costs. On a single output, task 135a2760 radius4 813/841 correct versus radius1 754/841; neither exact. Do not use background-dominated cell accuracy as capability. Both gates fail; no integration.

## Source-only representation ceiling (post-result diagnosis)
ceiling.cjs frozen c6418e6deebc6e29af72316adc0cecbce39c8819; all 15 supported originals, 12627 source cells, 1676 edited cells. Group identical full patch signatures within each task; minimum empirical deterministic prediction errors sum over groups (group size minus largest label count). A nonzero lower bound is exact for the declared patch-to-label representation, not for all possible reasoning systems. D4 canonical ordering differs from orbit.cjs but group equivalence is identical. Rank labels are relative to each input palette; both raw and rank variants analyzed. LOO unseen signatures are coverage evidence, not an impossibility proof for compositional generalization.

| Representation | tasks with collisions in both raw/rank | raw unavoidable source errors | raw changed cells with unseen full signature under LOO |
|---|---:|---:|---:|
| radius1 | 13/15 | 849 | 875/1676 |
| radius4 | 6/15 | 271 | 1338/1676 |
| D4 radius4 | 9/15 | 311 | 1230/1676 |

For radius4, 9 tasks have no collision in raw or rank, but the bounded learner exactly fits only 4. This does not prove pure optimization failure: class restriction and search caps are also possible. Increased context improves empirical representability but fragments cross-demonstration coverage. The D4 assumption introduces additional collisions on directional tasks. On all 4 source-exact radius4 tasks, LOO exact is zero. This is direct evidence against source fit alone as an admission gate.

## Development decision
Use an observation -> collision/coverage witness -> propose revised latent representation -> independent source cross-demonstration validation -> target execution loop. Keep existing clauses as diagnostic comparators, not mainline. Next capability hypothesis must learn nonlocal entity bindings or relational partitions from raw observations and induce executable operations over those bindings with no per-task AST extensions. Include variable cardinality/shape as a required output contract; require source cross-demonstration predictive validity before selecting representation and an unchanged core on independent-author unrelated original tasks. If insufficient evidence, abstain or use an independently verified baseline; no claim that this degraded mode is implemented here. All full resource costs UNKNOWN; no 10x or frontier claim.