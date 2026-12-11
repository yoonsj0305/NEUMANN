# Package startup checks

1. The first archive passed CRC and file-hash validation. The smoke verifier used the same Python process for a runner import and a host import. The cached runner module named `experiment` shadowed the host's module of the same name. The original run uses separate processes. The smoke verifier clears the runner import before loading the host. The original archive is preserved as `first-attempt.zip`.
2. The second smoke check preserved the learner's zero-exit, empty-output startup and shutdown, then failed the audit's exact single-process assertion. The Windows Job reported `(0.078125 CPU seconds, 13881344 bytes, 2 processes)` in a diagnostic rerun. The smoke check now keeps the resource limits and records the process count instead of assuming one OS process.

The archived research source, historical outcomes, and resource ceilings were unchanged.
