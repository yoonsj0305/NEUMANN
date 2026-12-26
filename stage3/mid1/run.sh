#!/bin/bash
# one round of the gate on the 200 development tasks. ./run.sh <dir>
for a in X N C H; do ./mid1 d0.txt $a 5 0 2 > $1/$a.0.jsonl & ./mid1 d0.txt $a 5 1 2 > $1/$a.1.jsonl; wait; done
