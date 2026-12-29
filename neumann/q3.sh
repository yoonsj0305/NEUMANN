#!/bin/bash
cd "$(dirname "$0")"; for a in "cant 60" "cant_stiff 60" "big 120"; do ./run.sh bench python3 -W ignore bench.py $a 1,2,3 >> run/log_bench_b.txt 2>&1; done; touch run/q1b_done
