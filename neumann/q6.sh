#!/bin/bash
cd "$(dirname "$0")"
for k in water gas frame; do ./run.sh whole python3 -W ignore comprehend.py $k 1,2,3,4,5,6,7,8,9,10 >> run/log_comprehend.txt 2>&1; done
./run.sh recall python3 -W ignore recall.py water 1 2,3,4,5,6,7,8,9,10 >> run/log_recall.txt 2>&1; ./run.sh recall python3 -W ignore recall.py gas 1 2,3,4,5,6,7,8,9,10 >> run/log_recall.txt 2>&1; ./run.sh recall python3 -W ignore recall.py frame 4 1,2,3,5,6,7,8,9,10 >> run/log_recall.txt 2>&1
for s in 1 2; do for k in water gas frame; do ./run.sh fault python3 -W ignore faults.py $k 24 $s > run/log_faults_${k}_$s.txt 2>&1; done; done; touch run/q6_done
