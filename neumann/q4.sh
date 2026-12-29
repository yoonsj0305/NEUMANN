#!/bin/bash
cd "$(dirname "$0")"
( ./run.sh learn python3 -W ignore learn.py frame 1 4 > run/log_learn_frame_1.txt 2>&1; touch run/lf ) & ( ./run.sh learn python3 -W ignore learn.py net 1 4 > run/log_learn_net_1.txt 2>&1; touch run/ln ) & wait
( ./run.sh exam python3 -W ignore exam.py frame 2 24 > run/log_exam_frame.txt 2>&1; for a in "ten 20" "ten_all 20" "ten2 30" "hanoi 60"; do ./run.sh bench python3 -W ignore bench.py $a 1,2,3 >> run/log_bench_a.txt 2>&1; done; touch run/q4a ) &
( ./run.sh exam python3 -W ignore exam.py net 2 24 > run/log_exam_net.txt 2>&1; for a in "cant 60" "hanoi_all 60" "newyork 60" "big 100"; do ./run.sh bench python3 -W ignore bench.py $a 1,2,3 >> run/log_bench_b.txt 2>&1; done; touch run/q4b ) &
wait
