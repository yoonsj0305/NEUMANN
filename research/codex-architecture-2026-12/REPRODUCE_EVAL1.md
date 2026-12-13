# Reproducing the December 13 EVAL1 archive

The seven ZIPs preserve workspace-relative paths. Extract all seven into the same empty directory. Run commands from that directory with Windows Python 3.14. The frozen worker uses the Windows Job adapter included in the independent evaluation bundle. Reports distinguish this from the original Linux limits.

The bundles include the source and results of completed local evaluations, including failures, wrong submissions and UNKNOWN outcomes. The evaluator fixtures and seeds in this release are consumed. For a future independent test, create separate held-out material. No unspent external holdout is included.

The alternative-laws stage expects the original `z3-solver==5.5.0.0` Windows x64 package at `work/neumann_calculus_z3`. Supply the wheel separately, for example with `python -m pip install --target work/neumann_calculus_z3 z3-solver==5.5.0.0` on the original platform. Its expected source and DLL hashes are recorded in that study's `FREEZE.sha256`. Runtime installers and third-party binaries are not bundled.

Use a disposable extraction for verification and replays so that the published byte-level receipts remain intact. In each study, read `PROTOCOL.md` for the scope and the matching code under `work/neumann_eval1_*` for execution. `aggregate.py` in the first study and `summarize.py` in the later studies check or re-aggregate the preserved run files. The path audit also times repeated operations when its summary is regenerated, so some CPU fields will differ across machines.

To inspect the original evidence, each ZIP also contains `BUNDLE_CONTENTS.sha256`, listing every archived source and evidence file. `RAW_RUNS.sha256` inside individual studies uses the paths described in the corresponding evaluator. Some are relative to the study's `runs` directory and others to the extracted workspace.
