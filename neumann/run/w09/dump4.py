"""every law that was tried for every system, with what it misses, and the truth beside them: a bed on which ways to price laws can be compared in seconds"""
import sys,os,json,time,pickle; sys.path[:0]=[os.environ.get("NEUMANN","/tmp/lab/f081b"),os.environ.get("NEUMANN","/tmp/lab/f081b")+"/test"]
import warnings; warnings.filterwarnings("ignore")
import numpy as np,others,said_as; from neumann import Neumann; from sayings import *; import moving as mv; from terms import told,back,missed,bare
def more(p,sc,k=2):
    import zlib,life; lab=life.lab_(p,sc); g=np.random.default_rng(zlib.crc32(p["id"].encode())+99); X=np.r_[p["U"],p["V"]]; lo,hi=X.min(0),X.max(0); o=[]
    for _ in range(12):
        q=lab(lo+(hi-lo)*g.random(p["d"]))
        if q: o.append(q)
        if len(o)==k: break
    return o
def one(z):
    home,p,sc=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); d=p["d"]; t=p["t"]; RUNS=[others.seen(p,sc,0),others.seen(p,sc,1)]+more(p,sc)
    try:
        r=mv.moving(RUNS,n.store,sec=40.); G=r["G"]; n_=G.Z.size; ln=.75*np.log(sum(len(q[0]) for q in RUNS)); O=[]
        def put(C,true=False,q=None):
            if q is None:
                E=[];th=[]
                for c in C: e,w=told(c,d+len(th)); E.append(e); th+=w
                f,th,_,_,Cc=G.settle(E,np.array(th,float),its=8); k,_=mv.ties(th,Cc,[z for c in C for z in mv.own(c)])
                o=[];a=0
                for c in C: l=len(told(c,0)[1]); o.append(back(c,th[a:a+l])); a+=l
                C=o
            else: E,f,th,C=q["E"],q["f"],q["th"],q["c"]; k=mv.ties(th,q["C"],[z for c in C for z in mv.own(c)])[0]
            full=[" ".join(repr(float(th[int(t_[1:])-d])) if t_[0]=="x" and t_[1:].isdigit() and int(t_[1:])>=d else t_ for t_ in e.split()) for e in E]
            O.append(dict(c=C,e=full,f=float(f),m=float(missed(f,n_)),num=len(th),ties=float(k),true=true,off=others.right(p,full)))
        for q in sorted((q for q in r["memo"].values() if np.isfinite(q["f"])),key=lambda q:missed(q["f"],n_)+ln*len(q["th"]))[:150]: put(None,q=q)
        try: put([[(said(m),c) for m,c in summed(said_as.post(e)).items()] for e in p["e"]],true=True)
        except Exception as x: pass
        return dict(id=p["id"],cpu=r['cpu'],d=d,n=n_,ln=ln,O=O,chosen=r["c"])
    except Exception as x: return dict(id=p["id"],broke=repr(x))
if __name__=="__main__":
    import multiprocessing as mp; home,out,part=sys.argv[1:4]; P=others.load(part)
    with mp.get_context("fork").Pool(2) as q: R=q.map(one,[(home,p,.01) for p in P],chunksize=1)
    pickle.dump(R,open(out,"wb")); print(sum("broke" in r for r in R),len(R))
