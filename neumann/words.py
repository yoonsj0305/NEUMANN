"""Laws said in more words than plain sums and products. Three things that belong together:
  sizes first   what stands before the whole as a power (or as a word: cos, sin, exp of one quantity) is taken off before anything is looked at, also where the answer runs over twenty decades and both signs
  words         a relation may hold between the quantities, the answer and one word said about them: w(q), w(a-b), w(a b), w(a/b) ... The words are those that helped before; every law that is understood may bring new ones
  what is left  a law leaves nothing but rounding. If what it leaves can still be foretold, and its own numbers cannot take it up, it is not finished, however small it is"""
import time,math,itertools,numpy as np
from store import value,fit,num,nmse
def rows_ok(V): return np.isfinite(V).all(1)
# ---------------------------------------------------------------- what is left
def foretold(X,r,k=8,m=900,seed=0):
    """share of what is left that the neighbours already tell (0: scatter)"""
    from scipy.spatial import cKDTree; X=X[:m]; r=r[:m]; k=min(k,len(r)//4)
    if k<2: return 0.
    o=np.argsort(np.argsort(r))/len(r); best=0.; U=np.stack([np.log(np.abs(x)+1e-300)*1. if np.all(x>0) and x.max()/x.min()>5 else x for x in X.T],1); U=(U-U.mean(0))/(U.std(0)+1e-300); d=U.shape[1]
    for S in [list(range(d))]+[[j] for j in range(d) if d>1]+[list(c) for c in itertools.combinations(range(d),2) if 2<d<6]:
        p=o[cKDTree(U[:,S]).query(U[:,S],k+1)[1][:,1:]].mean(1); best=max(best,1-float(np.mean((p-o)**2)/np.var(o)))
    return best
def polish(e,X,Y,its=6):
    """its own numbers, as exactly as the rows allow, every row by its own size"""
    t=e.split(); K=[i for i,z in enumerate(t) if num.match(z)]; w=1/(np.abs(Y)+1e-6*np.median(np.abs(Y))+1e-300); said=lambda th:" ".join(repr(float(th[K.index(i)])) if i in K else z for i,z in enumerate(t)); th=np.array([float(t[i]) for i in K]); p=value(X,e)
    if not K or not np.all(np.isfinite(p)): return e
    f=float(np.median(np.abs((p-Y)*w)))
    for _ in range(its):
        J=[]
        for j in range(len(K)): h=1e-6*max(abs(th[j]),1e-9 if th[j]==0 else 0); a,b=th.copy(),th.copy(); a[j]+=h; b[j]-=h; J.append((value(X,said(a))-value(X,said(b)))/(2*h)*w)
        J=np.array(J).T; z=np.linalg.norm(J,axis=0)+1e-300
        if not np.all(np.isfinite(J)): break
        s=np.linalg.lstsq(J/z,(Y-p)*w,rcond=1e-12)[0]/z; hit=False
        for q in (1.,.3):
            a=th+q*s; pa=value(X,said(a)); g=float(np.median(np.abs((pa-Y)*w))) if np.all(np.isfinite(pa)) else np.inf
            if g<.9*f: th,p,f,hit=a,pa,g,True; break
        if not hit: break
    return said(th)
def rounding(e,X,P,h=1e-10):
    """how far off a law may be through rounding alone, usually and at worst: stir its quantities and its own numbers a little, and scale that down"""
    r=np.random.default_rng(1); t=e.split(); size=np.abs(P)+1e-300; o,q=[],[]
    for _ in range(3): u=" ".join(repr(float(z)*(1+h*r.normal())) if num.match(z) and z not in("1.0","-1.0","2.0") else z for z in t); q.append(np.abs(value(X,u)-P)/size); o.append(np.abs(value(X*(1+h*r.normal(size=X.shape)),e)-P)/size)
    k=lambda o:60*np.quantile(np.max(o,0),[.5,.9])*2e-16/h; return np.maximum(np.maximum(k(o),np.minimum(k(q),1e-12)),[1e-11,1e-10]) # a law may not be more brittle than what was measured
def remains(e,X,Y):
    """-> (what the law leaves, as a share of each answer; whether there is something in it; the law with its numbers as exact as can be)"""
    P=value(X,e); size=np.abs(Y)+1e-300; both=lambda P:np.quantile(np.abs(P-Y)/size,[.5,.9]); r=both(P)
    if not np.all(np.isfinite(r)): return 9.,True,e
    if r[0]<1e-11 and r[1]<1e-10: return float(r[0]),False,e
    own=rounding(e,X,P)
    if " F" in e: own=np.maximum(own,[3e-8,1e-6]) # a word without a formula is known no better than that
    if np.all(r<own): return float(r[0]),False,e
    if " F" not in e: g=polish(e,X,Y); q=both(value(X,g)); e,r=(g,q) if q[0]<r[0] or q[0]==r[0] and q[1]<r[1] else (e,r); P=value(X,e)
    if np.all(r<own): return float(r[0]),False,e
    z=(P-Y)/size; i=np.abs(z)>=np.quantile(np.abs(z),.5) if r[0]<own[0] else np.ones(len(z),bool); return float(r[0] if r[0]>=own[0] else r[1]),foretold(X[i],z[i])>.15,e
# ---------------------------------------------------------------- sizes first
def fraction(p,se):
    """a plain power near p"""
    for q in (1,2,3): 
        if abs(p-round(p*q)/q)<max(3.5*se,1e-7): return round(p*q)/q
    return None
def dress(X,Y,most=6000):
    """-> [(powers of the quantities, words {(word,j):power}, quantities the rest depends on)], best first"""
    k=np.flatnonzero((Y!=0)&np.all(X!=0,1)&np.isfinite(Y))[:most]; X,Y=X[k],Y[k]; n,d=X.shape
    if n<150 or d<2: return []
    L=np.log(np.abs(Y)); u=np.log(np.abs(X)); m,s=u.mean(0),u.std(0)+1e-12; z=(u-m)/s; one=np.ones(n); mixed=[j for j in range(d) if X[:,j].min()<0<X[:,j].max()]; g=np.where(np.isin(np.arange(d),mixed),np.sign(X),0.); T=[]
    # words that stand before the whole: they show as the deepest cuts in the answer's size
    W={}; B=np.c_[one,z,z*z]; 
    for _ in range(2):
        r=L-B@np.linalg.lstsq(B,L,rcond=None)[0]; best=None
        for j in range(d):
            if np.abs(X[:,j]).max()<1.5 or np.abs(X[:,j]).max()>1e3: continue
            for w,f in (("cos",np.cos),("sin",np.sin)):
                if (w,j) in W: continue
                c=np.log(np.abs(f(X[:,j]))+1e-300); c2=c-B@np.linalg.lstsq(B,c,rcond=None)[0]; v=1-float((r@c2)**2/((r@r)*(c2@c2)+1e-300)); p=float(r@c2/(c2@c2+1e-300))
                if best is None or v<best[0]: best=(v,w,j,c,p)
        if best is None or best[0]>.97-20/n or abs(best[4])<.4: break
        W[best[1],best[2]]=0.; B=np.c_[B,best[3]]
    def terms(S):
        o=[]
        for a in S:
            o+=[z[:,a]**2,z[:,a]**3]+([g[:,a],g[:,a]*z[:,a]] if a in mixed else [])+([np.cos(X[:,a]),np.sin(X[:,a])] if np.abs(X[:,a]).max()<40 and np.ptp(X[:,a])>1 else [])
            for b in S:
                if b>a: o+=[z[:,a]*z[:,b]]+([g[:,a]*g[:,b]] if a in mixed and b in mixed else [])+([(z[:,a]*z[:,b])*g[:,a]*g[:,b]] if a in mixed and b in mixed else [])+([z[:,a]**2*z[:,b],z[:,a]*z[:,b]**2] if d<6 else [])
        return o
    base=np.c_[one,z] if not W else np.c_[one,z,np.stack([np.log(np.abs(dict(cos=np.cos,sin=np.sin)[w](X[:,j]))+1e-300) for w,j in W],1)]; S=list(range(d))
    def missed(S): A=np.c_[tuple([base]+terms(S))]; q,_=np.linalg.qr(A/(np.linalg.norm(A,axis=0)+1e-300)); r=L-q@(q.T@L); return float(np.mean(r*r))/(1-min(.9,A.shape[1]/n)),A.shape[1]
    v,_=missed(S); out=[]
    while S: # the quantity whose own terms are missed least is a mere factor
        c=[(missed([a for a in S if a!=j])[0],j) for j in S]; w,j=min(c)
        if w>v*(1+12/n**.5*.1)+1e-7*float(np.var(L)): break
        S.remove(j); v=min(v,w)
    A=np.c_[tuple([base]+terms(S))]; c=np.linalg.norm(A,axis=0)+1e-300; b,_,_,_=np.linalg.lstsq(A/c,L,rcond=1e-10); r=L-(A/c)@b; b=b/c; G=np.linalg.pinv((A/c).T@(A/c)); se=np.sqrt(np.abs(np.diag(G))*np.mean(r*r))/c; P=[0.]*d; ok=[]
    for j in range(d):
        if j in S: continue
        p=fraction(b[1+j]/s[j],se[1+j]/s[j]) if se[1+j]/s[j]<.3 else None
        if p is None: S.append(j); continue
        P[j]=p; ok.append(j)
    for i,(w,j) in enumerate(list(W)): p=fraction(b[1+d+i],max(se[1+d+i],.02)); W[w,j]=p if p else 0.
    W={k:p for k,p in W.items() if p}
    if ok or W: out.append((P,W,sorted(S)))
    return out
def taken(X,P,W):
    """the factor in front, and how it is said"""
    f=np.ones(len(X)); t=[]
    for h,x,p in [(f"x{j}",X[:,j],p) for j,p in enumerate(P)]+[(f"x{j} {w}",dict(cos=np.cos,sin=np.sin)[w](X[:,j]),p) for (w,j),p in W.items()]:
        if not p: continue
        whole=p==round(p); f=f*(x**int(p) if whole and p>0 else 1/x**int(-p) if whole else np.abs(x)**p); a=abs(int(p)) if whole else abs(p)
        t+=[(h if a==1 else f"{h} sq" if a==2 else f"{h} cube" if a==3 else f"{h} sq sq" if a==4 else f"{h} sq sq {h} *" if a==5 else f"{h} sq {h} * sq" if a==6 else f"{h} abs {float(a)!r} ^"+(f" {h} *" if False else ""))+(" inv" if p<0 else "")]
    return f," ".join([t[0]]+[f"{q} *" for q in t[1:]]) if t else ""
# ---------------------------------------------------------------- relations with one word in them
PLAIN=[("cos","{} cos"),("exp","{} exp"),("sin","{} sin")]
def places(X):
    """what a word may be said about: each quantity, and any two by difference, sum, product, share"""
    d=X.shape[1]; o=[(f"x{i}",X[:,i]) for i in range(d)]
    with np.errstate(all="ignore"):
        for i in range(d):
            for j in range(i+1,d): o+=[(f"x{i} x{j} -1.0 * +",X[:,i]-X[:,j]),(f"x{i} x{j} *",X[:,i]*X[:,j]),(f"x{i} x{j} +",X[:,i]+X[:,j]),(f"x{i} x{j} inv *",X[:,i]/X[:,j]),(f"x{j} x{i} inv *",X[:,j]/X[:,i])]
    return [(e,q) for e,q in o if np.all(np.isfinite(q))]
def degree(k): return {1:7,2:7,3:6,4:5,5:4,6:4,7:3,8:3}.get(k,2) # as deep as the rows allow
def answers(X,Y):
    """the answer as it is and by its square"""
    s=float(np.sign(Y[0])); o=[(Y,lambda e:e)]
    if np.all(np.sign(Y)==s): return o+[(Y*Y,lambda e:f"{e} abs sqrt {s!r} *")]
    for e_,q in places(X):
        for g in (1.,-1.):
            if np.all(np.sign(q)*g==np.sign(Y)): return o+[(Y*Y,lambda e:f"{e} abs sqrt {e_} * {e_} abs inv * {g!r} *")] # its sign is that of something at hand
    return o
def signed(X,Y,e):
    """the square of an answer of both signs is a share of two sums: times the root of the lower one the answer itself is plain"""
    from relation import obeys; from store import tree,post
    n=tree(e); D=None
    if n[0]=="*" and isinstance(n[2],tuple) and n[2][0]=="inv": D=post(n[2][1])
    if D is None: return None
    q=value(X,D); g=obeys(X,Y*np.sqrt(np.abs(q)),4,1e-12,True); return f"{g} {D} abs sqrt inv *" if g else None
def spoken(X,Y,words,sec,noise=2e-14,log=None,own_places=None):
    """-> a formula, or None"""
    from relation import obeys; t0=time.process_time(); d=X.shape[1]; n=min(len(Y),1000); X,Y=X[:n],Y[:n]; Pl=own_places or places(X); Pl.sort(key=lambda p:len(p[0].split()))
    A=answers(X,Y); 
    for Z,back in A: # as it is and by its square, without any word
        for own in (True,False):
            e=obeys(X,Z,degree(d+1),noise,own)
            if e: return back(e)
    if len(A)==1:
        e=obeys(X,Y*Y,degree(d+1),noise,True); e=e and signed(X,Y,e)
        if e: return e
    top=degree(d+2)
    for deep,w,(h,q) in [(3,w,p) for w in words for p in Pl]+([(top,w,p) for w in words for p in Pl] if top>3 else []): # shallow relations with every word first
            if time.process_time()-t0>sec: return None
            wq=value(q[:,None],w.replace("{}","x0"))
            if not np.all(np.isfinite(wq)) or np.ptp(wq)<1e-9*np.abs(wq).max() or np.median(np.abs(wq))==0 or np.abs(wq).max()>1e12*np.median(np.abs(wq)): continue
            for Z,back in A:
                e=obeys(np.c_[X,wq],Z,min(deep,top),max(noise,3e-9) if " F" in w else noise,True)
                if e and f"x{d}" in e.split(): return back(" ".join(w.replace("{}",h) if t==f"x{d}" else t for t in e.split()))
    return None
def bent(X,Y,sec,noise=1e-13,log=None):
    """the same, where the word has a number of its own in it that no one knows: the relation closes only at the right one"""
    from relation import obeys; t0=time.process_time(); d=X.shape[1]; n=min(len(Y),260); C=[]; big=lambda v:np.median(np.abs(v))+1e-300
    def matrix(V,deg): 
        V=V/np.median(np.abs(V),0); M=[((0,)*V.shape[1],np.ones(len(V)))]; last=M; out=M
        for _ in range(deg): last=[(e[:i]+(e[i]+1,)+e[i+1:],v*V[:,i]) for e,v in last for i in range(V.shape[1]) if not any(e[i+1:])]; out=out+last
        return np.stack([v for _,v in out],1)
    def closes(V,deg):
        A=matrix(V,deg); w=1/(np.abs(A).max(1)+1e-300); A=A*w[:,None]; A=A/(np.linalg.norm(A,axis=0)+1e-300); s=np.linalg.svd(A,compute_uv=False); return s[-1]/s[-2]
    for h,q in places(X[:n]):
        if len(set(t for t in h.split() if t[0]=="x"))<1: continue
        u=q/big(q)
        for w,f in (("exp",np.exp),("cos",np.cos)):
            ks=np.r_[np.geomspace(.02,8,26),-np.geomspace(.02,8,26)] if w=="exp" else np.geomspace(.1,30,60)
            for Z,back in [(Y[:n],None)]:
                deg=3 if d<3 else 2; S=[]
                for k in ks:
                    if time.process_time()-t0>sec: break
                    a=np.clip(k*u,-300,300); v=f(a)
                    if np.abs(v).max()>1e9*np.median(np.abs(v)): S.append(1.); continue
                    S.append(closes(np.c_[X[:n],v,Z],deg))
                S=np.array(S+[1.]*(len(ks)-len(S))); 
                for i in np.argsort(S)[:3]: C.append((S[i]/np.median(S),h,w,f,float(ks[i]/big(q)),float(ks[1]/ks[0]) if w=="exp" else float((ks[1]/ks[0])),q,back,deg))
    for v,h,w,f,k,st,q,back,deg in sorted(C,key=lambda c:c[0])[:8]:
        if time.process_time()-t0>1.6*sec: break
        g=lambda l:math.log(closes(np.c_[X[:n],f(np.clip(math.exp(l)*np.sign(k)*q,-300,300)),Y[:n]],deg)+1e-300); from scipy.optimize import minimize_scalar; l=math.log(abs(k)); D=math.log(st)*1.2
        for _ in range(3): o=minimize_scalar(g,bounds=(l-D,l+D),method="bounded",options=dict(xatol=D*1e-7,maxiter=70)); l=o.x; D*=1e-4
        if o.fun>math.log(1e-7): continue
        kk=math.copysign(math.exp(l),k); e=obeys(np.c_[X[:n],f(kk*q)],Y[:n],deg,1e-9)
        if e and f"x{d}" in e.split(): return " ".join(f"{h} {kk!r} * {w}" if t==f"x{d}" else t for t in e.split())
    return None
# ---------------------------------------------------------------- a law that is only the beginning of another
def beginnings(store):
    """known curves by how they begin: c z^m (1 + b z^s ...) -> [(curve, m, s, b, c)]; made once"""
    B=getattr(store,"begin",None); n=len(store.curves)
    if B is not None and B[0]==n: return B[1]
    E=["x0 1.0 +","x0 1.0 + inv","x0 1.0 + sqrt","x0 1.0 + sqrt inv","x0 exp","x0 1.0 + sq","x0 1.0 + sq inv","x0 1.0 + log"]+[e for e in sorted((e for e in store.bank.e if "F" not in e and not any(num.match(t) and t not in("1.0","-1.0") for t in e.split())),key=lambda e:len(e.split()))[:260]]+[c["e"] for c in store.curves.values() if c["on"] and "F" not in c["e"]][:60]; z=np.array([1e-3,2e-3,4e-3,8e-3])[:,None]; o=[]; seen=set()
    for e in E:
        f=value(z,e)
        if not np.all(np.isfinite(f)) or np.any(f==0): continue
        m=round(math.log(f[1]/f[0],2)*2)/2 if f[1]/f[0]>0 else None
        if m is None or abs(m)>4: continue
        g=f*z[:,0]**-m; # g = c (1 + b z^s)
        d1,d2=g[1]-g[0],g[2]-g[1]
        if abs(d1)<1e-9*abs(g[0]) or d2/d1<=0: continue
        s=round(math.log(d2/d1,2)*2)/2
        if s not in(.5,1.,2.): continue
        c,b=np.linalg.solve(z**(s*np.arange(4)),g)[:2]; c=float(round(c*24)/24) if abs(c*24-round(c*24))<1e-6 and round(c*24) else float(c); b=float(b); k=(m,s,round(b/c,4),round(float(g[3]/c),9))
        if k in seen: continue
        seen.add(k); o.append((e,m,s,b/c,c))
    store.begin=(n,o); return o
def addends(e):
    """the terms of a sum, with what stands before the sum given to each"""
    from store import tree,post
    def go(n):
        if isinstance(n,tuple) and n[0]=="+": return go(n[1])+go(n[2])
        if isinstance(n,tuple) and n[0]=="*":
            a,b=go(n[1]),go(n[2])
            if len(a)>1 and len(b)==1: return [("*",z,b[0]) for z in a]
            if len(b)>1 and len(a)==1: return [("*",a[0],z) for z in b]
        return [n]
    return [post(z) for z in go(tree(e))]
def goeson(e,X,Y,store,sec=1.5,depth=3,names=None,log=None,width=3):
    """e is right but for something small. What does the small thing depend on? Then the whole is e times a curve of that, one that begins as this one does -> a formula that leaves nothing but rounding, or None"""
    from relation import obeys,handful,isfunction; t0=time.process_time(); d=X.shape[1]; todo=[(e,0)]; tried=set(); parts=addends(e); 
    if len(parts)>1: v=[float(np.median(np.abs(value(X,p)))) for p in parts]; o=np.argsort(v)[::-1]; todo=[(" ".join([parts[o[0]]]+[f"{parts[i]} +" for i in o[1:] if (m>>(i if False else list(o).index(i)-1))&1]),0) for m in range(0,2**min(len(parts)-1,3)-1)]+todo # it may have been a beginning already, term by term
    while todo and time.process_time()-t0<sec:
        e,k=todo.pop(0); P=value(X,e); 
        with np.errstate(all="ignore"): r=Y/P-1
        ok=np.isfinite(r)&(P!=0); size=float(np.median(np.abs(r[ok]))) if ok.any() else 9
        if size>.3 or np.quantile(np.abs(r[ok]),.95)<1e-13 or ok.mean()<.8: continue
        X_,P_,Y_,r=X[ok],P[ok],Y[ok],r[ok]; w=np.abs(r)>2e-13 if size<1e-10 else np.abs(r)>1e-12 # rows where it is more than rounding
        w&=np.abs(r)<=max(.02,np.quantile(np.abs(r),.6)); Q=[]
        if w.sum()<60: continue
        U,R=X_[w],r[w]; own=np.abs(R).max()+2e-16/np.median(np.abs(R)); 
        if np.all(U!=0): # a product of powers, on top of a constant that is not known either
            A=np.c_[np.ones(len(X_)),np.log(np.abs(X_))]; H=np.linalg.pinv(A); lo,hi=np.quantile(r,[0,1]); D=hi-lo+1e-300; best=(9.,None,None)
            floor=60*max(2e-16,float(np.quantile(np.abs(r),.02)) if size<1e-13 else 0.)
            for c0 in [0.]+[lo-D*10.**g for g in np.arange(-9,1,.5)]+[hi+D*10.**g for g in np.arange(-9,1,.5)]:
                u=np.abs(r-c0)>floor
                if u.sum()<60: continue
                l=np.log(np.abs(r[u]-c0)); b=H@l if u.all() else np.linalg.lstsq(A[u],l,rcond=None)[0]; q=float(np.median(np.abs(A[u]@b-l))/(np.std(l)+1e-300))
                if q<best[0]: best=(q,c0,b)
            if best[0]<.05:
                for _ in range(3): u=np.abs(r-best[1])>floor; l=np.log(np.abs(r-best[1])+1e-300); j=np.abs(A@best[2]-l); u&=j<=3*np.median(j[u])+1e-9; best=(best[0],best[1],np.linalg.lstsq(A[u],l[u],rcond=None)[0])
                p=[fraction(v,.03) for v in best[2][1:]]
                if None not in p: 
                    _,t=taken(X_,p,{}); t and Q.append(t)
        i=np.argsort(np.abs(R))[::-1][:1000] # or something that is said in a few words
        t=few_terms([(said,T) for T,said in simple_terms(U)],R,max(30*2e-16/float(np.median(np.abs(R))),3*float(np.abs(R).max()))) if len(U)>=80 else None
        if t: Q.append(t)
        for t in Q:
            if (e,t) in tried: continue
            tried.add((e,t)); q=value(X_,t); q=q/np.median(np.abs(q)); qm=float(np.median(np.abs(value(X_,t)))); a=float(np.linalg.lstsq(np.c_[np.ones(len(q)),q],r,rcond=None)[0][1]); C=[]
            if not np.all(np.isfinite(q)) or a==0: continue
            for f,m,s,b,c in beginnings(store):
                if s!=1 and a/b*np.median(q)<0: continue
                z_=lambda a:(a*q/b if s==1 else np.sqrt(np.abs(a*q/b)) if s==2 else (a*q/b)**2)
                if m!=round(m) and np.any(z_(a)<0): continue
                def h(a): 
                    z=z_(a); return value(z[:,None],f)/(c*z**(int(m) if m==round(m) else m))
                with np.errstate(all="ignore"):
                    y=1+r; g=a; v=9.
                    for _ in range(4): # its two numbers, how much and how large
                        h0=h(g); h1=(h(g*(1+1e-5))-h0)/1e-5; J=np.c_[h0/y,h1/y]
                        if not np.all(np.isfinite(J)): break
                        th=np.linalg.lstsq(J,np.ones(len(y)),rcond=1e-14)[0]; v=min(v,float(np.median(np.abs(J[:,0]/np.median(J[:,0])-1)))); g=g*(1+th[1]/th[0]) if th[0] else g
                te=f"{t} {float(g/b/qm)!r} *"+("" if s==1 else " abs sqrt" if s==2 else " sq")
                if np.isfinite(v) and v<9: C.append((v,len(f.split()),f,te,m,c))
            C.sort(key=lambda c:(max(-14.5,math.floor(math.log10(c[0]+1e-17)*2)/2),c[1]))
            good=[]; next_=[]
            for v,_,f,te,m,c in [c for c in C if c[0]<=4*C[0][0]+1e-15][:90]:
                if v>.3*size: break
                body=" ".join(te if x=="x0" else x for x in f.split()); g=f"{e} {body} * {float(1/c)!r} *"+("" if m==0 else f" {te} "+(f"abs {abs(m)!r} ^" if abs(m)!=1 else "")+(" inv" if m>0 else "")+" *"); g=" ".join(g.split()); g=polish(g,X_,Y_); left,more,g=remains(g,X,Y)
                if log: log(f"      it goes on: {left:.0e} left, {'more' if more else 'nothing'} in it: {g[:150]}")
                if not more and (left<1e-11 or left<1e-3*size): good.append((left,g)); continue
                if left<.1*size and k+1<depth: next_.append((left,g,k+1))
            todo+=[(g,k_) for _,g,k_ in sorted(next_)[:2]]
            if good: m=min(good)[0]; return min((len(g.split()),g) for l,g in good if l<=max(3*m,1e-15))[1] # of those that say the same here the plainest
        todo.sort(key=lambda z:z[1])
    return None
def simple_terms(X):
    """products of at most three quantities (and one wave of one of them)"""
    d=X.shape[1]; o=[]; H=[(np.ones(len(X)),"1.0")]+[(X[:,i],f"x{i}") for i in range(d)]; B=H+[(X[:,i]*X[:,j],f"x{i} x{j} *") for i in range(d) for j in range(i,d)]
    if d<4: B+=[(X[:,i]*X[:,j]*X[:,k],f"x{i} x{j} * x{k} *") for i in range(d) for j in range(i,d) for k in range(j,d)]
    W=[(np.cos(X[:,i]),f"x{i} cos") for i in range(d) if 1<np.abs(X[:,i]).max()<100]+[(np.sin(X[:,i]),f"x{i} sin") for i in range(d) if 1<np.abs(X[:,i]).max()<100]; return B+[(b*w,f"{w_} {n} *" if n!="1.0" else w_) for w,w_ in W for b,n in H+[h for h in B[1+d:] if len(B)<30]]
def few_terms(L,R,tol,most=3):
    """R as a sum of at most three of the terms, to the share tol of each row: one, then every pair, then one more"""
    w=1/(np.abs(R)+1e-3*np.median(np.abs(R))); A=np.stack([v*w for _,v in L],1); y=R*w; z=np.linalg.norm(A,axis=0)+1e-300; A=A/z; G=A.T@A; g=A.T@y; yy=float(y@y)
    def fits(S):
        b=np.linalg.lstsq(A[:,S],y,rcond=None)[0]; m=float(np.median(np.abs(A[:,S]@b-y)))
        if not(m<max(3*tol,1e-9) and m<.05): return None
        b=b/z[S]; o=[f"{L[i][0]} {float(v)!r} *" for i,v in zip(S,b) if L[i][0]!="1.0"]; return " ".join([o[0]]+[f"{t} +" for t in o[1:]]) if o else None
    i=int(np.argmax(g*g)); t=fits([i])
    if t: return t
    D=1-G*G; W=np.where(D>1e-10,(g[:,None]**2+g[None]**2-2*g[:,None]*g[None]*G)/np.where(D>1e-10,D,1),0); S=[int(k) for k in np.unravel_index(int(np.argmax(np.triu(W,1))),W.shape)]; t=fits(S)
    if t: return t
    U=np.linalg.qr(A[:,S])[0]; r=y-U@(U.T@y); B=A-U@(U.T@A); n=(B*B).sum(0); return fits(S+[int(np.argmax(np.where(n>1e-10,(r@B)**2/(n+1e-300),0)))])
