# Learned relational states: original ARC2 capability diagnostic · 2026-12-01
## Decision
No additional exact original task solved. Do not promote this learned engine. Q7 remains OPEN. New actual experiment, not a replay of PR868's fixed-feature compiler. The current learned architecture has not demonstrated even exact training fit on the supported cohort, much less frontier parity. Do not infer all learned or recurrent representations are impossible.
## Protocol
Frozen code 25621ca0822c5e6175b2a2ed60b094108543ff2d; prediction head d71090f2af750564e721d26f33231f8ec09c4537. Same 24 publicly opened ARC2 tasks registered by PR868; original ARC2 SHA f3283f727488ad98fe575ea6a5ac981e4a188e49. No target gold passed to solver; full JSON retrieved by harness, so not independent cryptographic isolation. All predictions committed before scoring in subsequent calls. One fixed initialization, 120 full-batch Adam steps per task, no post-score tuning. Both arms use learned 8-channel states, token and coordinate embedding, shared self matrix, 3 recurrent updates, 10-class output; relational arm adds 7 learned diagonal relation weights per channel (4 directional, row/column/global means). No task ID or task-specific solver. 330 stored parameters, active 274 local / 330 relational. Shape-changing train examples unsupported by architecture, counted as unsolved in the full denominator. No claim of new primitive invention, cross-task learning, frontier-grade performance, or deployment.
## Actual results
| Measure | Local neural | Recurrent relational |
| --- | ---: | ---: |
| Original exact tasks | 0/24 | 0/24 |
| Executed / unsupported | 15 / 9 | 15 / 9 |
| Exact train fits on executed tasks | 0/15 | 0/15 |
| Train cell matches | 11,309/12,627 | 11,254/12,627 |
| Test cell matches (executed) | 8,271/12,766 | 7,270/12,766 |
| Exact test outputs (executed) | 0/27 | 0/27 |
| Total optimizer steps | 1,800 | 1,800 |
| Training recurrent cell updates (forward positions, not FLOPs) | 4,545,720 | 4,545,720 |
| Measured sum JS wall ms | 95,388 | 188,287 |
No extra solve over PR868 (0/24); preregistered development gate failed. Backpropagation is handwritten; no independent finite-difference gradient audit, multi-seed run, capacity sweep or external CI. Thus cannot distinguish insufficient optimization from insufficient capacity on these data. Fixed graph relations and fixed shape restrict representability. Cell accuracy is descriptive, not reasoning correctness; includes background. Both arms fail exact training fit. No paid calls, GPU or frontier teacher used. Timings are runtime-specific and exclude connector fetch, storage, scoring and hardware telemetry; no whole-system cost claim.
## Same-ID external historical comparison
ARC Prize published GPT-5.6 Max / Low per-task marks, https://arcprize.org/results/openai-gpt-5-6 (public eval table). Manual transcription of marks for the already registered 24 IDs retained in summary.json: Max 22/24, Low 10/24, Max succeeds/Low fails 13/24; NEUMANN 0/13 on that subset. This is an effort-gap diagnostic, not the frozen Q7 small-vs-frontier admission. Same model at different effort, no new actual provider execution, raw model outputs not retrieved, external scoring convention may differ from strict single-output all-test exact criterion. No cost comparisons. Model pair must be fixed and independently verified original-task scores obtained before real Q7. Public data already opened; no fresh claim.
## Research choice
Do not repeatedly scale this 330-parameter fixed-topology model on these opened tasks. Before any next trial, verify gradients and exact fit in a bounded control, separate shape/representation/optimization failure, and choose a learned representation/program proposal mechanism that can express variable-size output and compositional state. These are hypotheses, not implemented changes. A genuinely independent held-out set and frozen real small/frontier pair are necessary. This experiment deliberately isolates a small hypothesis test from active EXT-1; no changes to official code/contracts or stage3/a. All first predictions, weights, loss samples and scores are preserved.
