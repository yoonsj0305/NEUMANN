"""A record in time whose numbers carry scatter: what drives each quantity?
The change itself cannot be read any more, only what it adds up to over a while. So terms are read from what they add up to, and the judge is always the same: put to work again from the start of every stretch, the law has to retell the numbers as they were written down, up to their scatter.
Look and law help each other: a smooth look takes the first scatter off, the law read from it retells the record better than any look could, and from there it is read once more. Laws that retell it equally well are told apart by how such things are usually said (sayings.py); those that stay in the race are kept, with what each has to say for it."""
import time,math,itertools,numpy as np
from scipy.linalg import eigh
from core import value,walk
from store import num
from terms import few,hopeful,nudged,sharpened,missed,bare,told,back
from sayings import phrases,learned,Tongue,summed,blank,pieces,simpler,said
from sense import Sense,feel,read
from met import changes,same
from axiom import alike,ratio,SAID,believed
# ---------------------------------------------------------------- a smooth look at each quantity
from functools import lru_cache
@lru_cache(28)
def uniform_eigensystem(grid,l):
    t=np.frombuffer(grid,dtype=np.float64)
    a=math.sqrt(7)*(np.abs(t[:,None]-t[None,:])/l)
    return np.linalg.eigh((1+a+.4*a*a+a**3/15)*np.exp(-a)+3.)

