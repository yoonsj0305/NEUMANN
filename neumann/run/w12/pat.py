# what relations look like: which products stand above and below the line -> patterns of relations solved in a life (told rows only)
import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import json,rates,numpy as np,axiom,one; from apart import first
L=[]; old=one.One.said
def said(s,sx,sy): L.append((s.keep.tolist(),s.kinds,s.degs,s.p.tolist(),s.d,s.twice,one.numbers(s),s.chi())); return old(s,sx,sy)
one.One.said=said; O=[]
for p in rates.load("life"):
    if p["d"]>5: continue
    X,Z,_=rates.rows(p); XT,_,YT=rates.rows(p,1000,0.,1); L.clear(); R=axiom.relate(X,Z,first(X,Z)[2],{"1":171},{("p",1):516,("e",1):4,("p",2):8})
    if R and R[0][1]<1.3: z=min(L,key=lambda z:z[6]); O.append(dict(id=p["id"],f=float(np.nan_to_num(np.mean((axiom.value(XT,R[0][2])-YT)**2)/np.var(YT),nan=9)),z=z))
json.dump(O,open("/tmp/lab/w12/pat.json","w")); print(len(O),sum(o["f"]<1e-5 for o in O))
from collections import Counter; C={}
for o in O:
    k,kinds,degs,p,d,tw,n,c=o["z"]
    if tw or any(a!=1 or q!="p" for a,q in zip(degs,kinds)) or d<2: continue
    m=2**d; import itertools; M=list(itertools.product((0,1),repeat=d)); 
    for side in(0,1):
        for i,q in enumerate(M): C.setdefault((d,side,sum(q)),[0,0]); C[(d,side,sum(q))][0]+=k[side*m+i]; C[(d,side,sum(q))][1]+=1
for k in sorted(C): print(k,round(C[k][0]/C[k][1],2),C[k][1])
