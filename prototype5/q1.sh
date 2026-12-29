#!/bin/bash
cd "$(dirname "$0")"
( ./run.sh exam python3 -W ignore exam.py frame 2 24 > run/log_exam_frame.txt 2>&1; for a in "ten 20" "ten_all 20" "hanoi 60" "hanoi_all 60" "newyork 60"; do ./run.sh bench python3 -W ignore bench.py $a 1,2,3 >> run/log_bench_a.txt 2>&1; done; touch run/q1a_done ) &
( ./run.sh exam python3 -W ignore exam.py net 2 24 > run/log_exam_net.txt 2>&1; for a in "ten2 30" "cant 60" "cant_stiff 60" "big 120"; do ./run.sh bench python3 -W ignore bench.py $a 1,2,3 >> run/log_bench_b.txt 2>&1; done; touch run/q1b_done ) &
wait
