#!/bin/bash
cd "$(dirname "$0")"; while pgrep -f "xargs -a jobs.txt" >/dev/null || pgrep -f "grow.py 1 2 1" >/dev/null; do sleep 5; done
for l in 0 1; do (./run.sh laws python3 -W ignore laws.py neumann 60 1 $l 2 >> run/laws.txt 2>&1; ./run.sh laws python3 -W ignore laws.py operon 60 1 $l 2 >> run/laws.txt 2>&1) & done; wait
./run.sh grow python3 -W ignore grow.py 2 0 1 > run/grow2.txt 2>&1
