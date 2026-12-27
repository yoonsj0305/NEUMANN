# used data, simulated outside the engine: what the first K tables cost and give on all 1,150 problems, by the signal and by chance
import sys, json, random, ctypes
sys.path.insert(0,"."); import a6,a9; from a7sig import sig
from multiprocessing import Pool
X=a6.X; It=X.items("ABS")
def cost(o,w,M=3):
    s=0
    for k,t in enumerate(X.layers(o,w)):
        xs=[n for n in sorted(t) if n-3 in t]
        if len(xs)<6: continue
        z=a9.enum(["x","r1","r2","r3"],[xs]+[[t[n-k_] for n in xs] for k_ in (1,2,3)],[t[n] for n in xs],M); s+=z[1] if z else 0
    return s
def go(i):
    a,off,v,_=It[i]; sh,jd=v[:16],v[16:30]; T=a6.tables(off,sh); r={}
    for name in ("signal","random"):
        o=sorted(T,key=lambda z:sig(z[4])) if name=="signal" else random.Random(i).sample(T,min(30,len(T))); L=[]
        for b,q,inv,s,w in o[:30]:
            z=a6.smallest(off+s,w,3,14); c=cost(off+s,w); p=None if z is None or z[3] is None else a6.unfold(off,sh,q,inv,z[3]); L.append([c,None if z is None else p==list(jd),z and z[0],inv,q]); 
            if z is not None: break
        r[name]=L
    return a,len(T),r
if __name__=="__main__":
    with Pool(2) as p: json.dump(p.map(go,range(len(It)),chunksize=8),open("sim.json","w"))
