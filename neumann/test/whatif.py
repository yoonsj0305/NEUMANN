"""Do laws that were found foretell what was never tried? python3 test/whatif.py <knowledge> <part> out.json
For systems that nobody explained: laws are found from records with 1 % scatter (four at most). Then (1) each term is taken away or doubled in the laws found, and the same is done to the true system: is the change of every quantity foretold? (2) a goal is set (the last value of one quantity 30 % higher or lower), the laws say which one term to change and by how much; the true system is changed so: is the goal met?"""
import sys,os,json,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,others,life,said_as; from neumann import Neumann,spoken; import foresee as F
def same(P,Q):
    """which true term is which found one"""
    from sense import read
    k=lambda q:(q[0],read(q[1])[0][0]); a={k(q):i for i,q in enumerate(Q)}; return {i:a[k(q)] for i,q in enumerate(P) if k(q) in a}
def one(z):
    home,p=z; n=Neumann(home if os.path.exists(home) else ""); A,_=n.explore(life.lab_(p,.01),p["U"][0],[f"u{j+1}" for j in range(p["d"])],frm=p["id"],keep=False)
    if A is None: return dict(id=p["id"],law=False,off=9.,cut=[],aim=[],broke="no record from its own start")
    E=spoken(A); T=[said_as.post(e) for e in p["e"]]; law=all(a.law for a in A.values()); o=dict(id=p["id"],law=law,off=others.right(p,E),cut=[],aim=[])
    try: P,Q=F.parts(E),F.parts(T); m=same(P,Q)
    except Exception as x: return dict(o,broke=repr(x))
    t=p["t"][:100]; u0=p["U"][0]; d=p["d"]; w=np.ptp(F.run(Q,d,u0,t),0)+1e-300
    for i,j in m.items():
        for f in (0.,2.):
            a=F.ripple(E,u0,t,{i:f}); b=F.ripple(T,u0,t,{j:f})
            if not np.all(np.isfinite(b["new"])): continue
            x=(a["new"]-a["old"])/w; y=(b["new"]-b["old"])/w; o["cut"].append([float(np.sqrt(np.nanmean((x-y)**2))) if np.all(np.isfinite(x)) else 9.,float(np.sqrt(np.mean(y**2))),max([k for k in b["order"] if k],default=1),a["order"]==b["order"]])
    for q in range(d):
        for s in (.7,1.3):
            v=float(F.run(P,d,u0,t)[-1,q])*s; R=[r for r in F.aim(E,u0,t,lambda p:p[-1,q]-v) if r["place"] in m][:1]
            for r in R: b=np.ones(len(Q)); b[m[r["place"]]]=r["factor"]; e=F.run(Q,d,u0,t,b)[-1,q]; e0=F.run(Q,d,u0,t)[-1,q]; o["aim"].append([float(abs(e-v)/(abs(v-e0)+1e-300)) if np.isfinite(e) else 9.,r["factor"]])
    return o
if __name__=="__main__":
    import multiprocessing as mp; a=sys.argv[1:]; P=others.load(a[1])
    with mp.get_context("fork").Pool(2) as q: R=q.map(one,[(a[0],p) for p in P],chunksize=1)
    json.dump(R,open(a[2],"w"),indent=0,default=float)
    for nm,S in (("laws it was sure of",[r for r in R if r["law"]]),("the others",[r for r in R if not r["law"]])):
        C=[c for r in S for c in r["cut"] if c[1]>.02]; A=[c for r in S for c in r["aim"]]; print(nm,len(S),"| changes tried",len(C),"foretold to a tenth of their size",sum(c[0]<.1*c[1] for c in C),"to a third",sum(c[0]<.33*c[1] for c in C),"| that reach by two or more others",sum(c[2]>2 for c in C),"foretold to a tenth",sum(c[2]>2 and c[0]<.1*c[1] for c in C),"| goals",len(A),"met to a tenth",sum(c[0]<.1 for c in A),"median miss",np.median([c[0] for c in A]) if A else None)
