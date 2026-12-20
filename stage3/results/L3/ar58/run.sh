#!/bin/bash
cd /home/claude/neumann/stage3
O=results/L3/ar58/runs
r() { [ -f $O/${1}_${2}.json ] || python3 l3p1.py run $1 $2 $O > $O/${1}_${2}.log 2>&1; }
(r REL ML; r REL STD; r REL FIX; r REL HUMAN; r UNREL ML; r UNREL STD) &
(r REL NOLAYER; r REL MLREMOVE; r REV ML; r REV STD; r REV FIX; r UNREL FIX) &
wait; echo done
