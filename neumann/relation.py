"""One relation, from what was seen to a law: take it apart (eye), know the pieces or look for them (store), put them together again, and let hidden rows judge the whole.
Several ways of taking apart may fit the slopes; only the one whose law foretells what it did not see is believed."""
import re,time
from store import *
num=re.compile(r"^-?(\d|\.\d|inf|nan)")
class Piece:
    """a formula whose variable is another formula: kept apart so that after the last adjustment every piece can be learned by itself"""
    def __init__(s,h,arg=None,curve=None): s.h=h.split() if isinstance(h,str) else h; s.arg=arg; s.curve=curve
    def flat(s,ref):
        o=[]
        for k,t in enumerate(s.h):
            if t=="x0" and s.arg is not None: o+=s.arg.flat(ref)
            else:
                if num.match(t): ref.append((s.h,k))
                o.append(t)
        return o
    def __str__(s): return " ".join(s.flat([]))
class Sum(Piece): # u = a(x) + b(y)
    def __init__(s,a,b): s.a,s.b=a,b
    def flat(s,ref): return s.a.flat(ref)+s.b.flat(ref)+["+"]
class Over(Piece): # a law of several quantities at once: x0, x1 ... are formulas
    def __init__(s,h,V): s.h,s.V=h.split(),V
    def flat(s,ref):
        o=[]
        for k,t in enumerate(s.h):
            if t[0]=="x": o+=s.V[int(t[1:])].flat(ref)
            else:
                if num.match(t): ref.append((s.h,k))
                o.append(t)
        return o
class Raw(Piece):
    def __init__(s,e): s.h=e.split(); s.arg=None
def refit(p,wrap,X,Y,its=200):
    """adjust all numbers together on the first table, and write them back into the pieces"""
    ref=[]; e=wrap(" ".join(p.flat(ref))); f,g=fit(X,Y,e,its); a,b=e.split(),g.split()
    if len(a)!=len(b): return f,g
    k=[i for i,t in enumerate(a) if num.match(t)]
    for (h,j),i in list(zip(ref,k))[::-1]: h[j]=b[i]
    return f,g
def drop(e): # a constant added at the end says nothing about a stand-in
    t=e.split(); return " ".join(t[:-2]) if t[-1]=="+" and num.match(t[-2]) else e
def thin(X,Y,e,tol=1e-20): # numbers that are not needed go, plain numbers stay plain
    t=e.split(); f0,e=fit(X,Y,e,100); f0=max(f0,tol*np.var(Y)); t=e.split()
    for i,k in enumerate(t):
        if not num.match(k) or k in("1.0","2.0"): continue
        v=float(k); 
        for w in {0.,1.,float(np.round(v)),float(np.round(v*2)/2)}:
            if abs(w-v)<=1e-6*max(1,abs(v)) and w!=v: u=t[:]; u[i]=repr(w); y=value(X,"  ".join(u)); 
            else: continue
            if np.mean((y-Y)**2)<=4*f0: t=u; break
    return " ".join(t)
class Reader:
    def __init__(s,store,X,led=None): s.store,s.X,s.led=store,X,led if led is not None else []
    def quantity(s,W,n,rows,tol,sec):
        """-> formulas for u = a(x) + b(y), best first, read from the curves of a web"""
        side=[]
        for c in n["parts"]:
            o=[]; k=rows[np.argsort(s.at(W,c,rows))]; k=k[np.linspace(0,len(k)-1,min(300,len(k))).astype(int)]; y=W.B(c,W.arg(c,k))@c["w"]
            for a in ([Raw(c["of"][0])] if isinstance(c["of"],tuple) else s.quantity(W,c["of"],rows,tol,sec)[:2]):
                x=value(s.X[k],str(a))
                if not np.all(np.isfinite(x)) or np.std(x)==0: continue
                r,how=s.store.read(x,y,tol,wide=False,sec=sec,led=s.led); o+=[Piece(drop(e),a,cv) for _,e,cv in r]
            side.append(o)
        return [Sum(a,b) for i,a in enumerate(side[0][:3]) for j,b in enumerate(side[1][:3])]
    def at(s,W,c,rows): return W.arg(c,rows)
