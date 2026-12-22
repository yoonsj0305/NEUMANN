#!/bin/sh
# Main run of the ABS study (results/L3/ABS_CONTRACT.md). Run in stage3/ after the contract and these programs are committed.
#   sh abs_main.sh <hash of the frozen commit>
set -eu
export PYTHONHASHSEED=0
OUT=results/L3/abs; LOG=$OUT/run.log; E=E1,E2,E3,E4,E5
ALL=W1,U1,E1,W2,W3,W4,W5,W6,W7,W8,W9,W10,U2,U3,U4,U5,U6,U7,U8,U9,U10,E2,E3,E4,E5
step() { echo "$(date '+%F %T') $*"; echo "$(date '+%F %T') $*" >> $LOG; }
stop() { step "STOP: $*"; exit 1; }
step "0 frozen files"; sha256sum -c ABS_SHA256SUMS >> $LOG 2>&1 || stop "a frozen file differs"
git merge-base --is-ancestor "$1" HEAD || stop "not a commit of this branch"
step "1 sealed groups from the hash $1"; [ -f $OUT/truth.json ] || python3 abs_world.py seal "$1" >> $LOG 2>&1 || stop "sealing failed"
sha256sum $OUT/fit.json $OUT/truth.json | tee -a $LOG
[ "${2:-}" = seal ] && exit 0
step "2 learning streams"; python3 abs_run.py all - $ALL 2 learn >> $LOG 2>&1 || stop "a learning run failed"
step "3 small scale: one group of each kind, then the gates"; python3 abs_run.py all - W1,U1,E1 2 >> $LOG 2>&1 || stop "an evaluation failed"
python3 abs_gate.py - W1,U1,E1 >> $LOG 2>&1 || stop "a gate failed"
step "4 all groups"; python3 abs_run.py all - $ALL 2 >> $LOG 2>&1 || stop "an evaluation failed"
step "5 record: long external stream"; python3 abs_run.py long - $E >> $LOG 2>&1 || stop "the long stream failed"
step "6 gates"; python3 abs_gate.py - $ALL >> $LOG 2>&1 || stop "a gate failed"
step "7 judgment and independent recount"; python3 abs_judge.py - $OUT/judgment.json > $OUT/judgment.txt; python3 abs_recount.py - $OUT/judgment.json >> $LOG 2>&1 || stop "the recount differs"
grep VERDICT $OUT/judgment.txt; step "finished"
