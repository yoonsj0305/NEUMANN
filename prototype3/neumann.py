"""NEUMANN, prototype 3. One phenomenon, seen under several conditions or over time, with parts that were not measured.

  python3 neumann.py table.csv [seconds] [condition column]     last column = what is to be explained
  python3 neumann.py table.csv 120 temp                         rows of the same temp are one condition

one table, one condition  -> prototype 2 is used unchanged (../prototype2)
several conditions        -> conditions.py: what is common to all of them and what differs, with how sure that is
times of a record         -> system.py: holders and links, including holders that were never measured
"""
import sys,os,numpy as np; H=os.path.dirname(os.path.abspath(__file__))
def solve(X,y,names=None,c=None,sec=120.,seed=0,log=print,desc=None,dnames=()):
    """c: which condition each row belongs to (None: one). -> Law (conditions.py) or the law of prototype 2"""
    X=np.asarray(X,float); y=np.asarray(y,float); names=list(names or [f"x{j}" for j in range(X.shape[1])])
    if c is None or len(np.unique(c))<2:
        sys.path.insert(0,H+"/../prototype2"); sys.path.remove(H) if H in sys.path else None
        from neumann import solve as s2; from memory import Memory; return s2(X,y,names,sec=sec,seed=seed,log=log)
    from conditions import discover
    c=np.asarray(c); o=np.argsort(c,kind="stable"); u,c=np.unique(c[o],return_inverse=True)
    return discover(dict(X=X[o],y=y[o],c=c,G=len(u),x=names,yn="answer",U=None if desc is None else np.asarray(desc,float)[o][np.searchsorted(c,np.arange(len(u)))],desc=list(dnames)),sec=sec,seed=seed,log=log)
if __name__=="__main__":
    a=np.genfromtxt(sys.argv[1],delimiter=",",names=True); N=list(a.dtype.names); sec=float(sys.argv[2]) if len(sys.argv)>2 else 120.
    by=sys.argv[3] if len(sys.argv)>3 else None; xs=[n for n in N[:-1] if n!=by]; X=np.stack([a[n] for n in xs],1); y=a[N[-1]]
    l=solve(X,y,xs,None if by is None else a[by],sec=sec,desc=None if by is None else a[by][:,None],dnames=[by] if by else [])
    if hasattr(l,"text"):
        print(f"\n{N[-1]} = {l.sy:.6g} * [ {l.text} ]"); print(f"numbers that differ between conditions: {l.k}{'' if l.codes is None else f' (the network needed {l.codes})'}   hidden part {l.hidden:.4f}   same law survives {l.holds:.0%} of the parts")
        if l.explained: print(f"what differs, said by the condition: {l.explained['text']}")
    else: print(f"\n{N[-1]} = {l['sy']:.6g} * [ {l['text']} ]\nhidden part {l['hidden']:.2e}, by: {l['by']}, {l['cpu']:.0f} CPU s")
