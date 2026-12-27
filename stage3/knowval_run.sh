#!/bin/sh
# KNOWVAL main test. Run in stage3/ after results/L3/KNOWVAL_CONTRACT.md and these programs are committed (frozen).
#   sh knowval_run.sh        every step in order; a failed step stops everything; finished files are kept, never overwritten
set -eu
export PYTHONHASHSEED=0
OUT=results/L3/knowval; RUNS=$OUT/runs; CPU=$OUT/cpu; REF=${REF:-/tmp/knowval_ref}; LOG=$OUT/run.log
SEC=${SEC:-20}; N=${N:-30}          # contract values; other values only for a dry run on mock data
S="LINK1 LINK2 LINK3 LINK4 LINK5 NAT1 NAT2 NAT3 NAT4 NAT5"
step() { echo "$(date '+%F %T') $*"; echo "$(date '+%F %T') $*" >> $LOG; }
stop() { step "STOP: $*"; exit 1; }
count() { n=$(ls $1 2>/dev/null | wc -l); [ "$n" -eq "$2" ] || stop "$n files instead of $2 ($1)"; }
mkdir -p $RUNS $CPU $REF
step "0 frozen files"; sha256sum -c KNOWVAL_SHA256SUMS >> $LOG 2>&1 || stop "a frozen file differs"
[ -f results/L3/sep/cpu/cpu_judgment.json ] || stop "the CPU repeats of the separation test are not finished"
step "1 engine side: diagnosis and engine arms, 2 workers"
for c in C2c C5; do for f in 0.15 1; do for s in $S; do echo "$s $c $f 1 $RUNS"; done; done; for f in 0.05 0.5 4; do for s in $S; do echo "$s $c $f 0 $RUNS"; done; done; done > $OUT/jobs1.txt
xargs -P 2 -L 1 python3 knowval_test.py < $OUT/jobs1.txt >> $LOG 2>&1 || stop "an engine run failed"
count "$RUNS/*_C2c_*.json" 50; count "$RUNS/*_C5_*.json" 50
step "2 judge side: related items only (diagnosis for K4)"
for c in C2c C5; do for s in $S; do echo "main $s $c $RUNS"; done; done > $OUT/jobs2.txt
xargs -P 2 -L 1 python3 knowval_rel.py < $OUT/jobs2.txt >> $LOG 2>&1 || stop "a related-only run failed"
count "$RUNS/REL_*.json" 20
step "3 gates"; tar xzf results/L3/sep/runs.tar.gz -C $REF; python3 knowval_gate.py main $RUNS $REF/runs >> $LOG 2>&1 || stop "a gate failed"
step "4 judgment: C-4 decides, C-5 is recorded"
python3 knowval_judge.py main $RUNS C2c > $OUT/judgment_C4.txt; python3 knowval_judge.py main $RUNS C5 > $OUT/record_C5.txt; grep -E "^criteria|^met|^verdict|^validity" $OUT/judgment_C4.txt
step "5 real CPU, alone on the machine"; python3 knowval_cpu.py run main $CPU $SEC $N >> $LOG 2>&1; count "$CPU/CPU_*.json" 15; python3 knowval_cpu.py judge main $CPU > $OUT/cpu_judgment.txt; cat $OUT/cpu_judgment.txt
step "finished"
