#!/bin/bash
# about 4 minutes. 1) a measured table: what is common, what differs, what all explanations agree on, what is not decided   2) the 33-node distribution network: laws read from instruments, then rebuilt
cd "$(dirname "$0")"; ./build.sh || exit 1; python3 -c "import jax,optax,numpy,scipy" 2>/dev/null || pip install -q jax optax numpy scipy
T=$(mktemp -d); curl -sfL https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/datasets/Orange.csv -o $T/a.csv || { echo "could not fetch the public table"; exit 1; }
python3 - $T <<'P'
import csv,sys
r=list(csv.DictReader(open(sys.argv[1]+"/a.csv"))); open(sys.argv[1]+"/orange.csv","w").write("Tree,age,circumference\n"+"\n".join(",".join(z[k] for k in("Tree","age","circumference")) for z in r)+"\n")
P
echo "########## five orange trees, measured at seven ages"; python3 -W ignore neumann.py $T/orange.csv 50 Tree
export NETPY=${NETPY:-python3}; $NETPY -c "import pandapower,wntr" 2>/dev/null || { [ -x /home/claude/netenv/bin/python ] && export NETPY=/home/claude/netenv/bin/python; }
if $NETPY -c "import pandapower" 2>/dev/null; then echo; echo "########## the 33-node distribution network"; python3 -W ignore power.py case33bw 1; else echo "(for the network part: pip install pandapower wntr, or set NETPY to a python that has them)"; fi
