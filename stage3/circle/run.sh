#!/bin/bash
# every run goes through here: its CPU seconds are added to the ledger
cd "$(dirname "$0")"; mkdir -p run; n="$1"; shift; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 XLA_FLAGS="--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"; TIMEFORMAT="%U %S"
{ time "$@" 2>&1 </dev/null ; } 2>/tmp/t_$$; s=$?; echo "$(date +%H:%M:%S) $n $(tail -n1 /tmp/t_$$ | awk '{print $1+$2}')" >> ledger.txt; rm -f /tmp/t_$$; exit $s
