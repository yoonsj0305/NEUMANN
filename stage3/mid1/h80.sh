#!/bin/bash
# arm H at 80 s, one process per task (its tables are the largest), only the tasks it did not solve in 5 s. ./h80.sh <dir> <part> <of>
k=0; for i in $(cat $1/H.todo); do if [ $((k++ % $3)) -eq $2 ]; then (ulimit -v 3900000; ./mid1m d81.txt H 80 0 1 $i 2>/dev/null) || echo $i >> $1/H80.memory; fi; done
