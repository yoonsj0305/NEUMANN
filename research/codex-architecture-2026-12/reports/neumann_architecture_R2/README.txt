NEUMANN R2 | read REPORT.html or REPORT.txt first
The North Star remains OPEN. The tested K prototype's novelty is REJECTED.
This archive also preserves the full R1 evidence under outputs/ and its world
data under work/. The original R1 ZIP is included for convenient separate review.

Python3.12+ syntax, standard library only; R2 was executed with Python3.14.8.
No model API or packages required. Other Python versions were not replay-tested.
Primary frozen sources/protocol: freeze.json. Predictions were written and
hashed before audit.py accessed custodian truth. Never overwrite those records.

Read-only source integrity:
  python outputs/neumann_architecture_R2/freeze.py verify
  python outputs/neumann_architecture_R2/freeze_posthoc.py verify

Standalone clean reproduction:
  python outputs/neumann_architecture_R2/reproduce.py
It creates a NEW work/architecture_R2/clean_reproduction directory, copies the
frozen core, generates identical worlds, reruns all six arms and independent
audit, and compares every non-timing field. It refuses to overwrite an existing
reproduction directory. The already completed reproduction is recorded in
clean_reproduction.json. Use a fresh extracted copy/layout to repeat it.
New runs write work/architecture_R2/clean_reproduction/reproduction_result.json
and preserve the archived clean_reproduction.json. Only this delivery wrapper
path was adjusted after its first successful run; no frozen experiment changed.

To rerun primary experiments, use a fresh extracted copy preserving layout,
keeping original results elsewhere for review. worlds.py refuses an existing
worlds.json; experiment.py refuses an existing run/ directory. Do not silently
delete prior outcomes or overwrite freezes. The source can be inspected without
executing any script. No original engine or remote repository was modified.

Evidence entry points:
  PROTOCOL.txt                  prespecified design and assumptions
  run/summary.json              work vectors, limited timing, learned rule
  run/predictions.json          frozen predictions and per-task costs
  run/discoveries.json          P,C,G,E and complete grounded finite traces
  run/world_records.json        final proof/knowledge DAG records
  audit_result.json             independent semantic/counterexample audit
  analysis.json                 derived counts, short missed-condition witnesses
  contract_obstruction.json     exact-summary compositional ambiguity
  retention_audit.json          A/B/C stripped-field replay
  clean_reproduction.json       fresh-copy deterministic reproduction
  portable_delivery_check.json ZIP extraction, R1 access and rerun check
  environment.json             actual interpreter/locale used
  CLAIMS.json, PROOFS.txt        scoped claims, proofs and remaining OPEN goals
  MEASUREMENT_NOTES.txt          limitations and post-outcome clarifications
  COST_AUDIT.txt                 counters are not one full-cost unit
  RESEARCH_STATE.json            continuation state and rejection criteria

Primary source snapshots are frozen; explanatory scripts written later are
clearly post-hoc. Independent means separately implemented checking, not a
different author/lab. Full-domain finite facts, purity/stability and a logical
foundation are supplied; none was autonomously established by this prototype.
