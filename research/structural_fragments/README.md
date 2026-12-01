# Structural fragment discovery and source-induced coordinate synthesis (2026-12-01)

## Decision
Two development iterations completed. Scoped external problem-solving gain, but full admission gate FAIL. Q3/Q6/Q7 remain OPEN. No production integration or automatic merge.

## Iteration 1: source-certified composition and indexed joining
Predeclared contract 4605b383dd29b93fd0a3ec4946c1c09225c225fd; core 56b6bafecbf897d29fee596ca81b2b5cf50e35ec. 64 source episodes: first two few-shot examples in each of first16 NONE rows per domain. No test_problem reference solution supplied. Frozen PR876 solver induced source programs from all but final observation; separate final observation checked. 19 check passes,10 check failures,35 no fits. Three callable AST wrappers admitted (all arguments used, >=3 nodes, deduplicated), source_library.json at 54fdb82adad2fa1981cb86b0f689bbe9998d88f0. Checks are small finite samples, not proofs of general correctness.
Same cap6, beam64. Original30k vs stronger60k vs original30k then indexed30k on source abstention, with/without source library. Indexed uses typed applicability, fragment support, exact prefix/suffix semantic-vector joins. No benchmark dispatch or new primitive. 
| Cohort | original30k | stronger60k | indexed | indexed+library |
|---|---:|---:|---:|---:|
| NONE prior32 |9|12|9|9|
| COMPOSE_DIFFERENT_CONCEPTS new32 |4|5|6|6|
New indexed text gains two (indices0,14), numeric loss relative to stronger60k (index12). No learned macro called in any target solution, so no library-specific causal residual. Gate FAIL. All 64 predictions frozen at 6ab7cf1ab0779e219cc0c65d4fba1e1497fa3810, scores at 3865a1e6f68ec5119894f83a415e5333fa2986e2.

## Iteration 2: source-aligned structural coordinates
Adaptive development following first iteration. Contract 8a29178cef2a6768d4392569b4c77f2688c44c77, core 50b7dbc1672b3c12e5183deb8c47ca328f8fd669 frozen before fresh split fetch. No new benchmark-specific operations. Developer supplied shared executable span scaffold (boundary descriptors, literal/typed predicate occurrences, relative offsets, identity-default atom substitution and concatenative program grammar); coordinate choices, substitution relations, and common output paths induced at runtime from observations only. Existing scalar/lift operations reused. Finite source checks enforce exact fit. No learned proposal weights; not open-ended primitive invention. Source atom constants and all candidate paths derived only from observed source outputs. Selection cannot see target inputs or labels. Interpreter executes one program on target after selection. Uses 96 anchors/input max, six fragments max, finite beam and 30k counted work units for span. Anchor compilation and skipped checks separately counted; counters not equivalent to FLOPs.
Two smoke tests (string digit extraction and numeric scaling) passed before external evaluation; developer-authored diagnostic, not independent evidence.
Dataset: Shi et al., ExeDec: Execution Decomposition for Compositional Generalization in Neural Program Synthesis, ICLR 2024, google-deepmind/exedec at ef046ce2cc3fcd024e32f5dfe00e69700dac82ed. First16 rows per split/domain; all but final I/O example source, final heldout. NONE and COMPOSE_DIFFERENT_CONCEPTS (64 tasks) already observed and adaptive; SWITCH_CONCEPT_ORDER (32) newly fetched after freeze. Public task provenance not a guarantee of global novelty. Not official ExeDec evaluation protocol, no reference programs/few-shot examples given to target solver. Predictions frozen at 429deb0bd29c06e9bb9d1880a8ffb44211d84cc8, scored at 8d9e86a415c1316fd182103e3b5253706c3f5a1e.
| Cohort | strong60k | strong90k | span30k | hybrid |
|---|---:|---:|---:|---:|
| NONE numeric |10|10|7|10|
| NONE text |2|2|7|7|
| COMPOSE numeric |5|5|3|5|
| COMPOSE text |0|1|6|6|
| SWITCH numeric (fresh) |6|6|4|6|
| SWITCH text (fresh) |0|1|3|3|
| Total /96 |23|25|30|37|
Hybrid executes strong60k then span30k only on source abstention; fixed routing, no gold-based selection. 12 gained,0 lost against strong90k; all 12 are text tasks. Prior indexed exact15/64 retained and +13 =>28/64; strong90k18/64. Fresh exact9/32 vs strong90k7/32, +2 text and no loss; numeric unchanged6/16. Full gate requires >=2 fresh gains per domain, FAIL. This is not frontier-level generality. No macro-specific gain, no autonomous primitive invention admission.
Timing (connector V8 single-run wall sums): strong90k 29.352s, hybrid57.545s (standalone span computed separately for ablation, not charged to hybrid when not selected). Thus no speed advantage. Work totals strong90k 5,425,578 AST candidate evaluations; hybrid4,884,542 mixed units (AST evaluations plus span vector/pair/transition checks). Work counters differ semantically and omit anchor compilation cost; no equal-compute or 10x cost claim.
## Failure census
failure_audit.json at b8c5c2bfbb6de71ebb8a2e8bb0ee6f9604b49229: 37 exact,31 source-fit wrong heldout,20 no fit work cap,8 no fit in bounded relation search without reaching work cap. No-fit does not prove nonrepresentability; source-fit error does not prove insufficient information. Fresh: nine exact; numeric gain absent. Full 96 per-task IDs, programs, costs and failure classes retained. Prior indexed exact cases preserved. Source-only evidence selection, failure-directed representation invention and independent learned policy remain unsolved. Do not tune on this holdout or claim Q3/Q6/Q7.
No strongest independently implemented specialist, matched frontier model or hardware energy comparison. No main engine integration, CI, independent third-party rerun or official EXT1 evaluation. Development branch stacks on PR876. Next meaningful test: use independent-author unrelated semantic families with common learned invention policy; eliminate first-source-fit acceptance via evidence-discriminated hypothesis ranking, and test new abstraction acquisition against matched-information specialist, without adding per-family solvers. Preserve validated existing paths.
