"""Why was it missed? For every system that was not understood: does the true law, with its numbers settled on the same record, score better than what was chosen (then it was not found), or worse (then the record or the price of saying is against it)?
unsaid: the truth has a term that is not among the candidates; unfound: all its terms were there"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); sys.path[:0]=[os.environ.get("NEUMANN","/tmp/lab/f081b"),(os.environ.get("NEUMANN","/tmp/lab/f081b"))+"/test"]
import numpy as np,others,said_as; from neumann import Neumann; from sayings import *; import moving as mv; from terms import told,back,missed,bare
def one(z):
    home,p,row=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); T=learned(n.store,True); t,Z=others.seen(p,.01); d=p["d"]
    try:
        r=mv.moving([(t,Z)],n.store,sec=20.)
        G=r["G"]; C=[]
        for e in p["e"]: C.append([(said(m),c) for m,c in summed(said_as.post(e)).items()])
        E=[];th=[]
        for c in C: e,q=told(c,d+len(th)); E.append(e); th+=q
        f,th,U0,res,Cc=G.settle(E,np.array(th,float),its=8); n_=G.Z.size; ln=.75*np.log(sum(len(z) for _,z in r["runs"]))
        k,Ti=mv.ties(th,Cc,[z for c in C for z in mv.own(c)]); say=sum(sum(sum(T.cost(blank(q)[0]) for q in pieces(m) or [()]) for m in summed(said_as.post(e))) for e in p["e"]); true=missed(f,n_)+ln*(len(th)-k)+say
        mine=missed(r["f"],n_)+r["plain"]
        V=vocabulary(np.concatenate([S(mv.dense(t)) for S in r["looks"]]),T,most=1500,dear=15.5); W=vocabulary(np.concatenate([S(mv.dense(t)) for S in r["looks"]]),T,most=2600,dear=19.,new=True)
        have={bare(v[0]) for v in V}; more={bare(v[0]) for v in W}; sh=lambda S:{str([blank(q) for q in pieces(m) or [()]]) for v in S for m in [next(iter(summed(v[0])))]}
        a,b=sh(V),sh(W); need=[str([blank(q) for q in pieces(m) or [()]]) for e in p["e"] for m in summed(said_as.post(e))]
        return dict(id=p["id"],what=p["what"][:40],true=float(true),mine=float(mine),chi=float(f/n_),chimine=float(r["f"]/n_),miss=[q for q in need if q not in a and q not in b],late=[q for q in need if q not in a and q in b],terms=len(need),numbers=len(th),say=float(say))
    except Exception as x: return dict(id=p["id"],broke=repr(x)[:100])
if __name__=="__main__":
    import multiprocessing as mp; home,res,out=sys.argv[1:4]; R={r["id"]:r for r in json.load(open(res))["R"]}; P=[p for p in others.load(sys.argv[4] if len(sys.argv)>4 else "dev") if R[p["id"]]["off"]>=3e-2]
    with mp.get_context("fork").Pool(2) as q: O=q.map(one,[(home,p,R[p["id"]]) for p in P],chunksize=1)
    json.dump(O,open(out,"w"),indent=0); ok=[o for o in O if "true" in o]
    print(len(O),"broke",len(O)-len(ok)); print("a term cannot be said",sum(bool(o["miss"]) for o in ok),"; sayable, truth scores better: not found",sum(not o["miss"] and o["true"]<o["mine"]-.5 for o in ok),"; sayable, truth scores no better",sum(not o["miss"] and o["true"]>=o["mine"]-.5 for o in ok),"; truth does not even retell",sum(o["chi"]>1.4 for o in ok))
    for o in ok: print(o["id"],o["what"][:28],f"true {o['true']:.0f} mine {o['mine']:.0f} chi {o['chi']:.2f}/{o['chimine']:.2f} terms {o['terms']} say {o['say']:.0f}",o["miss"][:2])
