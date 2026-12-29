#!/bin/bash
cd "$(dirname "$0")"; for n in "" 1; do export NEW=$n; [ -z "$n" ] && unset NEW; ./run.sh again python3 -W ignore again.py 0 2 >> run/log_again_0.txt 2>&1 & ./run.sh again python3 -W ignore again.py 1 2 >> run/log_again_1.txt 2>&1 & wait; done; touch run/again_done
