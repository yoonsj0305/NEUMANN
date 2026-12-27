#!/bin/bash
# check C: NF-1 without a network on the same later problems. Concepts are formed from the 80 trajectories of each phenomenon; 1 CPU second per later problem. nf1_base.sh <dev.json> <work folder>
set -e; H=$(cd $(dirname $0); pwd); J=$1; mkdir -p $2; cd $2; cp /home/claude/nf1_run/{run,judge} .; [ -d weights ] || cp -r /home/claude/nf1_run/weights .
python3 - $J << 'EOF'
import json,sys
P=[p for p in json.load(open(sys.argv[1])) if p["later"]]; L=[];Q=[]
for p in P:
    for i,y in enumerate(p["traj"]): L.append(f"{p['id']} {p['id']}-t{i} 0 0 0 0 "+" ".join(map(str,y[:16]+[0]*14)))
    for i,q in enumerate(p["later"]): Q.append(f"{p['id']} {p['id']}-q{i} 0 0 0 0 "+" ".join(map(str,q["y"][:16]+[0]*14)))
for f,X in (("learn",L),("later",Q)): open(f+".txt","w").write(f"{len(X)}\n"+"\n".join(X)+"\n")
EOF
F="freq weights/F.txt 2:0.02,3:0.48"; two(){ ./run learn.txt $F $1 0.1 0 2 > $2.0 & ./run learn.txt $F $1 0.1 1 2 > $2.1 & wait; cat $2.0 $2.1 > $2; }
two - s0; awk '$9!="-"{n++}{t+=$4}END{print "learning trajectories given some law",n,"of",NR,"CPU s",t}' s0; mkdir -p r1 r2
for r in 1 2; do for g in M0 M1 M2 F3 F4 F5 J6 J7; do c=-; [ $r = 2 ] && c=r1/$g.txt; ./judge form learn.txt s$((r-1)) $g $c r$r/$g.txt weights/ref.bin J; done > form$r.log; [ $r = 1 ] && two r1 s1; done; cut -c1-150 form2.log
./run later.txt freq weights/F.txt 2:0.02,3:0.98 r2 0.1 0 1 > out.txt
cd $H; python3 - $J $OLDPWD/out.txt << 'EOF'
import sys,json,collections; from later import *
P={p["id"]:p for p in json.load(open(sys.argv[1]))}; c=collections.Counter(); per=collections.Counter()
for l in open(sys.argv[2]):
    a=l.split(); y=P[a[0]]["later"][int(a[1].split("-q")[1])]["y"]; c["cpu"]+=float(a[3])
    if a[8]=="-": c["none"]+=1; continue
    t=parse(a[8]); ok=predict((t,int(a[7])),None,None,y)==y[16:30]; c["raw right" if ok else "raw wrong"]+=1; z=nops(t)*3.585+nleaf(t)*2
    k="silent" if evidence(y[:16])-z<-10 else "right" if ok else "wrong"; c[k]+=1; per[a[0]]+=k=="right"
print("NF-1 without a network:",dict(c),"right per phenomenon",dict(per))
EOF
