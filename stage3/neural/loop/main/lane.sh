#!/bin/bash
# lane.sh <worlds>: each world from the base to the last arm; the order of the arms turns with the world; N takes seed 1,2,3 in turn. Stops when the ledger passes the limit
cd "$(dirname "$0")"; mkdir -p run; A=(S P L-f N-f K); lim=8700
use(){ awk '{s+=$NF} END{print int(s)}' ledger.txt; }
go(){ n="$1"; shift; [ $(use) -gt $lim ] && { echo "stopped at the limit before $n" >> run/log.txt; exit 1; }; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; TIMEFORMAT="%U %S"; { time "$@" >> run/log.txt 2>&1 </dev/null ; } 2>/tmp/m_$$; echo "$(date +%H:%M:%S) $n $(tail -n1 /tmp/m_$$ | awk '{print $1+$2}')" >> ledger.txt; }
for k in $1; do [ -f run/B_w$k.json ] || go "B w$k" timeout 1500 python3 base.py $k run
  for i in 0 1 2 3 4; do a=${A[$(( (i+k)%5 ))]}; [ -f run/${a}_w$k.json ] && continue; if [ $a = N-f ]; then s=$(( (k-1)%3+1 )); go "N$s-f w$k" timeout 500 python3 arm.py N$s-f $k 90 run; mv run/N$s-f_w$k.json run/N-f_w$k.json; else go "$a w$k" timeout 500 python3 arm.py $a $k 90 run; fi; done; done
echo "lane $1 done" >> run/log.txt
