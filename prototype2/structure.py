"""The problem is written again in the variables that matter. A state is a list of new variables, each a formula in the old ones, and a factor in front."""
from core import *; from field import *
def nz(b): return [(k,v) for k,v in enumerate(b) if v]
def power(e,v):
    a=abs(v); e=e if a==1 else f"{e} sq" if a==2 else f"{e} sqrt" if a==.5 else f"{e} {a} *"; return e+" inv" if v<0 else e
def product(b,V):
    o=None
    for k,v in sorted(nz(b),key=lambda z:-z[1]):
        t=power(V[k],v); o=t if o is None else f"{o} {t} *" if v>0 else f"{o} {power(V[k],-v)} /"
    return o or "1.0"
def partx(e,p): return {0:e,1:f"{e} log",-1:f"{e} sq",2:f"{e} inv",.5:f"{e} sqrt"}[p]
def sub(e,V): return " ".join(V[int(t[1:])] if t[0]=="x" else t for t in e.split())
class State:
    def __init__(s,V,pre="1.0",v=np.inf,how=()): s.V,s.pre,s.v,s.how=V,pre,v,list(how); s.sc=None
    def table(s,Z,T):
        U=np.stack([value(Z,e) for e in s.V],1); q=value(Z,s.pre) if s.pre!="1.0" else np.ones(len(Z))
        if s.sc is None: s.sc=[float(a) for a in np.sqrt(np.mean(U**2,0))+1e-300]; s.q=float(np.sqrt(np.mean(q**2))+1e-300)
        q=q/s.q; return U/s.sc,T/q,q
    def law(s,e):
        """a law in the new variables said in the old ones"""
        e=sub(e,[f"{v} {1/c!r} *" for v,c in zip(s.V,s.sc)]); return e if s.pre=="1.0" else f"{e} {s.pre} {1/s.q!r} * *"
def reduce(Z,T,Zv,Tv,names=None,seed=0,log=print,steps=6000,sec=60.,noisy=False,kind=None):
    """-> states from the least to the most reduced. two kinds of network learn the table, one that supposes nothing and one that is a product of curves; the better one is asked for its slopes"""
    from concept import CNet,slopes
    t0=time.process_time(); d=Z.shape[1]; s=State([f"x{j}" for j in range(d)]); r=np.random.default_rng(seed); out=[]; tol=.05 if not noisy else .2
    def learn(st,k=0,kind=kind,view="value"):
        try: U,Y,q=st.table(Z,T); Uv,Yv,qv=st.table(Zv,Tv)
        except Exception: return None,np.inf
        if not(np.all(np.isfinite(U)) and np.all(np.isfinite(Y)) and np.all(np.isfinite(Uv)) and np.all(np.isfinite(Yv))): return None,np.inf
        if kind=="product": F=CNet(U,Y,Uv,Yv,K=1,starts=1,steps=5000,seed=seed+k); F.slopes=lambda X,F=F:slopes(F,X)
        else: 
            F=(Field if view=="value" else by_size)(U,Y,Uv,Yv,seed=seed+k,steps=steps,W=96 if not noisy else 48,wd=1e-4 if not noisy else 1e-2)
            if F is None: return None,np.inf
        return F,float(np.mean(((F(Uv)-Yv)*qv)**2))
    F,s.v=learn(s); s.F=F; out.append(s)
    view="value"
    if s.v>3e-4 and kind is None and not noisy: # hard to learn as it stands: another way of seeing it
        for w in("size","product"):
            G,v=learn(s,kind="product") if w=="product" else learn(s,7,None,"size"); log(f"  field over {d} variables: hidden part {s.v:.1e}; seen by {w} {v:.1e}")
            if G is not None and v<.4*s.v: s.F,s.v,view=G,v,"size" if w=="size" else "value"; kind="product" if w=="product" else None
            if s.v<=3e-4 or time.process_time()-t0>sec*.6: break
    base=s.v; log(f"  field over {d} variables: hidden part {s.v:.1e}   ({time.process_time()-t0:.0f} s)")
    nm=lambda e:say(e,names or [f"x{j}" for j in range(d)])
    while len(s.V)>1 and s.F is not None and time.process_time()-t0<sec:
        got=None; U,_,_=s.table(Z,T); u=U[r.choice(len(U),min(600,len(U)),replace=False)]; seen=set()
        for turn in range(2): # seen by its values; only if that shows nothing, by its sizes
            F=s.F
            if turn:
                if noisy or s.v<1e-7 or time.process_time()-t0>sec*.7: break
                view="size" if view=="value" else "value"; F,v=learn(s,7,None,view)
                if F is None: break
                log(f"    seen by {view}: hidden part {v:.1e}")
                if v<s.v: s.F,s.v=F,v
                elif v>10*s.v: break
            C=[]; D=[]
            for z in rescaled(F,u,tol): C.append((z["gain"],-z["bad"],State([product(b,s.V) for b in z["inv"]],product(z["pre"],s.V) if s.pre=="1.0" else (s.pre if not np.any(z["pre"]) else f"{s.pre} {product(z['pre'],s.V)} *"))))
            for z in pairs(F,u,.12 if not noisy else .3): i,j=z["i"],z["j"]; k=z["r"]*(s.sc[i]**(1-z["p"]) if z["p"]!=1 else 1)/(s.sc[j]**(1-z["q"]) if z["q"]!=1 else 1); C.append((1,-z["bad"],State([e for l,e in enumerate(s.V) if l not in(i,j)]+[f"{partx(s.V[i],z['p'])} {partx(s.V[j],z['q'])} {float(k)!r} * +"],s.pre)))
            for g,b,st in sorted([c for c in C if c[2].V],key=lambda c:(-c[0],-c[1])):
                key=(tuple(sorted(st.V)),st.pre)
                if key not in seen: seen.add(key); D.append((g,b,st))
            for k,(g,b,st) in enumerate(D[:5]):
                if time.process_time()-t0>sec: break
                F,st.v=learn(st,k+1,kind if view=="value" else None,view); st.F=F; ok=st.v<=(max(3*s.v,4*base,2e-5) if not noisy else 1.03*min(s.v,base)); log(f"    {'kept   ' if ok else 'refuted'} {len(st.V)} variables: "+", ".join(nm(v) for v in st.V)+(f"   in front: {nm(st.pre)}" if st.pre!="1.0" else "")+f"   hidden part {st.v:.1e}")
                if ok and (got is None or len(st.V)<len(got.V) or (len(st.V)==len(got.V) and st.v<.3*got.v)): got=st
                if got is not None and (k>=2 or len(got.V)<len(s.V)-1): break
            if got is not None: break
        if got is None: break
        s=got; out.append(s)
    return out
