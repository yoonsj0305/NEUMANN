# acceptance without a tuned number: a law found on a formed table counts only if the bits of the values it explains exceed log2(number of laws tried so far)
import sys,json,collections,math,statistics as st
sys.path.insert(0,"."); import a6; from a7sig import sig; import b6base as Q
from multiprocessing import Pool
X=a6.X; NUM=[4,60,1000,19500]                       # distinct laws up to size 0..3 (median over the audited tables)
NAME=sys.argv[1]; It={i[0]:i for i in X.items(NAME)}
def go(a):
    off,v=It[a][1],It[a][2]; sh,jd=v[:16],v[16:30]; o=sorted(a6.tables(off,sh),key=lambda z:sig(z[4]))[:10]; L=[]
    for i,(b,q,inv,s,w) in enumerate(o):
        z=a6.smallest(off+s,w,3,14)
        if z is None: continue
        p=None if z[3] is None else a6.unfold(off,sh,q,inv,z[3]); tabs=X.layers(off+s,w); t=tabs[z[1]]; ks=[n for n in sorted(t) if n-3 in t]; e=[t[n] for n in ks]
        ev=sig(e)*len(e); hyp=math.log2(NUM[min(3,X.ops(z[2]))]*3*(i+1)); L.append((i+1,p==list(jd),round(ev,1),round(hyp,1),z[0]))
    return a,L
if __name__=="__main__":
    with Pool(2) as p: R=dict(p.map(go,list(It),chunksize=16))
    json.dump(R,open(f"ev_{NAME}.json","w")); b=Q.base(NAME); un=[a for a in R if not b[a]["20"][1]]
    for K in (3,10):
        for name,rule in (("any law",lambda h:True),("bits explained > bits of choice",lambda h:h[2]>h[3]),("... > choice + 5",lambda h:h[2]>h[3]+5),("... > choice + 10",lambda h:h[2]>h[3]+10),("... > choice + 20",lambda h:h[2]>h[3]+20)):
            H={a:next((h for h in R[a] if h[0]<=K and rule(h)),None) for a in un}; r=sum(1 for h in H.values() if h and h[1]); w=sum(1 for h in H.values() if h and not h[1]); print(NAME,"first",K,name.ljust(34),"right",r,"wrong",w)
