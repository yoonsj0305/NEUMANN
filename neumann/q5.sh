#!/bin/bash
cd "$(dirname "$0")"
b(){ ./run.sh bench python3 -W ignore bench.py $1 $2 1,2,3 >> run/log_bench.txt 2>&1; }
( b ten 20; b ten2 30; b hanoi 40; b cant 40; b power33 5; b oberrhein 20; ./run.sh cycle python3 -W ignore cycle.py 24 10 > run/log_cycle.txt 2>&1; ./run.sh why python3 -W ignore why_big.py > run/log_why_big.txt 2>&1; touch run/q5a ) &
( b ten_all 20; b newyork 40; b hanoi_all 40; b big 60; ./run.sh safe python3 -W ignore safe.py ten2 40 1,2,3 2 > run/log_safe.txt 2>&1; ./run.sh principles python3 -W ignore principles.py > run/log_principles.txt 2>&1; for p in hanoi newyork ten_all; do ./run.sh rethink python3 -W ignore rethink.py $p 12 >> run/log_rethink.txt 2>&1; done; touch run/q5b ) &
wait
