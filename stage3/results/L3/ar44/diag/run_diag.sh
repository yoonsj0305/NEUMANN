#!/bin/bash
# AR44 diagnosis (after the contract run, not a criterion): which layer of the C43 stack loses S7 tasks C29R solves.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar43a
O=results/L3/ar44/diag; mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do cp $f ${f/C29R_/${2}_}; done; }
r() { mk $O/st_$2 $2; [ -f $O/${1}_${2}.json ] || AR29_STORE=$O/st_$2 python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
(r S7 C39; r S7 C40c) & (r S7 C42b; r S7 C43) & wait
echo done
