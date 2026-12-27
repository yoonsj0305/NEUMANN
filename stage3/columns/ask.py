"""after the verdict: is the evidence missing or merely not asked for? ask.py <all.txt> <run folder>"""
import sys,json,collections; from verdict0 import *; from sumup import load
A,D=sys.argv[1:3]; per={int(k):v for k,v in json.load(open(D+"/rest.json")).items()}; V={}
for l in open(A):
    a=l.split(" ",4)
    if int(a[0]) in per: V[int(a[0])]=(int(a[1]),[int(x) for x in a[4].split()])
def evid(v):                                                            # the same measure as evidence(), for any number of terms
    r=range(3,len(v)); from later import code
    return min(code([v[i]-q[i-3] for i in r]) for q in ([0]*len(r),[v[i-1] for i in r],[2*v[i-1]-v[i-2] for i in r],[3*v[i-1]-3*v[i-2]+v[i-3] for i in r],[v[i-2] for i in r],[v[i-3] for i in r],[2*v[i-1] for i in r]))
low=[i for i in per if per[i][0]=="3"]
for need in (40,100):
    for nm,I in (("too little evidence",low),("all problems",list(per))):
        o=[]
        for i in I:
            v=V[i][1]; k=next((k for k in range(16,len(v)+1) if evid(v[:k])>=need),None); o.append(k)
        g=sorted(k for k in o if k); print(f"{nm}: >= {need} bits within the listed terms {len(g)}/{len(I)}, terms needed (median) {g[len(g)//2] if g else None}; within 16: {sum(k==16 for k in g)}, within 30: {sum(k<=30 for k in g)}")
def pred(l,i):
    off,y=V[i]; off=off if abs(off)<=1000 else 1; t=parse(l[8]); la=int(l[7]); v=list(y[:16])
    for n in range(16,30):
        d=[0]+[v[k]-v[k-1] for k in range(1,len(v))]; w=d if la else v; r=ev(t,{"x":off+n,"r1":w[-1],"r2":w[-2],"r3":w[-3]}) if min(w[-3:])>=0 else None
        if r is None: return v[16:]
        v.append(r+v[-1] if la else r)
    return v[16:]
from later import ev
L=[l.split() for l in open(D+"/s.out")]; P={int(l[1]):pred(l,int(l[1])) for l in L if l[8]!="-"}
print("structure, answers kept after asking for k more terms and checking them (no evidence rule): right/wrong"," ".join(f"{k}:{sum(p==V[i][1][16:30] for i,p in P.items() if p[:k]==V[i][1][16:16+k])}/{sum(p!=V[i][1][16:30] for i,p in P.items() if p[:k]==V[i][1][16:16+k])}" for k in (0,1,2,3,5,8)))
