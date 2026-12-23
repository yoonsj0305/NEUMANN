#!/bin/sh
# FAILEV driver. sh run.sh <stage> <problems> <out> <workers>.   Order: state, retry, judge stop, [other, success, longer], form, freeze, evaluate, judge verdict
set -e; export PYTHONHASHSEED=0; cd "$(dirname "$0")"; W=${FAILEV_WORLDS:-"H1 H2 H3 H4 H5 L1 L2 L4 L5 L6"}; mkdir -p "$3"
case $1 in
 success) W=$(for w in $W; do case $w in L*|D3) echo $w;; esac; done);;
esac
case $1 in
 evaluate) echo $W | tr ' ' '\n' | xargs -P"$4" -I{} python3 evaluate.py "$2" "$3" {};;
 *) echo $W | tr ' ' '\n' | xargs -P"$4" -I{} python3 learn.py $1 "$2" "$3" {};;
esac
