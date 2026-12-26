# the flat control made as strong as possible: any window 4..8, evidence measured as for formed tables (surprise left after the simplest short term) or on the raw values; tau swept
import sys,json,math,collections
sys.path.insert(0,"."); import b8,a6,a9; from a7sig import sig; X=b8.X
from multiprocessing import Pool
S=json.load(open("strata.json")); D=json.load(open("replace.json")); fk="engine 3 s, then formed"
A=[a for k in S if k.startswith("S1") for a in S[k]]
def go(a):
    off,v=b8.IT[a][1],b8.IT[a][2]; sh,jd=v[:16],v[16:30]; T=a6.tables(off,sh); o={}
    for W in (4,5,6,7,8):
        z=a9.flat(off,sh,W,3)
        if z is None or not z[0]: o[W]=(z and z[1],None); continue
        u=min(z[0],key=X.ops); ok=a9.flatpred(u,off,sh,W,14)==list(jd); m=16-W
        raw=sig(sh[W:])*m; res=min(sig(w[-m:])*m for b,q,inv,s,w in T if len(w)>=m); o[W]=(z[1],ok,X.ops(u),raw,res)
    f=[]
    for i,(b,q,inv,s,w) in enumerate(sorted(T,key=lambda z:sig(z[4]))[:10]):
        z=a6.smallest(off+s,w,3,14)
        if z is None or z[3] is None: continue
        t=X.layers(off+s,w)[z[1]]; e=[t[n] for n in sorted(t) if n-3 in t]; f.append((i,a6.unfold(off,sh,q,inv,z[3])==list(jd),sig(e)*len(e)-math.log2(b8.NUM3[min(3,X.ops(z[2]))]*3*(i+1))))
    return a,o,f
with Pool(2) as p: R=p.map(go,A,chunksize=8)
json.dump(R,open("flat_s1.json","w"))
import statistics as st
N={W:[W+1,None] for W in (4,5,6,7,8)}
def num(W,k): return [W+1,(W+1)*14,(W+1)**2*110,(W+1)**3*600][k]           # rough number of distinct laws by size
print("S1",len(A))
for tau in (-99,0,5,10,15):
    ok=sum(1 for a,o,f in R if (h:=next((x for x in f if x[2]>tau),None)) and h[1]); w=sum(1 for a,o,f in R if (h:=next((x for x in f if x[2]>tau),None)) and not h[1]); row=[f"formed right {ok} wrong {w}"]
    for name,ix in (("raw",3),("left-over",4)):
        for W in (6,8):
            c=[o[str(W)] if str(W) in o else o[W] for a,o,f in R]; H=[x for x in c if x[1] is not None and x[ix]-math.log2(num(W,min(3,x[2])))>tau]; row.append(f"flat{W}/{name} {sum(x[1] for x in H)}/{sum(not x[1] for x in H)}")
        r=w2=0
        for a,o,f in R:            # smallest window first
            h=next((o[W] for W in (4,5,6,7,8) if o[W][1] is not None and o[W][ix]-math.log2(num(W,min(3,o[W][2])))>tau),None)
            if h: r+=h[1]; w2+=not h[1]
        row.append(f"flat 4..8/{name} {r}/{w2}")
    print("tau",tau," | ".join(row))
print("work of flat 4..8 together, mean %.3g"%st.mean(sum(o[W][0] or 0 for W in o) for a,o,f in R))
z=[(any(x[1] and x[2]>5 for x in f[:1]) or bool((h:=next((x for x in f if x[2]>5),None)) and h[1]), any(o[W][1] and o[W][4]-math.log2(num(W,min(3,o[W][2])))>5 for W in o)) for a,o,f in R]; print("formed & flat4..8 (tau 5, left-over):",collections.Counter(z))
