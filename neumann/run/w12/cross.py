# is the cross-ratio of the answer at four places of one quantity the same whatever the other quantities are?
import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import rates,physics,engineering as en,importlib,numpy as np; from store import value; from collections import Counter
def fun(m,p):
    if m is en:
        f=getattr(importlib.import_module(p["mod"]),p["f"]); M=np.array([float(p["a"][q]) for q in p["Q"]]); return lambda X:np.array([float(f(**{**p["a"],**dict(zip(p["Q"],map(float,x*M)))})) for x in X])
    return None
def moeb(a,b,eps=1e-6):
    a=a/np.abs(a).max(); b=b/np.abs(b).max(); A=np.stack([np.ones_like(a),a,b,a*b],1); z=np.linalg.norm(A,axis=0); return np.linalg.svd(A/z,compute_uv=False)[-1]
def test(f,d,lo,hi,g,G):
    o=[]
    for j in range(d):
        x=np.linspace(lo[j],hi[j],24); S=[]
        for _ in range(12):
            X=np.tile(lo+(hi-lo)*g.random(d),(24,1)); X[:,j]=x
            try: y=G(f(X))
            except Exception: continue
            if np.all(np.isfinite(y)) and np.ptp(y)>1e-9*np.abs(y).max(): S.append(y)
            if len(S)>3: break
        o.append(max([moeb(S[0],s) for s in S[1:]] or [0.])<1e-6)
    return o
for m,part in((rates,"life"),(physics,"life"),(physics,"dev"),(en,"dev"),(en,"life")):
    C=Counter(); bad=[]
    for p in m.load(part):
        d=p["d"]; g=np.random.default_rng(1)
        X,_,Y=m.rows(p,400); lo,hi=X.min(0),X.max(0)
        f=fun(m,p) or (lambda X,p=p:value(X,p["e"]))
        if m is en: lo,hi=np.full(d,.4),np.full(d,2.5)
        try: r={k:test(f,d,lo,hi,g,G) for k,G in(("y",lambda y:y),("log",np.log),("sq",lambda y:y*y),("root",np.sqrt),("exp",lambda y:np.exp(y/np.abs(y).max())))}
        except Exception as x: C[repr(x)[:30]]+=1; continue
        b=max(r,key=lambda k:sum(r[k])); C[("all",b) if all(r[b]) else ("all but",d-sum(r[b]))]+=1
        if not all(r[b]): bad.append((p.get("e",p["d"]) if m is not physics else p["d"],b,r[b]))
    print(m.__name__,part,C.most_common()); 
    if m is not rates: [print("    ",str(z)[:130]) for z in bad[:40]]
