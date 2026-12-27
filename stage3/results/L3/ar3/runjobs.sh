#!/bin/bash
# usage: runjobs.sh OUTDIR "set:arm set:arm ..."  (2 at a time)
OUT=$1; shift
mkdir -p $OUT
cd /home/claude/neumann/stage3
echo "$@" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'j={}; s=${j%%:*}; a=${j##*:}; python3 l3ar_harness.py $s $a '$OUT' > '$OUT'/${s}_${a}.log 2>&1'
