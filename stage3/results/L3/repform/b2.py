# a second formation step on the simplest formed tables (greedy by the same signal), only problems one step did not open
import sys, json, collections, random
sys.path.insert(0,"."); import a6; from a7sig import sig
from multiprocessing import Pool
X=a6.X; R=[json.loads(l) for p in (0,1) for l in open(f"all_{p}.jsonl")]; It={i[0]:i for i in X.items("ABS")}; F=json.load(open("factors.json"))
no=[r[0] for r in R if r[1] in ("lags","information","range") and not any(len(t)>5 and t[5] for t in r[4])]; cl={r[0]:r[1] for r in R}
def go(a):
    it=It[a]; off,sh,jd=it[1],it[2][:16],it[2][16:30]; T=sorted(a6.tables(off,sh),key=lambda z:sig(z[4]))[:10]; n=0; first=None
    for b,q,inv,s,w in T:
        if len(w)<12: continue
        for b2,q2,inv2,s2,w2 in sorted(a6.tables(off+s,w),key=lambda z:sig(z[4]))[:10]:
            n+=1; z=a6.smallest(off+s+s2,w2,3,14)
            if z is None or z[3] is None: continue
            p=a6.unfold(off+s,w,q2,inv2,z[3]); p=None if p is None else a6.unfold(off,sh,q,inv,p); ok=p==list(jd)
            if first is None: first=(n,ok,z[0],str(q),inv,str(q2),inv2,str(z[2]))
            if ok: return a,first,(n,z[0],str(q),inv,str(q2),inv2,str(z[2]))
    return a,first,None
if __name__=="__main__":
    with Pool(2) as p: Z=p.map(go,no,chunksize=4)
    json.dump(Z,open("two.json","w"))
    for c in ("lags","information","range"):
        A=[z for z in Z if cl[z[0]]==c]; print(c,len(A),"right after two steps",sum(1 for z in A if z[2]),"first law right",sum(1 for z in A if z[1] and z[1][1]),"first law wrong",sum(1 for z in A if z[1] and not z[1][1]))
    for z in Z:
        if z[2]: print(z[0],F.get(z[0]),z[2])
    left=[z[0] for z in Z if cl[z[0]]=="lags" and not z[2]]; print("still closed, largest irreducible part",sorted(collections.Counter(max([x for x,m,_ in F[a][1]] or [0]) if a in F else -1 for a in left).items()))
