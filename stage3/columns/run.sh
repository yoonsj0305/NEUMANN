#!/bin/bash
# run.sh <freeze commit> <work folder>
set -e; H=$(cd $(dirname $0); pwd); mkdir -p $2; cd $2; A=/tmp/col/all.txt; g++ -O3 -march=native -std=c++17 -o col $H/col.cpp
python3 $H/targets.py $A COL1-$1 3000 fresh ids > draw.log; sha256sum ids $A col > hashes.txt
for k in 8 6 4 2 0; do ./col $A ids $k 1 k$k.out 2>> store.log; done; ./col $A ids 0 2 m2.out 2>> store.log; date +"%T memory" >> progress.txt
$H/struct.sh $A $PWD/ids $PWD/s.out; date +"%T structure" >> progress.txt; python3 $H/verdict.py $A s.out . > verdict.txt; date +"%T done" >> progress.txt
