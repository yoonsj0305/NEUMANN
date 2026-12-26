#!/bin/bash
cd "$(dirname "$0")/.."; ./run.sh "bundle a" python3 bundle/main.py bundle/a.json c1 c2 c3 c4 c5 > bundle/a.txt &
./run.sh "bundle b" python3 bundle/main.py bundle/b.json c6 c7 c8 c9 c10 > bundle/b.txt; wait
