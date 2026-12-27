#!/bin/bash
# the frozen order of the runs; two lanes on two cores
cd "$(dirname "$0")"; W1="c1 c2 c3 c4 c5 c6 c7 c8 c9 c10"; W2="c11 c12 c13 c14 c15 c16 c17 c18 c19 c20"
./run.sh "worlds" python3 make.py 1 20 > run/make.txt
./run.sh "gate0" python3 gate0.py $W1 $W2 > run/gate0.txt &
./run.sh "learn" python3 learn.py 40 40 run/weights.pkl > run/learn.txt; wait
./run.sh "gate1 a" python3 gate1.py run/weights.pkl run/gate1_a.json $W1 > run/gate1_a.txt &
./run.sh "gate1 b" python3 gate1.py run/weights.pkl run/gate1_b.json $W2 > run/gate1_b.txt; wait
./run.sh "old form" python3 old_form.py $W1 $W2 > run/old_form.txt
echo done > run/done1.txt
