R5 reproduction

Keep the same layout with this directory under outputs/neumann_architecture_R5.
The report is RESULTS.txt. The frozen design is PROTOCOL.txt. The main results
are audit_result.json and run/predictions.json. compression_control.json is a
separate positive control produced after the frozen grid run.

Tested on Windows, Python 3.12.10. From the workspace root, create a workspace
virtual environment and install the versions in requirements.txt. Clone
https://github.com/ellisk42/ec to work/architecture_R5/dreamcoder and check out
cb0e63f5c33cd2de360b791038b0f5272750270e. The Python paths exercised here need
neither upstream submodules nor torch. Set PYTHONHASHSEED=0 for the same tie
ordering. Use only the original upstream source.

Run freeze.py --verify to check the primary commitment. Run baselines.py in a
fresh layout without a run directory. Run audit.py to audit the sealed output.
Run compression_control.py to reproduce the separate library positive control.
For an automatic repeat alongside the existing outputs, run reproduce.py with
the R1–R4 files still present. It writes to a fresh scratch directory and checks
the earlier R4 bundle manifest in addition to the repeated test.

The clean repeat uses the same upstream checkout and host. The independent
evaluator uses a separate implementation of the target functions.
