#!/bin/bash
# usage: run.sh <commit hash of the freeze | mini FILE> <work folder>. One process at a time. The solver gets files without values 17-30
set -e; H=$(cd $(dirname $0); pwd); W=$2; mkdir -p $W; cd $W; g++ -O3 -march=native -std=c++17 -o solve $H/solve.cpp
if [ $1 = mini ]; then cp $3 truth.txt; else python3 $H/worlds.py NS0-$1 5 5 5 sealed > seal.log; mv sealed.txt truth.txt; fi
awk 'NR==1{print;next}{for(i=23;i<=36;i++)$i=0;print}' truth.txt > shown.txt; sha256sum truth.txt shown.txt solve > hashes.txt; echo F > base.txt
arm(){ [ -s $1.txt ] || { ./solve ${4:-shown.txt} $2 $3 0 1 v > $1.tmp 2> $1.err; mv $1.tmp $1.txt; }; date +"%T $1" >> progress.txt; }
arm N "net $H/weights/N.bin" 2:0.005,3:0.495; arm F "freq $H/weights/F.txt" 2:0.02,3:0.48; arm L "net $H/weights/L.bin" 2:0.005,3:0.495; arm O "net $H/weights/O.bin" 2:0.005,3:0.495
arm U uni 2:0.01,3:0.49; arm D dl 2:0.005,3:0.495; arm N2 "net $H/weights/N2.bin" 2:0.005,3:0.495; arm X1 "net $H/weights/X1.bin" 2:0.005,3:0.495; arm X2 "net $H/weights/X2.bin" 2:0.005,3:0.495
python3 $H/ns_verdict.py truth.txt . > verdict.txt; python3 $H/ns_score.py truth.txt N=N.txt N2=N2.txt L=L.txt O=O.txt F=F.txt U=U.txt D=D.txt X1=X1.txt X2=X2.txt > table.txt
if [ $1 != mini ]; then awk 'NR==1{print;next}{for(i=23;i<=36;i++)$i=0;print}' $H/external_problems.txt > ext_shown.txt; arm extN "net $H/weights/N.bin" 2:0.005,3:0.495 ext_shown.txt; arm extF "freq $H/weights/F.txt" 2:0.02,3:0.48 ext_shown.txt; arm extL "net $H/weights/L.bin" 2:0.005,3:0.495 ext_shown.txt; arm extU uni 2:0.01,3:0.49 ext_shown.txt
python3 $H/ns_score.py $H/external_problems.txt N=extN.txt F=extF.txt L=extL.txt U=extU.txt > ext_table.txt; fi; echo done >> progress.txt
