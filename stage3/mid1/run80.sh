#!/bin/bash
# the same program (mid1m: unused big tables are dropped, for memory) with 16 times the time on the 81; the old language's own search compiled, 30 s; and the used sequences
for a in C G H; do ./mid1m d81.txt $a 80 0 2 > $1/${a}80.0.jsonl & ./mid1m d81.txt $a 80 1 2 > $1/${a}80.1.jsonl; wait; done
./oldfold d81.txt 30 0 2 > $1/oldfold.0.txt & ./oldfold d81.txt 30 1 2 > $1/oldfold.1.txt; wait
NS=1 /tmp/mid1seq seq.txt G 5 0 2 > $1/seqG.0.txt & NS=1 /tmp/mid1seq seq.txt G 5 1 2 > $1/seqG.1.txt; wait
