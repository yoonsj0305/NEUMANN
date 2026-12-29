#!/bin/bash
# every run goes through here: ./run.sh <label> <command...>   total cap 50,400 CPU s, kept in ledger.txt
cd "$(dirname "$0")"; touch ledger.txt; u=$(awk '{s+=$1} END{printf "%d",s}' ledger.txt); left=$((50400-u)); [ $left -le 5 ] && { echo "cap reached ($u)"; exit 9; }
l=$1; shift; ( ulimit -t $left; exec /usr/bin/env python3 -c '
import sys,subprocess,resource
r=subprocess.call(sys.argv[2:]); a=resource.getrusage(resource.RUSAGE_CHILDREN); open("ledger.txt","a").write("%.1f %s %s\n"%(a.ru_utime+a.ru_stime,sys.argv[1],"" if r==0 else "exit %d"%r)); sys.exit(r)' "$l" "$@" )