def isfunction(q,A): # do rows with nearly the same q have nearly the same answer?
    o=np.argsort(q); q,A=q[o],A[o]; m=len(q)
    if q[0]==q[-1]: return 9.
    l,r=np.arange(0,m-2),np.arange(2,m); w=(q[1:-1]-q[l])/(q[r]-q[l]+1e-300); e=A[1:-1]-(A[l]*(1-w)+A[r]*w); return float(np.median(np.abs(e))/(np.std(A)+1e-300))
def understand(X,Y,names,store,sec=20.,seed=0,look=None,led=None,log=None,exact=1e-12,deep=True):
    """-> dict(e, text, hidden, pieces, how, cpu). exact: how well the hidden rows must be foretold for the law to be believed as it stands"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); log=log or (lambda s:None); r=np.random.default_rng(seed); n,d=X.shape; o=r.permutation(n); cut=int(.8*n); tr,hi=o[:cut],o[cut:]; few=tr[:400]; led=led if led is not None else []; best=[np.inf,None,None,[]]; tried=0
    def judge(e): p=value(X[hi],e); return nmse(p,Y[hi]) if np.all(np.isfinite(p)) else 1e9
    def offer(p,wrap,how,its=120):
        nonlocal tried; tried+=1; f,e=refit(p,wrap,X[few],Y[few],its); v=judge(e)
        if v<best[0]: best[:]=[v,e,p,how]
        return v<exact
    def done(): e=thin(X[few],Y[few],best[1]) if best[1] else None; v=judge(e) if e else np.inf; e,v=(e,v) if v<=max(exact,2*best[0]) else (best[1],best[0]); return dict(e=e,hidden=v,text=say(e,names) if e else None,pieces=best[2],how=best[3],cpu=time.process_time()-t0,exact=v<exact,led=led,tried=tried)
    if np.all(X>0) and (np.all(Y>0) or np.all(Y<0)): # a mere product of powers is seen without looking
        A=np.c_[np.ones(cut),np.log(X[tr])]; b=np.linalg.lstsq(A,np.log(np.abs(Y[tr])),rcond=None)[0]
        if np.std(A@b-np.log(np.abs(Y[tr])))<1e-7: e=times([simple(v,1e-5,12) or float(v) for v in b[1:]],[f"x{j}" for j in range(d)]); offer(Raw(f"1.0 {float(np.sign(Y[0])*np.exp(b[0]))!r} *"),lambda q:f"{q} {e} *",[("powers",)]); 
        if best[0]<exact: return done()
    F=look or Look(X[tr],Y[tr],X[hi],Y[hi],seed=seed); lo,hq=np.quantile(X,.06,0),np.quantile(X,.94,0); z=X[np.all((X>=lo)&(X<=hq),1)][:400]; root=Node([f"x{j}" for j in range(d)],X,Y,z,F(z),F.slopes(z),lambda e:e); log(f"  looked: hidden rows foretold to {F.v:.0e}   ({time.process_time()-t0:.2f} s)"); err=F.v**.5; seen=set(); R=Reader(store,X,led); surfaces=[]
    def leaf(N):
        """nothing left to take apart: read what there is"""
        if N.d==0: 
            c=np.median(N.A); 
            if np.std(N.A[tr])<.02*abs(c)+30*err*np.std(N.A[tr]) or np.std(N.A[tr])<.02*abs(c): return offer(Raw(f"1.0 {float(c)!r} *"),N.wrap,N.how)
            return False
        if N.d==1:
            V=N.V[0]
            if isinstance(V,str):
                q=N.U[:,0]; f=isfunction(q[tr],N.A[tr])
                if f>max(.02,3*err) or not np.all(np.isfinite(q)): return False
                sm=f<2e-3; tol=1e-11 if exact<1e-9 and "abs" not in V and not any("stand" in h[0] for h in N.how) else 1e-4
                c,how=store.read(q[tr],N.A[tr],tol,sec=min(3.,left()*.4),led=led)
                for v,e,cv in c:
                    if offer(Piece(e,Raw(V),cv),N.wrap,N.how+[(how,)]): return True
                if not c: surfaces.append((1,f,N))
                return False
            W=Web(N,tr[:1200],hi); log(f"    seen shape, learned as a web of curves: hidden rows {W.v:.0e}")
            if not W.v<max(1e-7,min(3*F.v,1e-4)): return False
            tol=max(30*W.v,1e-11)
            for u in R.quantity(W,W.root,tr[:600],tol,min(1.5,left()*.2))[:6]:
                q=value(X,str(u))
                if not np.all(np.isfinite(q)): continue
                f=isfunction(q[tr],N.A[tr])
                if f>.05: continue
                c,how=store.read(q[tr],N.A[tr],max(100*tol,1e-9),sec=min(2.,left()*.3),led=led)
                for v,e,cv in c:
                    if offer(Piece(e,u,cv),N.wrap,N.how+[(how,)]): return True
            return False
        surfaces.append((N.d,0.,N)); return False
    def known(N): # the whole law, before anything is read
        k=store.recall(N.lat,X,Y,few,hi,exact,led)
        if k: L=k[2]; L["held"]+=1; best[:]=[k[0],k[1],None,N.how+[("law known",L["seen"][0])]]; best.append(L); return True
        return False
    def go(N,depth=0):
        if left()<.05*sec or depth>8: return False
        key=(tuple(str(v) if isinstance(v,str) else str(v[1])+str(v[4]) for v in N.V),N.wrap("1.0"))
        if key in seen: return False
        seen.add(key); tol=max(1.5e-3,min(20*err,.02)); U=units(N,tol) if N.d and all(np.all(N.U[:,j]!=0) for j in range(N.d)) else []
        if depth==0:
            for M in U[:3]:
                if known(M): return True
            root.first=U
        for M in U[:3]:
            if go(M,depth+1): return True
        for M in peel(N,max(1e-3,min(3*err,.01)))[:2]:
            if go(M,depth+1): return True
        if N.d>=2:
            S=standins(N,max(3e-3,min(10*err,.02)))
            for o_ in S[:2]:
                if go(join(N,o_),depth+1): return True
        if not U: return leaf(N)
        return False
    root.first=[]; ok=go(root)
    if not ok and deep: # what could not be taken apart: a law of two or more quantities, sought on as few as were left
        for k,_,N in sorted(surfaces,key=lambda s:(s[0],-len(s[2].how)))[:3]:
            if k<2 or left()<.1*sec or k>=d and k>3: continue
            if k<d: G=Look(N.U[tr],N.A[tr],N.U[hi],N.A[hi],seed=seed) if np.all(np.isfinite(N.U)) else None
            if k<d and (G is None or G.v>max(10*F.v,1e-6)): log(f"    {k} quantities do not carry it ({G.v if G else np.nan:.0e})"); continue
            t1=time.process_time(); c=store.surface(N.U[tr],N.A[tr],1e-9,sec=min(6.,left()*.4),seed=seed); led.append(("surface found" if c else "surface unnamed",0.,time.process_time()-t1))
            for v,e,_ in c:
                if offer(Over(e,[Raw(q) for q in N.V]),N.wrap,N.how+[("surface",)]): ok=True; break
            if ok: break
    out=done(); out["surfaces"]=sorted(surfaces,key=lambda s:s[0]); out["look"]=F; out["root"]=root; return out
def remember(r,X,names,store,frm):
    """what was understood is kept: the pieces as curves, the law under the pattern of its units"""
    if not r["exact"]: return []
    kept=[]
    def walk(p):
        if isinstance(p,Sum): walk(p.a); walk(p.b); return
        if isinstance(p,(Over,Raw)) or p is None: return
        q=value(X,str(p.arg)); kept.append(store.learn(" ".join(p.h),float(np.quantile(q,.02)),float(np.quantile(q,.98)),frm,r["cpu"])); walk(p.arg)
    walk(r["pieces"]); U=getattr(r.get("root"),"first",[]) if r.get("root") is not None else []; 
    if U and not any(h[0]=="law known" for h in r["how"]): kept.append(store.keep(r["e"],U[0],X,frm,r["cpu"]))
    store.log.append(dict(frm=frm,cpu=round(r["cpu"],3),how=[h[0] for h in r["how"]])); return kept
