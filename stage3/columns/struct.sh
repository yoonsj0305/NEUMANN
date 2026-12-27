#!/bin/bash
# the structural engine of NF-1 without a network (frequency order), no memory: struct.sh <all.txt> <ids> <out> [seconds]
python3 - $1 $2 << 'P' > $3.prob
import sys
T=set(map(int,open(sys.argv[2]).read().split())); R=[]
for l in open(sys.argv[1]):
    a=l.split(" ",4)
    if int(a[0]) in T: R.append(f"R {a[0]} {a[1] if abs(int(a[1]))<=1000 else 1} 0 0 0 "+" ".join(a[4].split()[:16]+["0"]*14))
print(len(R)); print("\n".join(R))
P
cd /home/claude/nf1_run; B=${4:-1}; for p in 0 1; do ./run $3.prob freq weights/F.txt 2:0.02,3:$(python3 -c "print($B-0.02)") - 0 $p 2 > $3.$p & done; wait; cat $3.0 $3.1 > $3
