NEUMANN R4 boundary study: read REPORT.html/REPORT.txt, PROOFS.txt, CLAIMS.json.
No new architecture was implemented/admitted; the tested fixed-menu limit is
already crossed by conventional black-box test generation. Q1-Q7 remain OPEN.

Python standard library only. Frozen sources/protocol: freeze.json.
Sources are frozen BEFORE computed exhaustive outcomes; this is a complete
known-family boundary check, not an externally blinded task benchmark.

Read-only check:
  python outputs/neumann_architecture_R4/freeze.py verify

Clean standalone reproduction:
  python outputs/neumann_architecture_R4/reproduce.py
Creates a new work/architecture_R4/clean_reproduction directory, copies only
the frozen core plus the needed original R3 observations, and checks identical
raw histories and all non-timing results. Each complete target phase is timed
through serialization with timed_run.py. It refuses an existing reproduction
directory and preserves archived reports. Use a fresh extraction to repeat.

Evidence:
  r3_optimality_audit.json      native640 vs recorded651 scope correction
  run/pairs.json               all32640 pairs and ALL charged native test logs
  run/summary.json             menu failures, equivalent pairs, work counters
  run/delay_witnesses.json     invocation/native-action/output-bit costs
  run/commitment.json          pre-audit result hashes
  audit_result.json            separate partition-refinement and trace audit
  PROOFS.txt                   observability, horizon and simulation arguments
  RESEARCH_STATE.json          continuation conditions without new modules

The question generator receives only two reset/step wrappers and the disclosed
2-state bound. Validators see full models. Product BFS is NOT an equal-data
black-box learner; no learning speed comparison is made. No free L* equivalence
teacher, hidden counterexample oracle, physical group sensor or domain transfer.
Code deletion retains raw transcripts, so reconstruction is explicitly allowed.
Same author/machine independent checker, not a different lab.

For reruns use a fresh layout preserving outputs/ and work/. Primary run/
directories refuse overwrite. Keep all earlier outcomes and freezes unchanged.
No old engine, search budget, memory/cache, scheduling or benchmark optimization.
No external model API, GitHub write or publication.
