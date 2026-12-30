"""Published laws, made into tables: python3 test/published.py <dev|new> <ours|p22|operon> <out.json> [store folder or ''] [seconds] [which, e.g. 0:20] [turned] [save]
dev: the 56 used while this was made; new: 40 from other fields, written down and sealed before any was tried (laws4.py); later: 32 more for 0.6.1 (laws5.py); last: 32 more for 0.6.2 (laws6.py). Exact: unseen rows missed by less than 1e-12 of their spread.
Judged on unseen rows between the same bounds, and on rows up to 30 % beyond them, where only the right structure holds."""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]; sys.path.append(T_+"/../../prototype2")
import numpy as np
def tables(which):
    if which=="new": import laws4; return [(f"N{i}",)+tuple(L) for i,L in enumerate(laws4.LAWS)]
    if which=="later": import laws5; return [(f"L{i}",)+tuple(L) for i,L in enumerate(laws5.LAWS)]
    if which=="last": import laws6; return [(f"M{i}",)+tuple(L) for i,L in enumerate(laws6.LAWS)]
    import laws,laws2,laws3; return [(f"{k}{i}",)+tuple(L) for k,S in(("A",laws),("B",laws2),("C",laws3)) for i,L in enumerate(S.LAWS)]
def rows(R,f,seed,n=2000,wide=0.):
    r=np.random.default_rng(seed); X=np.stack([r.uniform(a/(1+wide) if a>0 else a-wide*(b-a),b*(1+wide) if b>0 else b+wide*(b-a),n) for a,b in R],1)
    with np.errstate(all="ignore"): Y=f(*X.T)
    k=np.isfinite(Y); return X[k],Y[k]
def miss(P,X,Y):
    with np.errstate(all="ignore"): p=np.asarray(P(X)); return float(np.mean((p-Y)**2)/np.var(Y)) if p.shape==Y.shape and np.all(np.isfinite(p)) else 9e9
if __name__=="__main__":
    which,who,out=sys.argv[1:4]; home=sys.argv[4] if len(sys.argv)>4 else ""; sec=float(sys.argv[5]) if len(sys.argv)>5 else 20.; T=tables(which); a=sys.argv[6].split(":") if len(sys.argv)>6 else ["",""]; T=T[slice(*[int(v) if v else None for v in a])]; O=[]
    if who=="ours": from neumann import Neumann; n=Neumann(home)
    for q,(key,nm,v,R,f) in enumerate(T):
        s0=1000+int(key[1:]) if which=="new" else {"A":0,"B":100,"C":200,"L":300,"M":400}[key[0]]+1000+int(key[1:])+(5000 if "turned" in sys.argv else 0); X,Y=rows(R,f,s0); U,V=rows(R,f,s0+500000); W,Z=rows(R,f,s0+700000,wide=.3); names=v.split()
        if "turned" in sys.argv: r=np.random.default_rng(q); k=np.exp(r.uniform(-4,4,X.shape[1]+1)); X,U,W=[(z*k[1:])[:,::-1] for z in(X,U,W)]; Y,V,Z=Y*k[0],V*k[0],Z*k[0]; names=[f"n{j}" for j in range(X.shape[1])] # met again: other rows, other units, other names in another order
        if who=="ours": a=n.see(X,Y,names,sec=sec,frm=nm); P,text,cpu,how=a.ask,a.text,a.cpu,a.how; kept=a.law
        elif who=="p22": from neumann2 import solve; t=time.process_time(); z=solve(X,Y,names,None,sec,0,log=lambda s:None); P,text,cpu,how,kept=z["predict"],z["text"],time.process_time()-t,[str(z["by"])],None
        else: from operon import run; P,text,cpu=run(X,Y,sec,1); how,kept=[],None
        o=dict(key=key,law=nm,unseen=miss(P,U,V),beyond=miss(P,W,Z),cpu=cpu,how=how,kept=kept,text=(text or "")[:400]); O.append(o); json.dump(O,open(out,"w"),indent=0); print(f"{key:4s} {nm[:38]:38s} unseen {o['unseen']:.0e} beyond {o['beyond']:.0e} {cpu:6.2f}s {', '.join(how)[:30]:30s} {o['text'][:90]}",flush=True)
    e=[o["unseen"]<1e-12 for o in O]; print(f"{which} {who}: exact {sum(e)} of {len(O)}, also beyond the bounds (<1e-9) {sum(o['beyond']<1e-9 for o in O)}, CPU {sum(o['cpu'] for o in O):.1f} s")
    if who=="ours" and "save" in sys.argv: n.save()
