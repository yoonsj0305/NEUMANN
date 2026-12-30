"""A record in time whose numbers carry scatter: what drives each quantity?
The change itself cannot be read any more, only what it adds up to over a while. So candidates are read from stretches of the record, and the judge is always the same: put to work again from the start of every stretch, the law has to retell the numbers as they were written down, up to their scatter."""
import time,math,itertools,numpy as np
from store import value,num
from rough import library,fewest,shares,every
class Stretches:
    """the record cut into stretches, each told again by the law from its own start"""
    def __init__(s,runs,K):
        s.d=runs[0][1].shape[1]; A=[]
        for t,Z in runs:
            for i in np.array_split(np.arange(len(t)),K): A.append((t[i],Z[i])) if len(i)>4 else None
        s.m=min(len(t) for t,_ in A); s.h=np.array([np.diff(t[:s.m]) for t,_ in A]); s.Z=np.stack([Z[:s.m] for _,Z in A])
    def tell(s,F,th,U0,sub=1):
        """F: one formula for each quantity, its numbers as further quantities; th: (rows, numbers); U0 (rows,d); stretches repeat over the rows"""
        n=len(U0); H=np.tile(s.h,(n//len(s.h),1)); u=U0.copy(); O=[u]; f=lambda u:np.stack([value(np.c_[u,th],e) for e in F],1)
        for k in range(s.m-1):
            for _ in range(sub): h=H[:,k:k+1]/sub; a=f(u); b=f(u+h/2*a); c=f(u+h/2*b); e=f(u+h*c); u=u+h/6*(a+2*b+2*c+e); u=np.where(np.isfinite(u)&(np.abs(u)<1e9),u,1e9)
            O.append(u)
        return np.stack(O,1)
    def settle(s,F,th,sig,U0=None,its=8,sub=1):
        """numbers and starts, settled on all stretches together -> (misses in scatters squared, summed; numbers; starts; what is left)"""
        K=len(s.Z); P=len(th); d=s.d; U0=s.Z[:,0].copy() if U0 is None else U0; mu=1e-3; 
        def run(th,U0,J=False):
            if not J: T=s.tell(F,np.tile(th,(K,1)),U0,sub); return (s.Z-T)/sig
            hs=1e-5*np.maximum(np.abs(th),1e-3); hu=1e-5*sig*100; TH=np.tile(th,(K*(1+P+d),1)); U=np.tile(U0,(1+P+d,1))
            for p in range(P): TH[K*(1+p):K*(2+p),p]+=hs[p]
            for j in range(d): U[K*(1+P+j):K*(2+P+j),j]+=hu[j]
            T=s.tell(F,TH,U,sub).reshape(1+P+d,K,s.m,d); return (s.Z-T[0])/sig,[(T[1+p]-T[0])/hs[p]/sig for p in range(P)],[(T[1+P+j]-T[0])/hu[j]/sig for j in range(d)]
        r,Jt,Ju=run(th,U0,True); f=float((r*r).sum())
        if not np.isfinite(f): return np.inf,th,U0,r
        for _ in range(its):
            A=np.zeros((P+K*d,P+K*d)); g=np.zeros(P+K*d) # every stretch has its own start, all share the numbers
            Jt_=np.stack([j.reshape(K,-1) for j in Jt],2) if P else np.zeros((K,s.m*d,0)); Ju_=np.stack([j.reshape(K,-1) for j in Ju],2); R=r.reshape(K,-1); A[:P,:P]=np.einsum("kia,kib->ab",Jt_,Jt_); g[:P]=np.einsum("kia,ki->a",Jt_,R)
            for k in range(K): q=slice(P+k*d,P+k*d+d); A[q,q]=Ju_[k].T@Ju_[k]; A[:P,q]=Jt_[k].T@Ju_[k]; A[q,:P]=A[:P,q].T; g[q]=Ju_[k].T@R[k]
            ok=False
            if not np.all(np.isfinite(A)): break
            for _ in range(6):
                D=A+np.diag(mu*np.diag(A)+1e-12); 
                try: st=np.linalg.solve(D,g)
                except np.linalg.LinAlgError: mu*=10; continue
                a,b=th+st[:P],U0+st[P:].reshape(K,d); q=run(a,b); f2=float((q*q).sum())
                if np.isfinite(f2) and f2<f: ok=True; break
                mu=max(mu*8,1e-6)
            if not ok: break
            done=f-f2<1e-3*f+.01; th,U0,f=a,b,f2; mu=max(mu/10,1e-9)
            if done: r=q; break
            r,Jt,Ju=run(th,U0,True)
        s.C=np.linalg.pinv(A+1e-12*np.diag(np.diag(A)+1e-12),hermitian=True)[:P,:P] if np.all(np.isfinite(A)) else None; return f,th,U0,run(th,U0)
class Alone(Stretches):
    """one quantity told again by itself, while the others go as the record says: then a wrong law for one does not spoil the judgement of another"""
    def __init__(s,runs,S,K,j):
        super().__init__(runs,K); q=Stretches([(t,z) for (t,_),z in zip(runs,S)],K); s.S,s.j=q.Z,j; s.Z=s.Z[:,:,j:j+1]; s.d=1
    def tell(s,F,th,U0,sub=1):
        n=len(U0)//len(s.h); H=np.tile(s.h,(n,1)); S=np.tile(s.S,(n,1,1)); u=U0.copy(); O=[u]
        def f(u,a): q=a.copy(); q[:,s.j]=u[:,0]; return value(np.c_[q,th],F[0])[:,None]
        for k in range(s.m-1):
            h=H[:,k:k+1]; A,B=S[:,k],S[:,k+1]; M=(A+B)/2 if k==0 or k+2>=s.m else (9*(A+B)-S[:,k-1]-S[:,k+2])/16; a=f(u,A); b=f(u+h/2*a,M); c=f(u+h/2*b,M); e=f(u+h*c,B); u=u+h/6*(a+2*b+2*c+e); u=np.where(np.isfinite(u)&(np.abs(u)<1e9),u,1e9); O.append(u)
        return np.stack(O,1)
def smooth(t,z,pieces=9):
    """the record without its scatter, and its change; every part as smooth as that part asks for"""
    from scipy.interpolate import make_smoothing_spline; m,s=z.mean(),z.std()+1e-300; y=(z-m)/s; n=len(t); L=max(40,int(1.6*n/pieces)); C=np.linspace(0,n-1,pieces if n>160 else 1); a=np.zeros(n); b=np.zeros(n); w=np.zeros(n)
    if len(C)==1: f=make_smoothing_spline(t,y); return f(t)*s+m,f.derivative()(t)*s
    for c in C:
        i=np.arange(max(0,int(c-L)),min(n,int(c+L)+1)); f=make_smoothing_spline(t[i],y[i]); g=np.maximum(1-np.abs(i-c)/L,1e-3)**2; a[i]+=g*f(t[i]); b[i]+=g*f.derivative()(t[i]); w[i]+=g
    return a/w*s+m,b/w*s
def moving(runs,words,sec=30.,log=None):
    """runs: [(times, numbers)] -> dict(formulas, chi: misses in scatters squared for each number written down, white: is what is left mere scatter, scatter) or None"""
    t0=time.process_time(); d=runs[0][1].shape[1]; S,D,W=[],[],[]; sig=np.zeros(d); N=0; parts=[]
    for t,Z in runs:
        A=[smooth(t,Z[:,j]) for j in range(d)]; s=np.stack([a for a,_ in A],1); q=np.stack([b for _,b in A],1); e=(slice(max(4,len(t)//60),-max(4,len(t)//60))); S.append(s); D.append(q); r=Z-s; sig+=((r[1:]-r[:-1])**2).sum(0)/2; N+=len(t)-1; parts.append((t,Z,s,e))
    sig=np.sqrt(sig/N)+1e-300; X=np.concatenate(S); w_=[w for w in words if w in("{} sin","{} cos")] if np.abs(X).max()<40 else []; L=library(X,w_); big=np.abs(X).max(0)
    L+=[(f"x{i} abs sqrt",np.sqrt(np.abs(X[:,i])),3) for i in range(d) if X[:,i].min()>0]
    L=[z for z in L if "inv" not in z[0].split() and "exp" not in z[0].split()][:260]; at=np.cumsum([0]+[len(s) for s in S]); B=[];C=[]
    for (t,Z,s,e),a,b in zip(parts,at[:-1],at[1:]): # stretches: a bump over each; what the change adds up to under it is read from the numbers as they are
        M=np.stack([v[a:b] for _,v,_ in L],1); n=len(t); h=np.gradient(t)
        for frac in (.02,.04,.08,.16):
            k=max(5,int(n*frac/2))
            for c in np.linspace(k,n-1-k,min(150,int(3/frac)+20)).astype(int): i=slice(c-k,c+k+1); x=(t[i]-t[c])/(t[i][-1]-t[c]); g=np.maximum(1-x*x,0)**3; dg=-6*x*np.maximum(1-x*x,0)**2/(t[i][-1]-t[c]); u=np.sqrt((dg*dg*h[i]**2).sum())+1e-300; B.append((g*h[i])@M[i]/u); C.append(-((dg*h[i])@Z[i])/u)
    P_=[i for i,z in enumerate(L) if not({'sin','cos','sq'}&set(z[0].split()) and '-1.0' in z[0].split()) and not({'sin','cos'}&set(z[0].split()))][:16 if d<3 else 20]; B,C=np.array(B),np.array(C); one=np.ones(len(B)); F=[]
    for j in range(d):
        y=C[:,j]/sig[j]; o=fewest([(t,B[:,i],c) for i,(t,_,c) in enumerate(L)],y,one,len(B),most=min(6,3+d)) if len(L)>len(P_) else []; o=[(f,I,b) for f,I,b in o]
        for k in range(1,min(6,len(P_)+1)): # every choice of a few plain terms
            Q=[tuple(P_[i] for i in q) for q in itertools.combinations(range(len(P_)),k)][:40000]; e,b=every(B,y,Q); o+=[(float(e[i]),list(Q[i]),b[i]) for i in np.argsort(e)[:2]]
        neff=len(B)/4; score=lambda f,I:neff/2*math.log(max(f,0)+1)+1.5*len(I)+.5*sum(L[i][2]+2*("sin" in L[i][0] or "cos" in L[i][0]) for i in I); o.sort(key=lambda q:score(*q[:2])); F.append([dict(kind="sum",T=[L[i][0] for i in I],b=np.array(b)*sig[j]) for f,I,b in o[:7]])
        F[j]+=shares(X,np.concatenate(D)[:,j],[(t,v,c) for t,v,c in [L[i] for i in P_] if c<=4])[:6]
    K=max(2,int(round(min(12,N/60)/len(runs)))); G=Stretches(runs,K); n=G.Z.size
    def said(c,k0): # with its numbers as further quantities
        if c["kind"]=="sum": return " ".join(f"{t} x{k0+i} *"+(" +" if i else "") for i,t in enumerate(c["T"])) or "0.0",list(c["b"])
        o=[]; th=[]
        for t in c["e"].split():
            if num.match(t) and t not in("1.0","-1.0"): o.append(f"x{k0+len(th)}"); th.append(float(t))
            else: o.append(t)
        return " ".join(o),th
    for j in range(d): # each by itself first, and what nobody misses there goes
        A=Alone(runs,S,K,j); m=A.Z.size; done={}
        def own(c):
            key=str((c.get("T"),c.get("e")))
            if key not in done:
                e,q=said(c,d); f,th,_,_=A.settle([e],np.array(q,float),sig[j:j+1],its=5)
                if c["kind"]=="sum": c=dict(c,b=np.array(th))
                done[key]=(f/2/max(1.,own.c)+.75*math.log(m)*len(th)+.35*len(e.split()),f/m,c)
            return done[key]
        own.c=1.; q=sorted([own(c) for c in F[j]],key=lambda z:z[0]); own.c=max(1.,min(q[0][1],3.)); done.clear(); q=sorted([own(c) for _,_,c in q],key=lambda z:z[0]) # the scatter may be larger than it looked
        q+=[own(dict(kind="sum",T=list(c["top"][0]),b=c["top"][1])) for _,_,c in q[:4] if c["kind"]=="share"]; q.sort(key=lambda z:z[0]) # is anything below the line needed at all?
        for i in range(min(2,len(q))):
            b=q[i]
            while b[2]["kind"]=="sum" and len(b[2]["T"])>1:
                c=b[2]; z=min((own(dict(kind="sum",T=c["T"][:i_]+c["T"][i_+1:],b=np.delete(c["b"],i_))) for i_ in range(len(c["T"]))),key=lambda z:z[0])
                if z[0]>=b[0]: break
                b=z
            q.append(b)
        q.sort(key=lambda z:z[0]); seen=set(); F[j]=[c for _,_,c in q if not(str((c.get("T"),c.get("e"))) in seen or seen.add(str((c.get("T"),c.get("e")))))][:5]
    memo={}; C_={}; fine=[1]
    def judge(P,its=6): # one candidate for each quantity, put to work
        key=str([(c.get("T"),c.get("e")) for c in P])
        if key in memo: return memo[key]
        E=[];th=[]
        for c in P: e,q=said(c,d+len(th)); E.append(e); th+=q
        f,th,U0,r=G.settle(E,np.array(th,float),sig,its=its,sub=fine[0]); C_[key]=G.C; memo[key]=(f/2+.5*math.log(n)*len(th)*1.5+.35*sum(len(e.split()) for e in E),f,th,E,r); return memo[key]
    now=[f[0] for f in F]; best=judge(now)
    if np.isfinite(best[1]): # are the steps short enough that what is missed is not missed by the working-out itself?
        T=np.tile(best[2],(len(G.Z),1)); q=[G.tell(best[3],T,G.Z[:,0].copy(),k) for k in(1,3)]; off=np.abs(q[0]-q[1])/sig; off=float(np.quantile(off[np.isfinite(off)],.95)) if np.isfinite(off).any() else 0.
        if off>.05: fine[0]=2 if off<.8 else 3; memo.clear(); best=judge(now)
    for turn in range(4): # change one of them at a time as long as it helps
        c=best[1]/n
        if turn and (1.02<c<1.6 or .5<c<.97): sig=sig*math.sqrt(c); memo.clear(); best=judge(now) # the scatter is a little larger than it looked
        was=best[0]
        for j in range(d):
            for c in F[j]:
                if time.process_time()-t0>sec: break
                q=judge(now[:j]+[c]+now[j+1:]); 
                if q[0]<best[0]-.5: best,now=q,now[:j]+[c]+now[j+1:]
        for j in range(d): # and leave out what nobody misses
            c=now[j]
            if c["kind"]=="share": z=dict(kind="sum",T=list(c["top"][0]),b=c["top"][1]); q=judge(now[:j]+[z]+now[j+1:]); best,now,c=(q,now[:j]+[z]+now[j+1:],z) if q[0]<best[0]+2 else (best,now,c)
            go=c["kind"]=="sum" and len(c["T"])>1
            while go and time.process_time()-t0<sec:
                go=False; Q=[(judge(now[:j]+[dict(kind="sum",T=c["T"][:i]+c["T"][i+1:],b=np.delete(c["b"],i))]+now[j+1:]),i) for i in range(len(c["T"]))]; q,i=min(Q,key=lambda q:q[0][0])
                if q[0]<best[0]: best=q; c=dict(kind="sum",T=c["T"][:i]+c["T"][i+1:],b=np.delete(c["b"],i)); now[j]=c; go=len(c["T"])>1
        if log: log(f"    {best[1]/n:.3f} scatters squared a number: {[c.get('T') or c.get('e') for c in now]}")
        if best[0]>was-.5 and turn: break
    _,f,th,E,r=best; k=d; text=[]
    for e in E: text.append(" ".join(repr(float(th[int(t[1:])-d])) if t[0]=="x" and t[1:].isdigit() and int(t[1:])>=d else t for t in e.split()))
    # does another law retell the record as well, and say something else a little beside it?
    others=[]; far=np.concatenate([X*1.15,X*.85])[::max(1,len(X)//200)]; sd=np.std(np.concatenate(D),0)+1e-300; say=lambda E,th:np.stack([value(np.c_[far,np.tile(th,(len(far),1))],e) for e in E],1); mine=say(E,th)
    for q in memo.values():
        if q[0]<best[0]+6 and q is not best and np.isfinite(q[1]):
            w=float(np.max(np.sqrt(np.median(((say(q[3],q[2])-mine)/sd)**2,0)))); others.append(w) if np.isfinite(w) else None
    key=next(k for k,q in memo.items() if q is best); Cv=C_[key]; loose=9.
    if Cv is not None and len(th): J=[]; [J.append((say(E,th+h*np.eye(len(th))[i])-mine)/h) for i in range(len(th)) for h in [1e-5*max(abs(th[i]),1e-3)]]; J=np.stack(J,2); loose=float(np.max(np.median(np.sqrt(np.maximum(np.einsum("njp,pq,njq->nj",J,Cv,J),0)),0)/sd)) # how loosely its numbers are held, seen from a little beside the record
    if not np.isfinite(loose): loose=9.
    c=[abs(float((r[:,1:,j]*r[:,:-1,j]).mean()/(r[:,:,j]**2).mean())) for j in range(d)]; return dict(loose=loose,others=max(others,default=0.),e=text,chi=f/(n-len(th)-G.Z.shape[0]*d),white=max(c),scatter=sig,cpu=time.process_time()-t0)