_NOISE=np.geomspace(1e-12,1e4,65)
class Smoothed:
    """a curve through scattered numbers, each stretch as smooth as it asks for. w: how the scatter goes along the record, up to its size"""
    def __init__(s,t,z,w,L=110,near=None):
        s.t,s.m,s.k=t,z.mean(),z.std()+1e-300; y=(z-s.m)/s.k; n=len(t); c=np.linspace(0,n,max(1,int(round(n/L)))+1).astype(int); s.P=[]; s.at=[]; s.f=0.; w=w/np.median(w)
        for a,b in zip(c[:-1],c[1:]):
            i=np.arange(max(0,a-L//2),min(n,b+L//2)); T=t[i[-1]]-t[i[0]]; best=None; d=np.abs(t[i][:,None]-t[i][None]); lw=np.log(w[i]).sum()
            Ls=T*np.geomspace(.015,1.5,14); done={}; o=len(s.P); todo=[1,4,7,10] if near is None else [min(max(near[o]+k,0),13) for k in (-1,0,1)]
            while todo: # lengths: first a few, then those beside the best
                h=todo.pop(0)
                if h in done: continue
                l=Ls[h]
                if t.dtype==np.float64 and np.all(w[i]==1):
                    v,Q=uniform_eigensystem(t[i].tobytes(),l)
                else:
                    K=s.kern(d/l)+3.
                    v,Q=np.linalg.eigh(K/w[i][:,None]/w[i][None])
                u=(Q.T@(y[i]/w[i]))**2
                q=np.maximum(v,0)[None,:]+_NOISE[:,None]
                A=(u/q).mean(1)+1e-30
                fs=.5*np.log(q).sum(1)+.5*len(i)*np.log(A)
                k=int(fs.argmin())
                done[h]=fs[k]
                if best is None or fs[k]<best[0]: best=(fs[k],l,A[k],A[k]*_NOISE[k])
                if not todo: a_=min(done,key=done.get); todo=[k for k in (a_-1,a_+1) if 0<=k<14 and k not in done]
            s.at.append(min(done,key=done.get))
            f,l,A,B=best; s.f+=(f+lw)*(b-a)/len(i); C=A*(s.kern(d/l)+3.)+np.diag(B*w[i]**2); s.P.append((t[a],t[b-1],i,l,A,np.linalg.solve(C,y[i]),B))
        s.f+=n*math.log(s.k); s.scatter=math.sqrt(np.median([p[6] for p in s.P]))*s.k*w
    def kern(s,q): a=math.sqrt(7)*q; return (1+a+.4*a*a+a**3/15)*np.exp(-a)
    def __call__(s,x):
        o=np.zeros(len(x)); W=np.zeros(len(x)); T=(s.t[-1]-s.t[0])/len(s.P)
        for a,b,i,l,A,al,_ in s.P:
            g=np.exp(-.5*(np.maximum(0,np.maximum(a-x,x-b))/(.12*T))**2)+1e-9; g=np.where((x<s.t[i[0]])|(x>s.t[i[-1]]),1e-12 if len(s.P)>1 else 1,g); o+=g*(A*(s.kern(np.abs(x[:,None]-s.t[i][None])/l)+3.)@al); W+=g
        return o/W*s.k+s.m
def sized(z): q=np.abs(z); return np.median(np.stack([np.r_[np.full(max(-k,0),q[0]),q[max(k,0):len(q)+min(k,0)],np.full(max(k,0),q[-1])] for k in range(-3,4)]),0) # its size hereabouts
SEEN={}
def looked(t,z):
    """a record that was looked at once need not be looked at again"""
    k=(t.dtype.str,z.dtype.str,t.tobytes(),z.tobytes())
    if k not in SEEN:
        if len(SEEN)>80: [SEEN.pop(q) for q in list(SEEN)[:40]]
        SEEN[k]=looked_(t.copy(),z.copy())
    return SEEN[k]
def looked_(t,z):
    """-> (the look, scatter of every number). The scatter may be the same everywhere, or go with the size of the number: whichever makes the record more likely"""
    q=np.abs(z); m=sized(z); F=Smoothed(t,z,np.ones(len(t))); F=min([F]+[Smoothed(t,z,w,near=F.at) for w in (m+.03*q.max(),m+1e-3*q.max())],key=lambda F:F.f)
    if abs(np.sign(z).sum())==len(z) and q.max()>8*q.min(): # by its size
        S=Smoothed(t,np.log(q),np.ones(len(t)))
        if S.f+np.log(q).sum()<F.f-2: g=np.sign(z[0]); return (lambda x:g*np.exp(S(x))),np.maximum(S.scatter*np.exp(S(t)),1e-300)
    return F,np.maximum(F.scatter,1e-300)
# ---------------------------------------------------------------- putting laws to work
class Stretches:
    """the record cut into stretches, each told again by the law from its own start. alone: one quantity only, while the others go as the look says"""
    def __init__(s,runs,looks,sig,K,sub=1,alone=None):
        A=[]; s.sub=sub
        for (t,Z),S,g in zip(runs,looks,sig):
            for i in np.array_split(np.arange(len(t)),K): A.append((t[i],Z[i],g[i],S)) if len(i)>4 else None
        s.m=min(len(a[0]) for a in A); m=s.m; s.t=np.array([a[0][:m] for a in A]); s.h=np.diff(s.t); j=slice(None) if alone is None else slice(alone,alone+1); s.j=alone; s.Z=np.stack([a[1][:m,j] for a in A]); s.g=np.stack([a[2][:m,j] for a in A]); s.d=s.Z.shape[2]; s.U0=np.stack([a[3](a[0][:1])[0,j] for a in A])
        if alone is not None: q=np.arange(2*sub)/(2*sub); s.S=np.stack([np.r_[S(np.r_[(t[:m-1,None]+np.diff(t[:m])[:,None]*q).ravel(),t[m-1]])][None][0] for t,_,_,S in A]) # the others, at every step and half step
    def tell(s,F,th,U0): return walk(F,U0,th,s.h,s.sub,s.j,None if s.j is None else s.S)
    def begun(s,F,th):
        """where each stretch begins: as the look says or as was read, whichever these laws carry closer to the rest. In a wild record a look is easily off, and a small miss grows"""
        a,b=s.U0,s.Z[:,0]; T=np.tile(np.asarray(th,float),(2*len(a),1)); X=s.tell(F,T,np.r_[a,b]) if s.j is None else walk(F,np.r_[a,b],T,np.r_[s.h,s.h],s.sub,s.j,np.r_[s.S,s.S]); e=(np.minimum(np.abs((np.r_[s.Z,s.Z]-X)/np.r_[s.g,s.g]),1e6)**2).sum((1,2)); e=np.where(np.isfinite(e),e,np.inf).reshape(2,-1); return np.where((e[1]<e[0])[:,None],b,a).copy()
    def settle(s,F,th,U0=None,its=8,tie=None):
        """numbers and starts, settled on all stretches together -> (misses in scatters squared, summed; numbers; starts; what is left; how loosely the numbers are held). tie: (M,c), the numbers are M p + c"""
        K=len(s.Z); d=s.d; U0=s.begun(F,th) if U0 is None else U0; mu=1e-3; M,c0=tie if tie else (np.eye(len(th)),np.zeros(len(th))); p=np.linalg.lstsq(M,th-c0,rcond=None)[0] if len(th) and M.shape[1] else np.zeros(M.shape[1]); c0=c0 if M.shape[1] or not tie else np.array(tie[1]); P=len(p); sg=s.g
        def run(p,U0): T=s.tell(F,np.tile(M@p+c0,(K,1)),U0); return (s.Z-T)/sg
        def slope(p,U0):
            hs=1e-5*np.maximum(np.abs(p),1e-3); hu=1e-4*np.median(sg,(0,1))+1e-9*np.abs(U0).max(0)+1e-300; TH=np.tile(p,(K*(1+P+d),1)); U=np.tile(U0,(1+P+d,1))
            for q in range(P): TH[K*(1+q):K*(2+q),q]+=hs[q]
            for j in range(d): U[K*(1+P+j):K*(2+P+j),j]+=hu[j]
            T=s.tell(F,TH@M.T+c0,U).reshape(1+P+d,K,s.m,d); return (s.Z-T[0])/sg,[(T[1+q]-T[0])/hs[q]/sg for q in range(P)],[(T[1+P+j]-T[0])/hu[j]/sg for j in range(d)]
        r,Jt,Ju=slope(p,U0); f=float((r*r).sum()); A=None
        if not np.isfinite(f): return np.inf,th,U0,r,None
        for _ in range(its):
            A=np.zeros((P+K*d,P+K*d)); g=np.zeros(P+K*d); Jt_=np.stack([j.reshape(K,-1) for j in Jt],2) if P else np.zeros((K,s.m*d,0)); Ju_=np.stack([j.reshape(K,-1) for j in Ju],2); q_=r.reshape(K,-1); A[:P,:P]=np.einsum("kia,kib->ab",Jt_,Jt_); g[:P]=np.einsum("kia,ki->a",Jt_,q_)
            for k in range(K): q=slice(P+k*d,P+k*d+d); A[q,q]=Ju_[k].T@Ju_[k]; A[:P,q]=Jt_[k].T@Ju_[k]; A[q,:P]=A[:P,q].T; g[q]=Ju_[k].T@q_[k]
            if not np.all(np.isfinite(A)): A=None; break
            ok=False
            for _ in range(6):
                try: st=np.linalg.solve(A+np.diag(mu*np.diag(A)+1e-300),g)
                except np.linalg.LinAlgError: mu*=10; continue
                a,b=p+st[:P],U0+st[P:].reshape(K,d); q=run(a,b); f2=float((q*q).sum())
                if np.isfinite(f2) and f2<f: ok=True; break
                mu=max(mu*8,1e-6)
            if not ok: break
            done=f-f2<1e-3*f+.01; p,U0,f=a,b,f2; mu=max(mu/10,1e-9)
            if done: r=q; break
            r,Jt,Ju=slope(p,U0)
        C=None
        if A is not None: D=np.sqrt(np.diag(A))+1e-300; C=np.linalg.pinv(A/D[:,None]/D[None]+1e-12*np.eye(len(D)),hermitian=True)/D[:,None]/D[None]; C=M@C[:P,:P]@M.T
        return f,M@p+c0,U0,r,C
def sums(dense,t,V):
    """what each term adds up to from the first moment on: V on a grid three times as fine as the times (by Simpson's rule on halves)"""
    h=np.diff(t)/4; a,b,c,d,e=[V[i:len(V)-4+i:4] if i else V[:-4:4] for i in range(5)]; e=V[4::4]; I=(h[:,None]/3)*(a+4*b+2*c+4*d+e); return np.r_[np.zeros((1,V.shape[1])),np.cumsum(I,0)]
def dense(t): return np.r_[(t[:-1,None]+np.diff(t)[:,None]*np.arange(4)/4).ravel(),t[-1]]
def watched(runs,floor=1e-4,loose=None,share=None):
    """every quantity of every record looked at -> (looks, scatter of every number, share). share: how large the scatter of each quantity is beside its size. The instrument stays the same from record to record: where a look at a wild record says something else entirely, the first record is believed. loose: for quantities that were not measured but worked out, the share of their spread by which they may be off"""
    looks=[];sig=[]
    for t,Z in runs:
        q=[looked(t,Z[:,j]) for j in range(Z.shape[1])]; B=[sized(Z[:,j])+.03*np.abs(Z[:,j]).max()+1e-300 for j in range(Z.shape[1])]; own_=[float(np.median(g/b)) for (_,g),b in zip(q,B)]; share=share or own_; looks.append(lambda x,q=q:np.stack([f(x) for f,_ in q],1)); G=[]
        for j,(_,g) in enumerate(q):
            if share[j]>3e-4 and not .4<own_[j]/share[j]<2.5: g=share[j]*B[j]
            G.append(np.maximum(g,max(floor,loose[j] if loose else 0.)*np.std(Z[:,j])+1e-300))
        sig.append(np.stack(G,1))
    return looks,sig,share
from kept import kept,owed; KEPT=True
EMPTY=feel(None); RELATE=True; TOP=None if not __import__('os').environ.get('TOP') else int(__import__('os').environ['TOP'])
def moving(runs,store=None,sec=30.,log=None,floor=0.,sense=None,known=(),held=(),loose=None,full=False,skim=False,quick=False):
    """runs: [(times, numbers)] -> dict: the law for each quantity, what it misses, and the others that are still in the race. floor: share of the spread below which nothing is asked. known: laws [[(term, how much)] for each quantity] that were in the race before, when there was less to go by; held: quantities whose law has foretold a record already: they are not asked again unless the whole cannot be told with them. full: search as deep as there are words, whatever experience says it is worth; skim: only a first glance"""
    t0=time.process_time(); late=lambda q=1.:time.process_time()-t0>q*sec; d=runs[0][1].shape[1]; sense=sense or feel(store); tongue=sense.t; looks=[]; sig=[]
    looks,sig,share=watched(runs,max(floor,1e-4),loose)
    N=sum(len(t) for t,_ in runs); turns=max(np.mean([np.sum(np.diff(np.sign(np.diff(S(t)[:,j])))!=0) for (t,_),S in zip(runs,looks)]) for j in range(d)); K=max(1,int(round(min(12,N/75)/len(runs))),int(min(turns/3,min(len(t) for t,_ in runs)/14))); ln=.75*math.log(N); best=None; wide=0; idle=0; sharp=floor; short=False; stuck=scaled=0; spent=[0.]*5; tick=t0; cut=False; known=[list(map(list,c)) for c in known]; WIDE=[(None,False),(70,False),(240,True),(700,True)]
    fast=max(np.median(np.abs(np.diff(S(t),axis=0,n=2)).max(0)/(np.ptp(S(t),0)+1e-300)) for (t,_),S in zip(runs,looks)); sub=1 if fast<.004 and floor==0 else 2 if fast<.03 else 4
    if not known and not skim and floor is not None and store and store.facts.get("sayings"): # has just this been met before?
        D=[dense(t) for t,_ in runs]; S=[f(x) for f,x in zip(looks,D)]
        for f,L in same(np.concatenate(S),np.concatenate([np.gradient(s_,x_,axis=0) for s_,x_ in zip(S,D)]),store,False)[:1]:
            if f<.1:
                r=moving(runs,store,sec,log,floor,sense,[[[(said(m),float(b)) for m,b in summed(e).items()] for e in L]],held,loose,quick=True)
                if r and tells(r): return dict(r,cpu=time.process_time()-t0)
    one_seen=asked_=False; same_=kept(runs,sig) if KEPT and floor is not None and not skim else []
    if log and same_: log(f"  these sums do not change: {[np.round(v,3).tolist() for v in same_]}")
    for round_ in range(9):
        if round_ and late(.7): break
        old=F if round_ else []; rest=[j for j in range(d) if j not in held and not(old and not tells(best) and fine_[j])] or list(range(d)); F=[]; D=[dense(t) for t,_ in runs] # a quantity whose law tells it, while others are not told yet, need not be asked again
        S=[f(x) for f,x in zip(looks,D)]; X=np.concatenate(S); thin=np.unique(np.linspace(0,len(X)-1,min(len(X),1500)).astype(int)); mine=best["c"] if best and best["chi"]<9 else known[0] if known else None
        V,C=offered(X,EMPTY if wide<1 and not known else sense,mine,rest,*((8,False) if quick else (None,False) if wide==1 and RELATE and believed(store)[0] else WIDE[min(wide,3)]),np.concatenate([np.gradient(s_,x_,axis=0) for s_,x_ in zip(S,D)])); at=np.cumsum([0]+[len(x) for x in S])
        asks=changes(X,np.concatenate([np.gradient(s_,x_,axis=0) for s_,x_ in zip(S,D)]),store) if wide==1 and not known and not asked_ else []; asked_=asked_ or wide==1
        had={e for e,*_ in V} # laws that were met before, laid on what the look sees: their terms come with numbers that fit already
        for t in dict.fromkeys(t for L_ in asks for c in L_ for t,_ in c):
            v=np.broadcast_to(value(X,t),(len(X),)).astype(float); k=len(own([(t,1.)]))-1
            if t not in had and np.all(np.isfinite(v)) and np.linalg.norm(v)>0: p=tongue_cost(t,tongue); V.append((t,v,p,k)); C=np.r_[C,np.full((1,C.shape[1]),p)]
        cost=np.array([c+ln*(1+k) for _,_,c,k in V]); C=C+(ln*(1+np.array([k for *_,k in V])))[:,None]; shape_={}; shape=[shape_.setdefault(bare(e),len(shape_)) for e,_,_,_ in V]; I=[sums(None,t,np.stack([v[a:b] for _,v,_,_ in V],1)) for (t,_),a,b in zip(runs,at[:-1],at[1:])]; W_,N_,own_=nudged(V,X) if wide else ([],np.zeros((len(X),0)),None); I2=[sums(None,t,N_[a:b]) for (t,_),a,b in zip(runs,at[:-1],at[1:])]
        one_=alike(X,None,store) if wide==1 and RELATE and not quick else None
        one_seen=one_seen or bool(one_)
        if one_: # is each change one relation, as all known laws are? Then below the line stand products too, and the change multiplies them
            dX=np.concatenate([np.gradient(s_,x_,axis=0) for s_,x_ in zip(S,D)]); up=[sums(None,t,one_[1][a:b]) for (t,_),a,b in zip(runs,at[:-1],at[1:])]
        def added(T,th,j): # what these terms add up to, stretch by stretch, as the numbers of quantity j are weighed
            E=np.stack([value(np.c_[X,np.tile(th,(len(X),1))] if len(th) else X,u) for u in T],1); o_=[]
            for (t,_),a,b,g in zip(runs,at[:-1],at[1:],sig):
                Q=sums(None,t,E[a:b])
                for i in np.array_split(np.arange(len(t)),K): w=1/g[i,j]; o=w/np.linalg.norm(w); z=Q[i]*w[:,None]; o_.append(z-o[:,None]*(o@z))
            return np.concatenate(o_)
        light=wide<1; first=[]
        for j in range(d):
            if j not in rest: F.append([c for c,_,_ in old[j][:4]] if old else [known[0][j]]); first.append({}); continue
            A=[];y=[];B=[]
            for (t,Z),Q,Q2,g in zip(runs,I,I2,sig):
                for i in np.array_split(np.arange(len(t)),K): # every stretch has its own start
                    w=1/g[i,j]; o=w/np.linalg.norm(w); a=Q[i]*w[:,None]; z=Z[i,j]*w; A.append(a-o[:,None]*(o@a)); y.append(z-o*(o@z)); a=Q2[i]*w[:,None]; B.append(a-o[:,None]*(o@a))
            c_=C[:,j]
            A,y,B=np.concatenate(A),np.concatenate(y),np.concatenate(B); q=few(A,y,c_,shape,light=light)
            if light: q=[(v,f,[(V[i][0],float(b_)) for i,b_ in zip(S_,b)]) for v,f,S_,b in sorted(q,key=lambda z:z[0])[:6]]
            else: q=sharpened(q+hopeful(A,B,own_,W_,y,c_,shape),V,d,lambda T,th,j=j:added(T,th,j),y,c_)
            F.append([c for _,_,c in q[:16]]); first.append({str(c):(v,f) for v,f,c in q[:16]})
            if one_:
                A=[]; down=[sums(None,t,-one_[1][a:b,1:]*dX[a:b,[j]]) for (t,_),a,b in zip(runs,at[:-1],at[1:])]
                for (t,Z),Q,Q2,g in zip(runs,up,down,sig):
                    for i in np.array_split(np.arange(len(t)),K): w=1/g[i,j]; o=w/np.linalg.norm(w); a=np.c_[Q[i],Q2[i]]*w[:,None]; A.append(a-o[:,None]*(o@a))
                c_=np.r_[one_[2],one_[2][1:]+1.]+ln; m_=len(one_[0])
                for v,f,S_,b in sorted(few(np.concatenate(A),y,c_,list(range(len(c_))),light=light),key=lambda z:z[0])[:6]:
                    N=[(one_[0][i],float(b_)) for i,b_ in zip(S_,b) if i<m_]; D_=[(one_[0][i-m_+1],float(b_)) for i,b_ in zip(S_,b) if i>=m_]
                    if not D_ or not N: continue
                    t_,b0=ratio(N,D_); SAID[bare(t_)]=float(sum(c_[i]-ln for i in S_)); c=[(t_,b0)]
                    if np.all(np.isfinite(value(X,t_))): F[j].append(c); first[j][str(c)]=(v,f)
                F[j].sort(key=lambda c:first[j][str(c)][0])
            if best and round_: F[j].insert(0,best["c"][j])
            elif known: F[j][:0]=[c for n_,c in enumerate(k[j] for k in known) if str([bare(t) for t,_ in c]) not in {str([bare(t) for t,_ in k[j]]) for k in known[:n_]}][:40]
        better_=[None]*d; fine_=[False]*d
        def alone(j,cs): # each by itself, the others as the look says
            A=Stretches(runs,looks,sig,K,sub,alone=j); o=[]; R_=[]
            for c in cs:
                if late(.5) and o: break
                e,th=told(c,d); f,th,U_,_,C_=A.settle([e],np.array(th),its=6); o.append((f,back(c,th),len(th)-ties(th,C_,own(c))[0])); R_.append((f,th,e,U_))
            C_=[(missed(f,A.Z.size)+ln*k+worth(c,V,tongue),f,c) for f,c,k in o]; q=min(range(len(o)),key=lambda i:C_[i][0]); better_[j]=(A,*R_[q]) if o[q][0]<1.8*A.Z.size else None; fine_[j]=o[q][0]<1.25*A.Z.size; C_.sort(key=lambda z:z[0]); F[j]=[(c,s,f) for s,f,c in C_ if np.isfinite(s)][:8] or [([],1e9,1e9)]
            if log: log(f"  {round_} {j}: "+" | ".join(f"{s:.0f}:{f/A.Z.size:.2f} {[t+f' {b:.3g}' for t,b in c]}" for c,s,f in F[j][:4]))
        if light: F=[[(c,*first[j].get(str(c),(min([v for v,_ in first[j].values()],default=0.)-1,0.))) for c in F[j]] for j in range(d)] # taken as they come: the whole will judge them
        else: [alone(j,F[j]) for j in range(d)]
        G=Stretches(runs,looks,sig,K,sub); n=G.Z.size; memo={}
        def judge(P,its=7):
            key=str([[bare(t) for t,_ in c] for c in P])
            if key in memo: return memo[key]
            E=[];th=[]; 
            for c in P: e,q=told(c,d+len(th)); E.append(e); th+=q
            f,th,U0,r,C=G.settle(E,np.array(th,float),its=its); o=[]; k=0
            for c in P: q=len(told(c,0)[1]); o.append(back(c,th[k:k+q])); k+=q
            k,T=ties(th,C,[z for c in P for z in own(c)]); memo[key]=dict(f=f,th=th,E=E,r=r,C=C,U0=U0,c=o,ties=T,plain=ln*(len(th)-k)+together(o,V,tongue)); return memo[key]
        def score(q,m): return missed(q["f"],n)+q["plain"]
        m=1.; now=[f[0][0] for f in F]; b=judge(now); z=judge([min(f,key=lambda c:len(c[0])+1e3*(c[2]>2.5*n/d))[0] for f in F]); b=min(b,z,key=lambda q:score(q,m)); now=[list(c) for c in b["c"]]
        for turn in range(3):
            was=score(b,m)
            for j in range(d):
                for c,s_,_ in F[j][1 if turn==0 else 0:]:
                    if late(.85) or light and (s_>F[j][0][1]+9 or b["f"]>3*n): break
                    q=judge(now[:j]+[c]+now[j+1:])
                    if score(q,m)<score(b,m)-.1: b=q; now=[list(c) for c in q["c"]]
            for j,L_ in owed(now,same_).items() if same_ else (): # what does not change as a whole tells the law of one from the laws of the others
                for c in L_:
                    if late(.9) or not 0<len(c)<12 or b["f"]<1.1*n and len(c)>=len(now[j]): continue
                    q=judge(now[:j]+[c]+now[j+1:])
                    if score(q,m)<score(b,m)-.1: b=q; now=[list(c) for c in q["c"]]
            for j in range(d): # leave out what nobody misses
                while len(now[j])>1 and not late(.9):
                    I_=[i for i in range(len(now[j])) if not firm(b,j,i,V,tongue)]
                    if not I_: break
                    q=min((judge(now[:j]+[now[j][:i]+now[j][i+1:]]+now[j+1:]) for i in I_),key=lambda q:score(q,m))
                    if score(q,m)>=score(b,m): break
                    b=q; now=[list(c) for c in q["c"]]
            for j in range(d): # and numbers that nobody misses
                for i in range(len(now[j])):
                    if i>=len(now[j]): break
                    t,v=now[j][i]
                    for z in simpler(t) if len(t.split())>2 else []:
                        if late(.92): break
                        q=judge(now[:j]+[now[j][:i]+[(a,v*c_) for a,c_ in z]+now[j][i+1:]]+now[j+1:])
                        if score(q,m)<score(b,m): b=q; now=[list(c) for c in q["c"]]; break
            if score(b,m)>was-.5: break
        chi=b["f"]/max(1,n-len(b["th"])-G.Z.shape[0]*d); white=patterned(b["r"]); b.update(chi=chi,white=white,score=score(b,m),m=m,n=n)
        if log: log(f"  {round_}: chi {chi:.2f} white {white:.2f} score {b['score']:.1f}  {[[(t,round(v,4)) for t,v in c] for c in b['c']]}")
        if best is None or b["score"]/1<best["score"]-.1 or best["chi"]>1.5>chi: better=best is None or b["score"]<best["score"]-3; best=dict(b,memo=memo,G=G,V=V,F=F)
        else: better=False; best["memo"]={**best["memo"],**{k:v for k,v in memo.items() if k not in best["memo"]}} if len(memo)and best["G"].Z.shape==G.Z.shape else best["memo"]
        if sharp>1e-7 and chi<.35: # less scatter than it was given credit for: ask more of it. A law stays the same law when the scale gets finer
            f=max(math.sqrt(chi)*1.3,.03); sharp=max(sharp*f,1e-7); sig=[np.maximum(g*f,1e-7*np.std(Z,0)+1e-300) for g,(_,Z) in zip(sig,runs)]; sub=max(sub,8); looks=retold(best,runs,looks,K,sub) or looks; best=dict(best,score=np.inf); continue
        if chi<1.4 and 0<sharp<=1e-7: break
        if not tells(b) and scaled<2: # what is left of a quantity has no pattern, there is only more of it than there should be: then its scatter was taken for too small, not its law for right
            c_j=[(b["r"][:,:,j]**2).mean()*n/max(1,n-len(b["th"])-G.Z.shape[0]*d) for j in range(d)]; J=[j for j in range(d) if 1.4<c_j[j] and patterned(b["r"][:,:,j:j+1])<.2]
            if J:
                scaled+=1; f_=np.ones(d); f_[J]=np.sqrt([min(c_j[j],12.) for j in J]); sig=[g*f_ for g in sig]; share=[a*b_ for a,b_ in zip(share,f_)]; best=dict(best,score=np.inf); looks=retold(best,runs,looks,K,sub) or looks; continue
        q_=time.process_time(); spent[min(wide,4)]+=q_-tick; tick=q_
        if light and not tells(b) and not late(.5): [alone(j,[c for c,_,_ in F[j][:3]]) for j in range(d)] # which of them fails?
        if skim or quick: break
        if chi>3 and not short: # perhaps it is only that a small miss grows too fast: shorter stretches
            short=True; K2=min(3*K,min(len(t) for t,_ in runs)//12)
            if K2>K:
                G=Stretches(runs,looks,sig,K2,sub); memo={}; q=judge(now); n=G.Z.size; c2=q["f"]/max(1,n-len(q["th"])-G.Z.shape[0]*d)
                if c2<.3*chi: K=K2; q.update(chi=c2,white=1.,score=np.inf,m=m,n=n); best=dict(q,memo=memo,G=G,V=V,F=F); looks=(retold(best,runs,looks,K,sub) or looks) if c2<1.4 else looks; continue
        if not tells(b):
            stuck=stuck+1 if round_ and not better else 0
            cut=wide<4 and stuck<2 and not(full or worthwhile(store,wide+1,sec)) or not full and TOP is not None and one_seen and wide>=TOP
            if wide>3 or stuck>1 or cut: break # twice more words, and nothing came of it; or it has hardly ever come to anything this deep
            held=() if wide>1 else held
            wide+=1; looks=singly(better_,runs,looks,K); continue # not said yet: more words, and what each law says of its own quantity is a better look already
        if wide<2 and max(sum(tongue_cost(t,tongue) for t,_ in c) for c in best["c"])>max(10.,1.2*tongue.odd): wide=2; looks=retold(best,runs,looks,K,sub) or looks; continue # it can be said, but not as laws are said: perhaps a word is missing
        idle=0 if better or not round_ else idle+1
        if idle>0: break # looked at once more from the better look, and nothing new
        looks=retold(best,runs,looks,K,sub) or looks
    if best and best["ties"]: # numbers that may as well be the same are the same: then the rest is known better
        th,G=best["th"],best["G"]; n=len(th); M=np.eye(n); c=np.zeros(n)
        for i,j,s in best["ties"][::-1]: M[i]=s*M[j] if j is not None else 0; c[i]=s*c[j] if j is not None else s
        k=[i for i in range(n) if np.any(M[:,i])]; q=G.settle(best["E"],M@th+c,best["U0"],its=8,tie=(M[:,k],c))
        if q[0]<best["f"]+2*3.8*len(best["ties"]):
            o=[];k=0
            for z in best["c"]: l=len(told(z,0)[1]); o.append(back(z,q[1][k:k+l])); k+=l
            best.update(f=q[0],th=q[1],U0=q[2],r=q[3],C=q[4],c=o)
    best=best and dict(best,share=share,spent=spent,race=[z["c"] for _,z in inrace(dict(best,d=d),8,14.)]); return best and dict(best,veiled=loose,d=d,runs=runs,looks=looks,sig=sig,tongue=tongue,sense=sense,sharp=sharp,wide=wide,late=bool(late(.85) or cut),cpu=time.process_time()-t0)
def firm(b,j,i,V,tongue):
    """is a term held so firmly that the whole would miss it by far more than it costs to say? Then nobody needs to try without it"""
    if b["C"] is None: return False
    k=sum(len(told(c,0)[1]) for c in b["c"][:j])+sum(len(told([z],0)[1]) for z in b["c"][j][:i+1])-1; v=float(b["C"][k,k]); return bool(v>0 and b["th"][k]**2/v/2>2*(worth([b["c"][j][i]],V,tongue)+3.8*len(told([b["c"][j][i]],0)[1]))+12)
def worthwhile(store,w,sec,of="depths"):
    """is it worth to search one step deeper? What such depths have cost and brought in its own life decides: while little is known, yes; later only where a law costs less than eight times what a record is given (what cannot be had otherwise may be dear). What is left out here is done in sleep, in full"""
    D=(store.facts.get(of) if store else None) or []
    if len(D)<=w or D[w][0]<12: return True
    if of!="depths": sec=sum(d[2] for d in D)/(1+sum(d[1] for d in D)) # of tables: eight times what a law has cost it so far
    return sum(d[2] for d in D[w:])<=8*sec*(sum(d[1] for d in D[w:])+1)
def deeper(store,R,true,of="depths"):
    """one more life's lesson about depth: how deep each reading went, what it cost, and whether what it brought proved itself"""
    D=store.facts.setdefault(of,[[0,0,0.] for _ in range(5)])
    for r in R:
        w=min(r["wide"],4)
        for v in range(5):
            if v<=w or r["spent"][v]: D[v][0]+=1; D[v][2]+=r["spent"][v]
        D[w][1]+=bool(true and (of!="depths" or tells(r)))
def offered(X,sense,laws,rest,most,new,Y,whose=None):
    """the terms worth trying in the law of each quantity, by all that is known of such systems and by what the others' laws seem to be -> (terms with numbers put in, price of each in the law of each quantity). whose: the laws that are asked for; number d is the law of something that is not among the quantities, as the answer of a table is not"""
    d=X.shape[1]; L=[]; J=list(range(d)) if whose is None else whose
    for e in laws or []:
        try: L.append(read(" ".join(f"{t} {float(b)!r} *"+(" +" if i else "") for i,(t,b) in enumerate(e)) or "0.0"))
        except Exception: L.append([])
    P=[]; best={}
    for j in J:
        T,c=sense.likely(j,d,[(i,t,z) for i,e in enumerate(L) for t,z in e if i!=j],new); P.append((T,c)) # what stands in its own law is not held against the others that may
        if j in rest or whose: 
            o=np.argsort(c,kind="stable"); m=most or int(np.clip(np.searchsorted(np.cumsum(np.exp(-c[o])),.9)+1,8,40)) # as many as hold nine tenths of what is likely: the more is known, the fewer
            for k in o[:m]: best[T[k]]=min(best.get(T[k],99.),c[k])
            if not most and sense.t.n: # and what an empty head would try first: to know much must not make the plain things strange
                T0,c0=EMPTY.likely(j,d,[(i,t,z) for i,e in enumerate(L) for t,z in e if i!=j],new); o0=np.argsort(c0,kind="stable"); at_={t:k for k,t in enumerate(T)}
                for k in o0[:int(np.clip(np.searchsorted(np.cumsum(np.exp(-c0[o0])),.9)+1,8,40))]:
                    if T0[k] in at_: best[T0[k]]=min(best.get(T0[k],99.),c[at_[T0[k]]])
    T=sorted(best,key=lambda t:best[t]); W=phrases(X,T,Y[:,rest]); V=[];C=[]; at={t:k for k,t in enumerate(P[0][0])}
    for t,f in zip(T,W):
        c0=sum(sense.t.cost(p) for p,_ in t) if t else sense.t.cost(()); c=[p[1][at[t]] for p in P]
        for e,v,k in f: V.append((e,v,c0,k)); C.append(c)
    return V,np.array(C)
def own(c): return [z for t,_ in c for z in [False]*sum(1 for k in t.split() if num.match(k) and k not in("1.0","-1.0"))+[True]] # which numbers say how much there is of a term
def ties(th,C,outer,say=1.6,ln=3.8):
    """numbers that may as well be one, or the same as another, or its opposite: then they need not be told -> (how many numbers less, [(i, j or None, factor)])"""
    if C is None or not len(th): return 0.,[]
    o=[]; T=[]; free=list(range(len(th))); th=np.array(th); C=C.copy(); I=[i for i in free if outer[i]]; Q=[(i,None,s) for i in I for s in(1.,-1.) if abs(th[i]-s)<.1]+[(i,j,s) for a,j in enumerate(I) for i in I[a+1:] for s in(1.,-1.) if abs(th[i]-s*th[j])<.15*abs(th[j])]
    while Q:
        B=[]
        for i,j,s in Q:
            a=np.zeros(len(th)); a[i]=1.; c=s
            if j is not None: a[j]=-s; c=0.
            v=float(a@C@a); g=float(a@th)-c
            if v>1e-14*max(th[i]**2,1e-300): B.append((g*g/v,i,j,s,a,g,v))
        if not B: break
        x,i,j,s,a,g,v=min(B,key=lambda b:b[0])
        if x/2>ln-say-.3: break
        k=C@a/v; th=th-k*g; C=C-np.outer(k,a@C); T.append((i,j,s)); o.append((ln-say-x/2)/ln); Q=[q for q in Q if q[0]!=i and not(q[1]==i)]
    return sum(o),T
def tongue_cost(t,T):
    if len(t)>12 and bare(t) in SAID: return SAID[bare(t)]
    try: a=summed(t)
    except Exception: return 20.
    return sum(sum(T.cost(blank(p)[0]) for p in pieces(m) or [()]) for m in a)
def oddly(E,T): # how surprising the oddest of these laws is, among all that were ever understood
    o=0.
    for e in E:
        if not e or " F" in e: return 99.
        o=max(o,tongue_cost(e,T))
    return o
def field(q,X): return np.stack([value(np.c_[X,np.tile(q["th"],(len(X),1))],e) for e in q["E"]],1)
def inrace(r,most=12,by=9.):
    """the laws that retell the record about as well, and how much each still has to say for itself"""
    q=sorted((z for z in r["memo"].values() if np.isfinite(z["f"])),key=lambda z:missed(z["f"],r["n"])+z["plain"]); b=r["score"]; o=[]; seen=set()
    for z in q:
        s=missed(z["f"],r["n"])+z["plain"]; k=str(sorted(str(sorted(bare(t) for t,_ in c)) for c in z["c"]))
        if s-b>by or len(o)>=most: break
        if k not in seen and len(z["th"]): seen.add(k); o.append((math.exp(-min(max(s-b,0),50)),z))
    return o
def doubt(r,wide=1.):
    """how much the laws still in the race disagree about the change, in shares of its spread, here and somewhat beyond what was seen; and how loosely the numbers are held -> (doubt, looseness, rivals)"""
    D=np.concatenate([f(t) for (t,_),f in zip(r["runs"],r["looks"])]); lo,hi=D.min(0),D.max(0); w=(hi-lo)*wide; a=np.where(lo>0,np.maximum(lo-w,lo*.15),lo-w); b=np.where(hi<0,np.minimum(hi+w,hi*.15),hi+w); g=np.random.default_rng(0); X=np.concatenate([D[g.integers(len(D),size=150)],a+(b-a)*g.random((250,r["d"]))]); R=inrace(r); me=field(r,X); sd=np.nan_to_num(me).std(0)+1e-300
    def off(q): p=(field(q,X)-me)/sd; return float(min(np.sqrt(np.max(np.mean(np.minimum(np.abs(np.nan_to_num(p,nan=9.)),3.)**2,0))),3.))
    W=sum(w for w,_ in R)+1e-300; o=[(w/W,off(q),q) for w,q in R]; loose=9.; C=r["C"]; th=r["th"]
    if C is not None and len(th): J=np.stack([(field(dict(E=r["E"],th=th+h*np.eye(len(th))[i]),X)-me)/h for i in range(len(th)) for h in [1e-5*max(abs(th[i]),1e-3)]],2); v=np.sqrt(np.maximum(np.einsum("njp,pq,njq->nj",J,C,J),0))/sd; loose=float(np.max(np.median(v,0))) if np.all(np.isfinite(v)) else 9.
    odd=max(sum(tongue_cost(t,r["tongue"]) for t,_ in c) for c in r["c"]) if r["c"] else 0. # is it said as laws are said?
    r["odd"]=odd; return sum(w*d for w,d,_ in o),loose,o
def sure(r):
    """it retells the record up to its scatter, nobody who does as well says anything else, its numbers are held, and it is said as laws are said"""
    d,l,_=doubt(r); r.update(doubt=d,loose=l); return bool((tells(r) or r["chi"]<1.4 and 0<r["sharp"]<=1e-6) and d<.04 and l<.05 and r["odd"]<=max(12.,1.2*r["tongue"].odd))
def patterned(z):
    """does what is left go on in the same direction from moment to moment? (settling the start of a short stretch alone lets it swing back a little: that much is allowed)"""
    o=0.
    for j in range(z.shape[2]): q=float((z[:,1:,j]*z[:,:-1,j]).mean()/((z[:,:,j]**2).mean()+1e-300)); o=max(o,q,-q-1.5/z.shape[1])
    return o
def tells(r):
    """does it tell the record? What is left is no more than the scatter; or a little more, but without any pattern: then the scatter was larger than it looked"""
    return r["chi"]<1.4 and r["white"]<=.25 or r["chi"]<2.3 and r["white"]<.16
def room(r,most=150):
    """what could still be missing from laws that tell everything? For every term that may stand there: how likely is it in a system built like this (what experience says), how small would it have to be not to have shown in these records, and how much would it matter then -> (for each quantity the chance that its law is off by more than three hundredths, the suspects [(weight, quantity, term, how much, how loosely)])"""
    d,runs,sig,s=r["d"],r["runs"],r["sig"],r["sense"]; K=max(1,len(r["G"].Z)//len(runs)); looks=retold(r,runs,r["looks"],K,r["G"].sub) or r["looks"]; D=[t for t,_ in runs]; S=[f(x) for f,x in zip(looks,D)]; X=np.concatenate(S); at=np.cumsum([0]+[len(x) for x in S]); me=field(r,X); Y=np.concatenate([np.gradient(a,b,axis=0) for a,b in zip(S,D)])-me
    V,C=offered(X,s,r["c"],list(range(d)),most,False,Y); W=np.stack([v for _,v,_,_ in V],1); own_=[]
    for j in range(d): # what the law is made of, and how it changes with its own numbers
        e,th=told(r["c"][j],d); th=np.array(th); f=lambda th:np.broadcast_to(value(np.c_[X,np.tile(th,(len(X),1))] if len(th) else X,e),(len(X),)); own_.append(np.stack([(f(th+h*q)-f(th-h*q))/(2*h) for i,q in enumerate(np.eye(len(th))) for h in [1e-5*max(abs(th[i]),1e-3)]],1) if len(th) else np.zeros((len(X),0)))
    m_=r["G"].m; left=r["r"]
    def added(M,j): # and what is left over, which the law itself has told exactly
        o=[]; z_=[]; n_=0
        for (t,_),a,b,g in zip(runs,at[:-1],at[1:],sig):
            m=M[a:b]; Q=np.r_[np.zeros((1,m.shape[1])),np.cumsum((m[1:]+m[:-1])/2*np.diff(t)[:,None],0)]
            for i in np.array_split(np.arange(len(t)),K):
                if len(i)<5: continue
                i=i[:m_]; w=1/g[i,j]; u=w/np.linalg.norm(w); q=Q[i]*w[:,None]; o.append(q-u[:,None]*(u@q)); z=left[n_,:,j]; n_+=1; z_.append(z-u*(u@z))
        return np.concatenate(o),np.concatenate(z_)
    P=np.zeros(d); sus=[]; big=max(1.,r["chi"]); phi=lambda x:.5*(1+np.vectorize(math.erf)(x/1.4142))
    for j in range(d):
        A,z=added(W,j); B,_=added(own_[j],j); mine={bare(t) for t,_ in r["c"][j]}
        if B.shape[1]: U,q,_=np.linalg.svd(B/(np.linalg.norm(B,axis=0)+1e-300),full_matrices=False); U=U[:,q>1e-9*q[0]]; A=A-U@(U.T@A); z=z-U@(U.T@z)
        n2=(A*A).sum(0)+1e-12; b=(A.T@z)/n2; sd=np.sqrt(big/n2); size=np.sqrt((W**2).mean(0))/(np.sqrt(np.mean((me[:,j]-me[:,j].mean())**2)+1e-6*np.mean(me[:,j]**2))+1e-300); eps=sd*size; e=np.abs(b)*size
        lo=-C[:,j]-np.array([1.*k for *_,k in V])+(b/sd)**2/2+np.minimum(0,np.log(eps+1e-12)); lo[[bare(v[0]) in mine for v in V]]=-99; w=np.exp(np.minimum(lo,50)); w=w/(1+w.sum()); p=phi((e-.03)/(eps+1e-12))+phi((-.03-e)/(eps+1e-12)); P[j]=float((w*p).sum())
        for i in np.argsort(-w*p)[:4]: sus.append((float(w[i]*p[i]),j,V[i][0],float(b[i]),float(sd[i])))
    return P,sorted(sus,key=lambda q:-q[0])
def follows(r):
    """quantities whose value is, at every moment, just what the others make of it: then how fast they follow cannot be read from such records, whatever law was found -> [formula or None]"""
    d,runs,looks=r["d"],r["runs"],r["looks"]; o=[None]*d
    if d<2 or len(runs)<2: return o
    skip=3; X=np.concatenate([f(t)[skip:] for f,(t,_) in zip(looks,runs)]); G=np.concatenate([g[skip:] for g in r["sig"]]); Z=np.concatenate([z[skip:] for _,z in runs])
    for j in range(d):
        V,C=offered(X,r["sense"],None,[j],60,False,Z-Z.mean(0)); I=[i for i,v in enumerate(V) if f"x{j}" not in v[0].split()]
        if not I: continue
        w=1/np.maximum(G[:,j],3e-3*np.std(Z[:,j])); w=w/1.; A=np.stack([V[i][1] for i in I],1)*w[:,None]; y=Z[:,j]*w; sh={}; q=few(A,y,C[I,j]+3.8,[sh.setdefault(bare(V[i][0]),len(sh)) for i in I],light=True); q=[z for z in q if 0<len(z[2])<4]
        if q: v,f,S_,b=min(q,key=lambda z:z[1]); o[j]=" ".join(f"{V[I[i]][0]} {float(c)!r} *"+(" +" if n else "") for n,(i,c) in enumerate(zip(S_,b))) if f/len(y)<2.*max(1.,r["chi"]) else None
    return o
def states(r):
    """what kind of knowledge is it, quantity by quantity? law: nothing that may still be missing would matter; several: something could be missing that these records would not have shown, and another could; follows: at every moment it is what the others make of it, and how fast it follows was never seen -> [(state, chance to be wrong, what it is about)]; kept with r"""
    if "states" not in r:
        P,sus=room(r); F=follows(r); H=hasty(r); r["sus"]=sus; r["states"]=[("follows",1.,F[j] or "") if F[j] or H[j]>2 else ("law" if P[j]<.1 else "several",float(P[j]),next((q[2] for q in sus if q[1]==j),"")) for j in range(r["d"])]
    return r["states"]
def hasty(r):
    """how far a quantity goes back to where its law wants it between two numbers of the record: far above one, and its own speed was never seen"""
    X=np.concatenate([z for _,z in r["runs"]]); h=float(np.median(np.diff(r["runs"][0][0]))); E=formulas(r); o=[]
    for j in range(r["d"]): e=np.eye(r["d"])[j]*1e-4*(np.std(X[:,j])+1e-300); o.append(float(np.median(np.abs(value(X+e,E[j])-value(X-e,E[j])))/(2*e[j])*h))
    return o
def foretold(r,run):
    """a record that these laws have not seen, told by them as they stand (only where each stretch begins is read from it) -> misses in scatters squared, for each number"""
    t,Z=run; (f,),(sg,),_=watched([run],1e-4,r.get("veiled"),r.get("share")); n=sum(len(t) for t,_ in r["runs"]); K=max(1,int(round(len(r["G"].Z)*len(t)/n))); o=[]
    for K,sub in dict.fromkeys([(K,4),(min(3*K,len(t)//12),8),(len(t)//6,16)]): # a small miss may grow too fast for long stretches
        if sub==16 and few<.85: break # so short ones tell little: only where nearly every longer one was told
        G=Stretches([run],[f],[sg],K,max(sub,r["G"].sub)); k=len(r["th"]); g=G.settle(r["E"],r["th"],its=8,tie=(np.zeros((k,0)),np.array(r["th"]))); few=told_(g[3]); o.append(float(g[0]/max(1,G.Z.size-G.Z.shape[0]*r["d"])))
        if o[-1]<1.5: break
    return min(o)
def beneath(runs,j,share):
    """what is not seen shows in how what is seen changes: the records with the change of quantity j beside them (share: the change as a share of the quantity itself), as a quantity that nobody measured"""
    o=[]
    for t,Z in runs: f,_=looked(t,Z[:,j]); h=.01*(t[-1]-t[0])/len(t); a,b=np.maximum(t-h,t[0]),np.minimum(t+h,t[-1]); c=(f(b)-f(a))/(b-a); o.append((t,np.c_[Z,c/f(t) if share else c]))
    return o
def unseen(runs,store,sec=20.,log=None):
    """no law of what was measured tells these records. Is there something beneath that nobody measured? It is supposed for one quantity after another, as its change or as the share by which it changes; the last record is kept aside and has to be foretold -> dict(r, j, share, misses) or None"""
    d=runs[0][1].shape[1]; best=None
    for j in range(d):
        for share in ([False,True] if all(np.all(Z[:,j]>0) for _,Z in runs) else [False]):
            B=beneath(runs,j,share); law=[(f"x{j} x{d} *" if share else f"x{d}",1.)]; r=moving(B[:-1],store,sec=sec,log=log,loose=[0.]*d+[.04],known=[[law if i==j else [] for i in range(d+1)]],held=[j] if d<2 else ())
            if r is None or r["chi"]>1.5: continue
            c=foretold(r,B[-1])
            if log: log(f"  beneath {j}{' (share)' if share else ''}: chi {r['chi']:.2f}, the record kept aside is foretold to {c:.2f}")
            if best is None or c<best["misses"]: best=dict(r=r,j=j,share=share,misses=c,laws=formulas(r))
            if c<1.3: return best
    return best if best and best["misses"]<1.5 else None
def each(r,run):
    """law by law, the others as the look says: which quantity's law tells a record that it has not seen, and has no rival that does nearly as well? The whole may fail for one of them only -> [bool]"""
    t,Z=run; (f,),(sg,),_=watched([run],1e-4,r.get("veiled"),r.get("share")); K=max(1,len(r["G"].Z)//len(r["runs"])); o=[]
    for j in range(r["d"]):
        c=r["c"][j]; me=str(sorted(bare(t) for t,_ in c)); L=[(z[1],str(sorted(bare(t) for t,_ in z[0]))) for z in r["F"][j] if isinstance(z,tuple)]; here=min([a for a,b in L if b==me],default=None); gap=-1. if here is None else min([a for a,b in L if b!=me],default=here+99)-here
        if not c or gap<2: o.append(False); continue
        S=Stretches([run],[f],[sg],K,r["G"].sub,alone=j); e,th=told(c,r["d"]); m=S.settle([e],np.array(th),its=6,tie=(np.zeros((len(th),0)),np.array(th)))[0]; o.append(bool(m/max(1,S.Z.size-len(S.Z))<1.3))
    return o
def told_(z): return float(np.mean((z**2).sum((1,2))<2*(z.shape[1]-1)*z.shape[2])) # how many of the stretches are told
def settled(r,runs):
    """the same laws, their numbers settled on more records: first where each stretch begins, with the numbers as they are, then all together; shorter stretches where long ones go astray. A law is not refuted by a poor start"""
    looks,sig,_=watched(runs,1e-4,r.get("veiled"),r.get("share")); th=np.array(r["th"],float); k=len(th); L=min(len(t) for t,_ in runs); K=max(1,int(round(len(r["G"].Z)/len(r["runs"])))); o=[]
    for K,sub in dict.fromkeys([(K,4),(min(3*K,L//12),8),(L//6,16)]):
        if K<1 or sub==16 and few<.85: continue # so short ones tell little: only where nearly every longer one was told
        G=Stretches(runs,looks,sig,K,max(sub,r["G"].sub)); U,z=G.settle(r["E"],th,its=8,tie=(np.zeros((k,0)),th))[2:4]; few=told_(z); f,t2,U0,res,C=G.settle(r["E"],th,U0=U,its=10); n=G.Z.size; q=dict({a:b for a,b in r.items() if a not in("states","sus")},f=f,th=t2,U0=U0,r=res,C=C,G=G,runs=runs,looks=looks,sig=sig,n=n,white=patterned(res),chi=f/max(1,n-k-G.Z.shape[0]*r["d"])); o.append(q)
        if tells(q): return q
    return min(o,key=lambda q:q["chi"])
def formulas(r):
    """the law for each quantity, its numbers in it"""
    d=r["d"]; return [" ".join(repr(float(r["th"][int(t[1:])-d])) if t[0]=="x" and t[1:].isdigit() and int(t[1:])>=d else t for t in e.split()) for e in r["E"]]
def unsure(r,starts=60):
    """why is it not known, and what would tell? -> dict(why, start: where to begin next so that those still in the race part the most, tells)
    words: no law retells it; scatter: here, but with less scatter, they could be told apart; elsewhere: only from another start; nothing: they say the same wherever one looks"""
    lost=not tells(r); _,_,R=doubt(r); R=[(w,q) for w,o,q in R if w>1e-4]
    for w,j,t,b,sd in r.get("sus",[])[:5] if not lost else []: # and what could be missing is in the race too, as large as it may be without having shown
        for b_ in (b+2*sd,b-2*sd):
            try: c=[list(z) for z in r["c"]]; c[j].append((t,b_)); E=[];th=[]; [(E.append(e),th.extend(q)) for z in c for e,q in [told(z,r["d"]+len(th))]]; R.append((max(w,.05),dict(E=E,th=np.array(th,float))))
            except Exception: pass
    if len(R)<2: R=[(w,q) for w,o,q in doubt(r)[2]]
    if not R: return dict(why="words",start=None,tells=0.,cleaner=0.)
    if len(R)<2: R=R*2 # nobody else is in the race: anywhere far from here
    G=r["G"]; D=np.concatenate([f(t) for (t,_),f in zip(r["runs"][:1],r["looks"])]); lo,hi=D.min(0),D.max(0); one=(lo>0)|(hi<0); g=np.random.default_rng(len(r["runs"])); t=r["runs"][0][0]; h=np.tile(np.diff(t),(starts+1,1)); w=hi-lo; z=g.random((starts,r["d"])); U=np.where(one,np.sign(hi)*np.exp(np.log(np.minimum(abs(lo),abs(hi))*.2+1e-300)+z*np.log((np.maximum(abs(lo),abs(hi))*2.5+1e-300)/(np.minimum(abs(lo),abs(hi))*.2+1e-300))),lo-w+3*w*z); U=np.where(one,np.clip(lo+w*(1.4*z-.2),np.minimum(.5*lo,2*lo),np.maximum(.5*hi,2*hi)),lo+w*(1.4*z-.2)) if lost else U; U=np.r_[r["runs"][0][1][:1]*0+r["looks"][0](t[:1]),U]
    T=[walk(q["E"],U,np.tile(q["th"],(len(U),1)),h,G.sub) for _,q in R]; s=np.concatenate(r["sig"]); Z=np.abs(np.concatenate([z for _,z in r["runs"]]))+1e-300; k=np.median(s/Z,0); grows=np.std(np.log(s),0)>.05; sg=np.where(grows,np.maximum(np.abs(T[0])*k,1e-3*np.abs(T[0]).max((0,1))*k+1e-300),np.median(s,0)) # what the scatter would be there
    ok=np.abs(T[0]).max((1,2))<30*np.abs(D).max(); d=[np.minimum((((q-T[0])/sg)**2).sum((1,2))/2,60.) for q in T[1:]]; gain=sum(w*x for (w,_),x in zip(R[1:],d))/sum(w for w,_ in R[1:]); gain=np.where(ok,gain,-1); far=np.log1p((np.abs(U-D.mean(0))/(D.std(0)+1e-300)).max(1)); i=int(np.argmax(np.where(ok,gain+1e-3*far,-1)[1:]))+1; here=sum(w*min(100*x[0],60.) for (w,_),x in zip(R[1:],d))/sum(w for w,_ in R[1:])
    return dict(why="words" if lost else "elsewhere" if gain[i]>6 else "scatter" if here>6 else "nothing",start=U[i],tells=float(gain[i]),cleaner=float(here))
def worth(c,V,tongue):
    D=worth.__dict__.setdefault("memo",{})
    if D.get("V") is not V: D.clear(); D["V"]=V; D["c"]={}; [D["c"].setdefault(bare(e),v) for e,_,v,_ in V]
    return sum(D["c"][bare(t)] if bare(t) in D["c"] else tongue_cost(t,tongue) for t,_ in c)
def together(P,V,tongue):
    """what all the laws cost to say together: a term that was said once already, in the law of another quantity, is only pointed at"""
    seen=set(); o=0.
    for c in P:
        for t,_ in c: k=bare(t); w=worth([(t,1.)],V,tongue); o+=min(w,1.5) if k in seen and len(k.split())>1 else w; seen.add(k)
    return o
def singly(B,runs,looks,K):
    """each quantity as its own best law tells it, where that law holds"""
    from scipy.interpolate import CubicSpline; q=[]; k=0
    T=[b and b[0].tell([b[3]],np.tile(b[2],(len(b[0].Z),1)),b[4])[:,:,0] for b in B]; T=[t if t is not None and np.all(np.isfinite(t)) and np.abs(t).max()<1e8 else None for t in T]
    for (t,_),f in zip(runs,looks):
        P=[]
        for i in np.array_split(np.arange(len(t)),K):
            if len(i)>4: P.append([None if u is None else (b[0].t[k][0],b[0].t[k][-1],CubicSpline(b[0].t[k],u[k])) for b,u in zip(B,T)]); k+=1
        def g(x,P=P,f=f):
            o=f(x)
            for p in P:
                for j,h in enumerate(p):
                    if h: i=(x>=h[0])&(x<=h[1]); o[i,j]=h[2](x[i])
            return o
        q.append(g)
    return q
def retold(b,runs,looks,K,sub):
    """the record as the law retells it: a better look than any look"""
    G=b["G"]; q=[]; k=0; d=G.d
    from scipy.interpolate import CubicHermiteSpline
    T=G.tell(b["E"],np.tile(b["th"],(len(G.Z),1)),b["U0"])
    if not np.all(np.isfinite(T)) or np.abs(T).max()>1e8: return None
    for (t,_),f in zip(runs,looks):
        P=[]
        for i in np.array_split(np.arange(len(t)),K):
            if len(i)<=4: continue
            u=T[k]; x=G.t[k]; s=np.stack([value(np.c_[u,np.tile(b["th"],(len(u),1))],e) for e in b["E"]],1); P.append((x[0],x[-1],CubicHermiteSpline(x,u,s))); k+=1
        def g(x,P=P,f=f):
            o=f(x)
            for a,c,h in P: i=(x>=a)&(x<=c); o[i]=h(x[i]) if i.any() else o[i]
            return o
        q.append(g)
    return q
