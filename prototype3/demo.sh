#!/bin/bash
# two measured drug records in a row (about 3 minutes): the first is learned from nothing, the second with what the first taught
cd "$(dirname "$0")"; ./build.sh || exit 1; python3 -c "import jax,optax,numpy" 2>/dev/null || pip install -q jax optax numpy
R=https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv; T=$(mktemp -d); curl -sfL $R/datasets/Indometh.csv -o $T/a.csv && curl -sfL $R/nlme/Cefamandole.csv -o $T/b.csv || { echo "could not fetch the public tables"; exit 1; }
python3 - $T <<'P'
import csv,sys
for f,o,c in(("a","indomethacin",("Subject","time","conc")),("b","cefamandole",("Subject","Time","conc"))):
    r=list(csv.DictReader(open(f"{sys.argv[1]}/{f}.csv"))); open(f"{sys.argv[1]}/{o}.csv","w").write(",".join(c)+"\n"+"\n".join(",".join(z[k] for k in c) for z in r)+"\n")
P
for t in indomethacin cefamandole; do echo; echo "########## $t"; python3 -W ignore neumann.py $T/$t.csv 80 Subject --time --know $T/knowledge.json; done
