#!/bin/bash
cd "$(dirname "$0")"; for k in "gas 1,2,3,4,5" "frame 1,2,3,4,5" "water 1,2,3,4,5"; do ./run.sh whole python3 -W ignore comprehend.py $k >> run/log_comprehend.txt 2>&1; done; touch run/q2_done
