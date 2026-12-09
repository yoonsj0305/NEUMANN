NEUMANN Independent Chain Experiments (v1 and fresh-target follow-up v2)

Read REPORT.html or REPORT.txt first. Machine-readable findings: run_v1/report.json.
The follow-up findings are in v2/run_v2/report.json. The failed first attempt is
retained and must not be omitted when reporting this work.
Both predeclared overall gates failed. One bounded causal witness was observed
in v2; the overall learned-library condition lost more solutions than it gained.
Its AST matches the official reference after normalization. Separate hash-seed
replays and post-hoc template ablations are retained under v2/run_v2/.
The source benchmark is external, Apache-2.0; LICENSE is in upstream/.
Own experiment code is provided for inspection and reproduction.

The downloadable archive preserves this layout:
  outputs/neumann_chain/   frozen code, observations, reports, every run event
  work/chain_experiment/sealed/   original public dataset and scoring-only oracles

Reproduction (from the unpacked archive root, Python 3.12; no API keys):
  python -m pip install --target work/chain_experiment/deps absl-py==2.5.1
  python outputs/neumann_chain/freeze.py verify
  python outputs/neumann_chain/engine.py
  python outputs/neumann_chain/actor.py --out run_reproduction
  python outputs/neumann_chain/evaluate.py --run run_reproduction
  python outputs/neumann_chain/audit.py --run run_reproduction
  python outputs/neumann_chain/compare_reproduction.py run_reproduction

Follow-up v2 (same sources, 120 non-overlapping targets):
  python outputs/neumann_chain/freeze_v2.py verify
  python outputs/neumann_chain/engine_v2.py
  python outputs/neumann_chain/actor_v2.py --out run_reproduction_v2
  python outputs/neumann_chain/evaluate_v2.py --run run_reproduction_v2
For v2, compare v2/run_v2/predictions.json with
v2/run_reproduction_v2/predictions.json ignoring CPU fields, just as v1's
compare_reproduction.py does. audit_v2.py audits the original v2/run_v2 record.
To rebuild its observations: python outputs/neumann_chain/prepare_v2.py
The target selection automatically excludes all v1 target IDs.
To audit the single observed witness (does not change the primary report):
  python outputs/neumann_chain/verify_witness.py --tag extra_replay --ablate

Do not overwrite run_v1. Actor creates a NEW directory or refuses to run.
CPU timing varies with environment; decisions and work counts should reproduce.
Memory measurement is available on Windows and null on other platforms.

To independently rebuild observations from pinned external data:
  python outputs/neumann_chain/download_upstream.py targets
  python outputs/neumann_chain/prepare.py
This uses reference programs only in the benchmark custodian; actor.py never
reads the sealed directory. All arms receive exactly the same 15 labeled examples.

This experiment does not use or modify the existing NEUMANN GitHub checkout.
It tests an independently implemented, explicitly limited mechanism. The
full no-human failure diagnosis / new-representation invention hypothesis is
larger than this experiment. See every limitation in REPORT.txt.
