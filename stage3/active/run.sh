#!/bin/bash
# run.sh <name> <most cpu seconds> command ...   nothing runs past the cap: what is left is read from the ledger, and the kernel ends the process at its limit
cd "$(dirname "$0")"; CAP=300; n="$1"; m="$2"; shift 2; touch ledger.txt; exec 9>/tmp/active.lock; flock 9; used=$(cat ledger.txt open_* 2>/dev/null | awk '{s+=$NF}END{printf "%d",s+.999}'); left=$((CAP-used)); if [ $left -lt $m ]; then m=$left; fi; if [ $m -le 0 ]; then echo "the cap is reached"; exit 9; fi; echo "open $m" > open_$$; flock -u 9
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 XLA_FLAGS="--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"; TIMEFORMAT="%U %S"
{ time bash -c 'ulimit -t $0; exec "$@"' $m "$@" 2>&1 </dev/null 9>&- ; } 2>/tmp/t_$$; s=$?; flock 9; echo "$(date +%H:%M:%S) $n $(tail -n1 /tmp/t_$$ | awk '{print $1+$2}')" >> ledger.txt; rm -f /tmp/t_$$ open_$$; [ $s -ne 0 ] && echo "ended with $s"; exit $s
