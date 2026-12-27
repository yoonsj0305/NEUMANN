#!/bin/bash
# after the memory fault: learning again with half the lessons (nothing of gate 1 had been seen), then the rest as frozen
cd "$(dirname "$0")"; W1="c1 c2 c3 c4 c5 c6 c7 c8 c9 c10"; W2="c11 c12 c13 c14 c15 c16 c17 c18 c19 c20"
./run.sh "learn again" python3 learn.py 20 40 run/weights.pkl > run/learn.txt || exit 1
./run.sh "gate1 a" python3 gate1.py run/weights.pkl run/gate1_a.json $W1 > run/gate1_a.txt &
./run.sh "gate1 b" python3 gate1.py run/weights.pkl run/gate1_b.json $W2 > run/gate1_b.txt; wait; echo done > run/done1.txt
