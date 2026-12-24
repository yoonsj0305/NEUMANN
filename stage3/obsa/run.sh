#!/bin/bash
# run.sh <freeze commit> <work folder>
set -e; H=$(cd $(dirname $0); pwd); mkdir -p $2; W=$(cd $2; pwd); A=/tmp/col/all.txt; cd $H; date +"%T start" >> $W/progress.txt
python3 draw.py $A OBSA-$1 /home/claude/col1_run/ids $W > $W/draw.log; sha256sum $W/ids $W/ids4 $A /home/claude/nf1_run/run > $W/hashes.txt
python3 obs.py $A $W/ids $W/s1.json 1 ask; date +"%T 1 s" >> $W/progress.txt; python3 obs.py $A $W/ids4 $W/s4.json 4 ask; date +"%T 4 s" >> $W/progress.txt
for h in rand chosen; do rm -f $W/$h.0 $W/$h.1; for p in 0 1; do python3 lists.py $h $p $W/$h.$p & done; wait; done; date +"%T lists" >> $W/progress.txt; python3 verdict.py $A $W > $W/verdict.txt; date +"%T done" >> $W/progress.txt
