NEUMANN Architecture R1 — reproducible evidence, not a completed intelligence claim

Read REPORT.html / REPORT.txt and RESEARCH_DECISIONS_KO.txt first.
RESEARCH_STATE.json records the continuation state and precise constructive gap.
All Q1-Q7 global goals remain OPEN. Refuted restricted claims are in CLAIMS.json.
No existing engine optimization or remote GitHub/code change was performed.

Python3.12, standard library only. No model API, weights or extra install needed.
Archive layout:
  outputs/neumann_architecture_R1/  scripts, protocols, results, original snapshots
  work/architecture_R1/quotient_worlds.json  synthetic H1 custodian data

Safe read-only integrity checks from the unpacked archive root:
  python outputs/neumann_architecture_R1/freeze.py verify
  python outputs/neumann_architecture_R1/freeze_H1.py verify
  python outputs/neumann_architecture_R1/freeze_H2.py verify
  python outputs/neumann_architecture_R1/freeze_causal.py verify

Additional artifact checks:
  python outputs/neumann_architecture_R1/integrity_audit.py
This writes integrity_audit.json, checking frozen hashes, Git blobs, original
record hashes, result consistency and local report links. It is not another
scientific trial. package.py builds the ZIP and verifies all manifest hashes/CRC.

Original LOOP-0 audit:
  upstream/ contains pinned results and normalized text snapshots.
  upstream/raw/ contains byte-identical Git-blob-verified original source/docs.
  provenance_audit.json shows AST/data identity and text-byte differences.
  loop0_audit.json reproduces original arithmetic and the post-hoc paired endpoint.
  replay_Lw1/ contains real captured programs, inventories and independent counterexamples.

To rerun expensive L/w1 or H1/H2, work in a fresh copy preserving the archive
layout. Keep original result directories as evidence. The scripts refuse to
overwrite replay_Lw1/, H1/, H2/, worlds files and hash commitments. Copy original
results to a separate review location before using a clean reproduction copy.
L/w1 took about250CPU seconds here; do not interpret new timing as a speed claim.
The old full F3M suite was NOT rerun. Two corresponding short baseline successes
were rerun to confirm the same original-domain failures.

Main reproduction scripts (fresh directories/results only):
  replay_loop0.py, validate_replay.py, verify_counterexamples.py
  quotient_worlds.py, quotient_experiment.py, audit_H1.py
  certified_experiment.py, audit_H2.py
  causal_controls.py (post-hoc interventions and equally informed controls)
  contract_grounding.py (finite witnesses, not an empirical undecidability proof)
Analytic finite checks:
  semantic_obstructions.py, representation_equivalence.py, information_bound.py,
  check_finite_proofs.py, size_is_not_complexity.py, epistemic_effects.py

Do not omit qualifications:
- Raw finite-holdout success is preserved, not rewritten as a universal theorem.
- Same solved count and same solved task set are different endpoints.
- Random control follows its own success trajectory, not L's exact size trajectory.
- H1 knows context labels and a nested family prior; exact universal checking
  erases its oracle-label savings, and it loses some accuracy before checking.
- H2 knows complete finite carrier/type/effect contracts and only removes an
  outer computation. It does not solve its hard opaque subproblems.
- Independent verification here means separate checking, not a third-party lab.
- Mathematical arguments are explicit but not all-cardinality Lean/Coq proofs.
- Source observations, oracle calls, DSL calls and CPU are distinct resource axes.
- Codex's research/design work is not a self-discovered NEUMANN architecture.
- H1 structure content has a restricted causal benefit, but conventional profile
  grouping matches all its predictions and observation costs. Conventional finite
  abstract interpretation matches H2 proof/admission outcomes. Neither measured
  gain distinguishes these prototypes from the equally informed existing controls.
