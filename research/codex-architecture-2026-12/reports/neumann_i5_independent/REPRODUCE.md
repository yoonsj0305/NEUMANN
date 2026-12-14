# I5 independent evaluation reproduction

Extract the ZIP into an empty directory to preserve the workspace-relative paths. Use Windows Python 3.14. The bundle includes the 25 frozen worker modules, pinned options and comparator, original evaluator dependencies, and the sealed fixture used for this completed evaluation. Create new held-out fixtures for future independent assessments.

Use `BUNDLE_CONTENTS.sha256` to verify the archived files. Read `outputs/neumann_i5_independent/PROTOCOL.md` for the preregistered setup and `REPORT.md` in the same directory for the subsequent reliability finding. The incomplete startup attempt hit a Windows timer adapter error before search. Its diagnostic is recorded in the report. The original traceback files stay local because they contain machine-specific paths.

From the extracted root, the following commands verify setup and recompute scores from the preserved evidence. Use a disposable extraction because the scripts write their output files.

```powershell
python -B work/neumann_i5_independent/run.py preflight
python -B work/neumann_i5_independent/run.py negative-attestation
python -B work/neumann_i5_independent/summarize.py
python -B work/neumann_i5_independent/check_seen.py primary
python -B work/neumann_i5_independent/check_seen.py paired
```

For fresh scored execution, pass each of `i5`, `no-revision`, `no-memory` and `std-inc` to `run.py`. Time and committed memory are host-dependent. The original preregistered hidden-only score remains in `SUMMARY.json`. The final conclusions account for the observed-answer disagreements recorded in the `SEEN_CHECK` reports.
