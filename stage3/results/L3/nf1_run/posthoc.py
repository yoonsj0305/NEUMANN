"""record after the verdict: why the external criterion failed, costs with learning and acquisition, kinds of worlds, what was formed. It changes nothing in the verdict"""
import sys,re,glob,statistics as st; sys.path.insert(0,sys.argv[1]); from verdict import *; from ns_score import *
P=truth("sealed.txt"); N="N0 N0L I I2 IJ I20 X Lin S S0 P O".split(); raw={a:load(a+".txt",P) for a in N}; A={a:rule(raw[a],P) for a in N}; H=[i for i in P if P[i]["g"][0]!="U" and P[i]["hard"]]; SH=[i for i in P if P[i]["g"][0]!="U"]
E=truth("ext.txt"); X={a:load("ext_"+a+".txt",E) for a in ("N0","I","IJ","S")}; Y={a:rule(X[a],E) for a in X}
R=lambda D:{i for i,r in D.items() if r[0]==1}
print("external: right without the rule N0 only",len(R(X["N0"])-R(X["I"])),"I only",len(R(X["I"])-R(X["N0"])),"both",len(R(X["I"])&R(X["N0"])))
lost=[i for i in R(X["I"])&R(X["N0"]) if Y["N0"][i][0]==1 and Y["I"][i][0]==0]; sz=lambda r:o(parse(r[5])); print("  right in both, silenced by the rule only in I:",len(lost),"median operations of the written law NS-0",st.median(sz(X["N0"][i]) for i in lost),"I",st.median(sz(X["I"][i]) for i in lost)); print("  e.g.",[(i,X["N0"][i][5],X["I"][i][5]) for i in lost[:3]])
print("raw differences on the hard shared part, 500 ms: I-N0 %+.1f [%+.1f, %+.1f]"%diff(raw["I"],raw["N0"],P,H,.5),"| I-S %+.1f [%+.1f, %+.1f]"%diff(raw["I"],raw["S"],P,H,.5),"| I-IJ %+.1f [%+.1f, %+.1f]"%diff(raw["I"],raw["IJ"],P,H,.5),"| I20-N0 %+.1f [%+.1f, %+.1f]"%diff(raw["I20"],raw["N0"],P,H,.5)); print("with the rule, 10 ms: I-S %+.1f [%+.1f, %+.1f]"%diff(A["I"],A["S"],P,H,.01),"I-N0 %+.1f [%+.1f, %+.1f]"%diff(A["I"],A["N0"],P,H,.01),"| concepts for the symbolic engine at 500 ms: S-S0 %+.1f [%+.1f, %+.1f]"%diff(A["S"],A["S0"],P,H,.5))
for k in "WVH":
    I=[i for i in H if i[0]==k]; print(k,len(I)," ".join(f"{a} {100*solved(A[a],I,.5)/len(I):.1f}" for a in ("N0","I","IJ","S","S0","O")))
a,b=R(A["I"]),{i for i in P if A["N0L"][i][0]==1}; h=set(H); print("hard problems: solved by I at 500 ms and not by NS-0 at 2,000 ms",len((a-b)&h),"; the other way",len((b-a)&h))
def acq(d,s0):
    t=sum(float(l.split()[3]) for f in (s0,d+"/s1") for l in open(f)); g=sum(sum(map(float,re.search(r"scan ([\d.]+) choose ([\d.]+)",l).groups())) for f in glob.glob(d+"/form*.log") for l in open(f)); return t,g
LEARN={"N0":1668,"I":1668+1127+13+32,"IJ":1668+13,"Lin":783+1127+13+7,"S":13,"S0":0,"P":1152+1668}
print("CPU seconds on 16 worlds (1,280 learning and 2,880 later problems)"); q=solved(A["N0"],list(P),.5); al=list(P)
for x,d,s in (("N0",None,None),("I","fI","s0N"),("IJ","fIJ","s0N"),("Lin","fLin","s0L"),("S","fS","s0F"),("S0",None,None),("P",None,None)):
    s_,f_=acq(d,s) if d else (0,0); e=sum(r[1] for r in A[x].values()); c,bb=cstar(A[x],al,q); print(" ",x.ljust(4),f"training {LEARN[x]:.0f} | learning problems, failures included {s_:.0f}, forming {f_:.0f} | later problems {e:.0f} | right {solved(A[x],al,.6)}, wrong {sum(r[0]<0 for r in A[x].values())} | to reach NS-0's {q}:",f"{c:.0f} s" if c else "not reached")
import json
L=json.load(open("sealed_lib.json"))
sys.path.insert(0,"/tmp/nf"); import os; os.chdir("/tmp/nf"); from former import ident,parse as pp; os.chdir("/home/claude/nf1_run"); tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t)
for d in ("fI","fIJ","fS","fI2"):
    hit=n=k=big=0
    for g,h in L.items():
        if not h: continue
        B=[parse(l.strip()) for l in open(f"{d}/r2/{g}.txt")]; I={ident(b) for b in B}; k+=len(B); big+=sum(o(b)>3 for b in B)
        for c in h: n+=1; hit+=ident(tt(c["body"])) in I
    print(d,"hidden concepts recovered exactly",hit,"of",n,"; kept",k,"; more than 3 operations (built on own concepts)",big)
print("kept in worlds that share nothing: I",[len(open(f"fI/r2/U{i}.txt").readlines()) for i in range(1,5)],"external I",[len(open(f"eI/r2/E{i}.txt").readlines()) for i in range(1,6)]); print("H1 I:",open("fI/r2/H1.txt").read().split("\n")[:8]); print("H1 hidden:",json.dumps(L["H1"])[:700])
