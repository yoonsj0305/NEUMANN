#!/bin/bash
# resumable: finished jobs (json present) are skipped
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/diag; mkdir -p $O
s() { [ -f results/L3/phaseC/c5_diag_swap_x1.5.json ] || python3 l3pc_c5diag.py swap 1.5 > $O/D3.log 2>&1; }
d() { [ -f $O/D2_$2_$1.json ] || python3 l3pc_c5diag.py stream $1 $2 1.5 $O/D2_$2_$1.json > $O/D2_$2_$1.log 2>&1; }
p() { for c in C2c C5; do [ -f $O/D1_${c}_$1.json ] || python3 -m nsub.run $1 ML cpu $c $O/D1_${c}_$1.json > $O/D1_${c}_$1.log 2>&1 & done; wait; }
(s; d REL C2c) & (d REL C5; d REV C5) & wait
d REV C2c & wait
p REL; p REV
echo done
