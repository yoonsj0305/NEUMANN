# Reproduction
From the GitHub audit branch clone at repository root, set `A=research/growth-retention-audit-20261220`. In a disposable checkout:
```sh
mkdir -p "$A/frozen"
git archive 9a32e9dd stage3 | tar -x -C "$A/frozen"
cd "$A"
sha256sum -c audit/FROZEN_SHA256.txt
python audit/historical.py
# Original recorded runs can be scored independently without running solver:
python audit/score.py
# To repeat the fixed-budget experiment, in a fresh copy move recorded audit/runs
# to audit/runs_original first. Preserve that data, do not overwrite it.
mv audit/runs audit/runs_original
mkdir -p audit/runs
for a in KEEP RESET STD HUMAN; do python -B audit/replay.py "$a" > "audit/runs/$a.log" 2>&1 & done
wait
python -B audit/score.py
```
Time-based search budgets can result in a different exact solution set on other hardware; compare resources and record environment. Local prereg freeze manifest: c60fbe8b88d9771f1ce96a70de00ce85eb09cf58; remote audit contract commit 4322470a485c4805194161f76e31599b416728ee was created after launch, but before final results. Note that the original source file hashes in FROZEN_SHA256 describe the files actually imported or read, not every source file in stage3.
