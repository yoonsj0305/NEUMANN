#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/diag; mkdir -p $O
p() { for c in C2c C5; do [ -f $O/D1_${c}_$1.json ] || python3 -m nsub.run $1 ML cpu $c $O/D1_${c}_$1.json > $O/D1_${c}_$1.log 2>&1 & done; wait; }
d() { for c in C2c C5; do [ -f $O/D2_${c}_$1.json ] || python3 l3pc_c5diag.py stream $1 $c 1.5 $O/D2_${c}_$1.json > $O/D2_${c}_$1.log 2>&1 & done; wait; }
p REL; p REV
python3 l3pc_c5diag.py swap 1.5 > $O/D3.log 2>&1 
d REL; d REV
echo done
