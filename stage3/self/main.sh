#!/bin/bash
cd "$(dirname "$0")"; for i in $(seq 1 10); do w=s$i; (./run.sh "D $w" 32 python3 cell.py D $PWD/worlds $w 25 run/D_$w.json > run/D_$w.txt) & (./run.sh "S $w" 32 python3 cell.py S $PWD/worlds $w 25 run/S_$w.json > run/S_$w.txt) & wait; done
