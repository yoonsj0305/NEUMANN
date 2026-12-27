# the rule of b3 unchanged (first 10 tables by the signal) on the separation test's problems, against the flat language with the same references at similar work
import sys, json, random
sys.path.insert(0,"."); import a6,a9,b3; from a7sig import sig
from multiprocessing import Pool
X=a6.X; NAME=sys.argv[1]; It=X.items(NAME)
def flat(off,sh,jd,W,M):
    z=a9.flat(off,sh,W,M)
    if z is None: return [0,None,None]
    if not z[0]: return [z[1],None,None]
    u=min(z[0],key=X.ops); return [z[1],a9.flatpred(u,off,sh,W,14)==list(jd),X.ops(u)]
def go(i):
    a,off,v,_=It[i]; sh,jd=v[:16],v[16:30]; r={}; T=a6.tables(off,sh)
    for name in ("signal","random"):
        o=sorted(T,key=lambda z:sig(z[4]))[:10] if name=="signal" else random.Random(i).sample(T,min(10,len(T))); L=[]
        for b,q,inv,s,w in o:
            z=a6.smallest(off+s,w,3,14); c=b3.cost(off+s,w); p=None if z is None or z[3] is None else a6.unfold(off,sh,q,inv,z[3]); L.append([c,None if z is None else p==list(jd),z and z[0],inv,q])
            if z is not None: break
        r[name]=L
    r["flat8"]=flat(off,sh,jd,8,3); r["flat6"]=flat(off,sh,jd,6,3); r["n"]=len(T)
    return a,r
if __name__=="__main__":
    with Pool(2) as p: json.dump(p.map(go,range(len(It)),chunksize=16),open(f"cmp_{NAME}.json","w"))
