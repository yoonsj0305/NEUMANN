NEUMANN 1 Architecture First — A0 foundations and calibration

Read REPORT.html / REPORT.txt, then FOUNDATIONS.txt and DECISIONS.txt.
MATHEMATICAL_AUDIT.txt explains why passing finite recursive-discovery tests
does not establish a novel or self-invented learning architecture.

Python3.12, standard library only. No model weights, external APIs or installs.
Archive layout:
  outputs/neumann_architecture_first/  code, definitions, programs and records
  work/architecture_first/worlds_A0.json  synthetic reference worlds, custodian only

From the unpacked archive root:
  python outputs/neumann_architecture_first/freeze.py verify
  python outputs/neumann_architecture_first/kernel.py
  python outputs/neumann_architecture_first/audit.py
  python outputs/neumann_architecture_first/replay.py
The replay uses a new work/architecture_first/replay/ directory and refuses to
overwrite it. It compares every decision, query and graph certificate.

To regenerate everything independently, use a fresh directory and copy the code
there preserving outputs/ and work/ layout. Then run worlds.py and experiment.py.
They refuse to overwrite original worlds/results. The frozen salt selects worlds.

Important:
- A0 is a measurement control, not an admitted new architecture.
- Old NEUMANN code, GitHub contracts and earlier experiments were not changed.
- A workspace research rule now freezes NEUMANN optimization and requires
  architecture hypotheses, prior-art distinction and independent falsification.
- Query access, the finite relation grammar and graph compiler are supplied.
- Synthetic known-compositional families have deliberately induced dependencies.
- Independently checked predictions means a separate verification procedure,
  not external third-party authorship or an independent lab replication.
- A1 remains an open architecture question, not an implemented achievement.
