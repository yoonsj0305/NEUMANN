#!/bin/bash
# run.sh <freeze commit | mini PREFIX> <work folder>. One process at a time. The programs get files whose values 17-30 are zeros, for learning problems too
set -e
H=$(cd $(dirname $0); pwd)
if [ $1 = mini ]; then PFX=$2; W=$3; else W=$2; fi
mkdir -p $W; cd $W
if [ ! -x judge ]; then
  g++ -O3 -march=native -std=c++17 -o run $H/run.cpp; g++ -O3 -march=native -std=c++17 -shared -fPIC -o libgen5.so $H/gen5.cpp
  g++ -O3 -march=native -std=c++17 -o judge $H/judge.cpp; cp $H/model.py $H/pure.py .; cp -r $H/weights .; xz -d -f weights/ref.bin.xz; cp weights/P.pkl .
fi
if [ $1 = mini ]; then for x in .txt _learn.txt _lib.json; do cp $PFX$x sealed$x; done; cp $PFX.txt ext.txt; cp ${PFX}_learn.txt ext_learn.txt
elif [ ! -s ext.txt ]; then
  python3 $H/worlds.py NF1-$1 W1,W2,W3,W4,V1,V2,V3,V4,H1,H2,H3,H4,U1,U2,U3,U4 sealed > seal.log; python3 $H/extw.py NF1-$1 ext >> seal.log
fi
hide(){ awk 'NR==1{print;next}{for(i=23;i<=36;i++)$i=0;print}' $1 > $2; }
for x in sealed ext; do hide $x.txt ${x}_q.txt; hide ${x}_learn.txt ${x}_lq.txt; done
sha256sum sealed.txt sealed_learn.txt ext.txt ext_learn.txt run judge > hashes.txt
N="net weights/N.bin 2:0.005,3:0.495"; F="freq weights/F.txt 2:0.02,3:0.48"; L="net weights/L.bin 2:0.005,3:0.495"
say(){ date +"%T $1" >> progress.txt; }
ev(){ [ -s $1.txt ] || { ./run $2 $3 $4 0.1 0 1 > $1.tmp; mv $1.tmp $1.txt; }; say $1; }           # name, problems, guide, concepts
first(){ [ -s $1 ] || { ./run $2 $3 - 0 0 1 > $1.t; mv $1.t $1; }; }                                  # learning problems, nothing known yet
form(){ # folder, learning problems, judge, guide, first solutions: solve, form, solve again with the concepts, form again
  [ -s $1/done ] && return 0; mkdir -p $1; cp $5 $1/s0
  for r in 1 2; do mkdir -p $1/r$r
    for g in $(awk 'NR>1{print $1}' $2 | uniq); do
      c=-; [ $r = 2 ] && c=$1/r1/$g.txt; TAU=-99 ./judge form $2 $1/s$((r-1)) $g $c $1/r$r/$g.txt weights/ref.bin $3
    done > $1/form$r.log
    [ $r = 1 ] && ./run $2 $4 $1/r1 0.1 0 1 > $1/s1
  done; touch $1/done; echo ok > $1/done; say "formed $1"; }
first s0N sealed_lq.txt "$N"; first s0F sealed_lq.txt "$F"; first s0L sealed_lq.txt "$L"; first e0N ext_lq.txt "$N"; first e0F ext_lq.txt "$F"
awk '{c[$1]++; if(c[$1]<=20)print}' s0N > s0N20
awk 'NR>1{c[$1]++; if(c[$1]<=20)print}' sealed_lq.txt > t20; (wc -l < t20; cat t20) > lq20.txt
form fI sealed_lq.txt weights/judge_N.bin "$N" s0N; form fIJ sealed_lq.txt J "$N" s0N; form fI2 sealed_lq.txt weights/judge_N2.bin "$N" s0N
form fLin sealed_lq.txt weights/judge_L.bin "$L" s0L; form fS sealed_lq.txt J "$F" s0F; form fI20 lq20.txt weights/judge_N.bin "$N" s0N20
form eI ext_lq.txt weights/judge_N.bin "$N" e0N; form eIJ ext_lq.txt J "$N" e0N; form eS ext_lq.txt J "$F" e0F
python3 $H/libs.py
Q=sealed_q.txt
ev N0 $Q "$N" -; ev I $Q "$N" fI/r2; ev IJ $Q "$N" fIJ/r2; ev S $Q "$F" fS/r2; ev Lin $Q "$L" fLin/r2; ev X $Q "$N" other; ev I20 $Q "$N" fI20/r2
ev I2 $Q "$N" fI2/r2; ev S0 $Q "$F" -; ev O $Q "$N" orc; ev N0L $Q "net weights/N.bin 2:0.005,3:1.995" -
Q=ext_q.txt; ev ext_N0 $Q "$N" -; ev ext_I $Q "$N" eI/r2; ev ext_IJ $Q "$N" eIJ/r2; ev ext_S $Q "$F" eS/r2
[ -s P.txt ] || { python3 pure.py run sealed_q.txt P.tmp 0.5; mv P.tmp P.txt; }; say P
python3 $H/verdict.py . > verdict.txt; say done
