"""Which few terms, of very many that could be said? Every choice of a few plain ones, then the most promising of the others; and a term whose own number is only roughly right is judged by what it could be once that number is settled."""
import math,itertools,numpy as np
from core import value
from store import num
from sayings import simpler
bare=lambda e:" ".join("#" if num.match(k) and k not in("1.0","-1.0") else k for k in e.split())
def told(c,k0):
    """a candidate [(term, how much)] with its numbers as further quantities -> (formula, numbers)"""
    o=[]; th=[]
    for i,(t,b) in enumerate(c):
        for k in t.split():
            if num.match(k) and k not in("1.0","-1.0"): o.append(f"x{k0+len(th)}"); th.append(float(k))
            else: o.append(k)
        o+=[f"x{k0+len(th)}","*"]+(["+"] if i else []); th.append(float(b))
    return " ".join(o) or "0.0",th
def back(c,th):
    """the numbers put back into the candidate"""
    th=list(th); o=[]
    for t,b in c: u=" ".join(repr(float(th.pop(0))) if num.match(k) and k not in("1.0","-1.0") else k for k in t.split()); o.append((u,float(th.pop(0))))
    return o
# ---------------------------------------------------------------- which few terms?
def missed(f,n): c=f/n; return n*(.5*c if c<=1 else .5*(1+math.log(c))) if np.isfinite(f) else np.inf # the scatter may be larger than it looked, then every miss weighs less
def few(A,y,cost,shape,width=24,most=6,keep=14,light=False):
    """sums of a few terms: misses in scatters squared, halved, and what they cost to say, together the least -> [(score, misses, which, how much)], each shape once"""
    if light: width,most,keep=8,5,6
    z=np.linalg.norm(A,axis=0)+1e-300; B=A/z; G=B.T@B; g=B.T@y; yy=float(y@y); m=len(z); best={}; W=[(yy/2,())]; seen=set(); n=len(y); first={}
    def put(v,S): k=tuple(sorted(shape[i] for i in S)); c=sum(cost[i] for i in S); best[k]=min(best.get(k,(np.inf,())),(missed(2*(v-c),n)+c,S,v))
    put(yy/2,())
    def one_more(S):
        S_=list(S); 
        if not S_: r=g; q=np.ones(m); base=yy
        else:
            H=np.linalg.inv(G[np.ix_(S_,S_)]+1e-10*np.eye(len(S_))); b=H@g[S_]; X=G[S_]; r=g-b@X; q=1-np.einsum("ij,ik,kj->j",X,H,X); base=yy-float(b@g[S_])
        v=np.where(q>1e-7,r*r/np.maximum(q,1e-7),0); c=sum(cost[i] for i in S_); return base/2+c-v/2+cost,v
    R_={1:30,2:30,3:20,4:0} if light else {1:44,2:44,3:40,4:24}; P=np.argsort(cost,kind="stable")[:min(m,44)] # plain speech first: every choice of a few of the cheapest terms
    for k in (1,2,3,4):
        R=P[:R_[k]]; C_=np.array(list(itertools.combinations(range(len(R)),k))).reshape(-1,k); 
        if not len(C_): continue
        C_=R[C_]; H=G[C_[:,:,None],C_[:,None,:]]+1e-9*np.eye(k); h=g[C_]; b=np.linalg.solve(H,h[...,None])[...,0]; c=cost[C_].sum(1); r=np.maximum(yy-(h*b).sum(1),1e-12); q=r/n; v=n*np.where(q<=1,.5*q,.5*(1+np.log(np.maximum(q,1e-30))))+c
        for i in np.argpartition(v,min(40,len(v)-1))[:40]: S=tuple(sorted(int(j) for j in C_[i])); put(float(r[i])/2+float(c[i]),S); first.setdefault(k,[]).append((float(r[i])/2+float(c[i]),S))
    for k in range(most):
        N=list(first.get(k+1,[])); seen.update(S for _,S in N)
        for _,S in W:
            v,_=one_more(S); v[list(S)]=np.inf
            for i in np.argpartition(v,min(30,m-1))[:30]: 
                T=tuple(sorted(S+(int(i),)))
                if T not in seen: seen.add(T); N.append((float(v[i]),T)); put(float(v[i]),T)
        N.sort(); W=[]; sh={}
        for v,T in N: # not too many that differ in a number only
            q=tuple(sorted(shape[i] for i in T)); sh[q]=sh.get(q,0)+1
            if sh[q]<3: W.append((v,T))
            if len(W)>=width: break
        if not W or k>1 and min(b[0] for b in best.values() if len(b[1])==k+1)>min(b[0] for b in best.values())+10: break
    top=lambda r:sorted(r)[:keep]+[z for k in range(1,most) for z in sorted(b for b in r if len(b[1])==k)[:6] if z not in sorted(r)[:keep]]
    for _,S,v in top(list(best.values())): # can one of them be exchanged for a better one?
        for _ in range(2):
            for i in S: T=tuple(j for j in S if j!=i); u,_=one_more(T); u[list(T)]=np.inf; j=int(np.argmin(u)); T=tuple(sorted(T+(j,))); put(float(u[j]),T); S=T if u[j]<v-1e-9 else S; v=min(v,float(u[j]))
    o=[]
    for v,S,f in top(list(best.values())): S=list(S); b=np.linalg.lstsq(B[:,S],y,rcond=1e-11)[0]/z[S] if S else np.zeros(0); o.append((v,2*(f-sum(cost[i] for i in S)),S,b))
    return o
def sharpened(q,V,nx,cols,y,cost,rounds=6):
    """a term with a number of its own was tried with a few sizes of it only: the right one is found here -> the same candidates, better: [(score, misses, [(term, how much)])]. cols: formulas and numbers (further quantities from nx on) -> what each formula says on the rows, as y is said. All take a step, then the better half takes another: what falls behind is not followed to its end"""
    n=len(y); seen=set(); L=[]
    def left(T,th): 
        A=cols([" ".join(u) for u in T],th) if T else np.zeros((n,0))
        if not np.all(np.isfinite(A)): return None,np.inf,None
        z=np.linalg.norm(A,axis=0)+1e-300; b=np.linalg.lstsq(A/z,y,rcond=1e-12)[0]; r=y-(A/z)@b; return r,float(r@r),b/z
    for v,f,S,b in q:
        T=[]; th=[]
        for i in S:
            u=[]
            for k in V[i][0].split():
                if num.match(k) and k not in("1.0","-1.0"): u.append(f"x{nx+len(th)}"); th.append(float(k))
                else: u.append(k)
            T.append(u)
        key=str(sorted(map(str,T)))
        if key in seen: continue
        seen.add(key); th=np.array(th); moves=bool(len(th) and len(S)); r,f,b=left(T,th) if moves else (None,f,b); L.append(dict(T=T,th=th,c=sum(cost[i] for i in S),r=r,f=f,b=b,mu=1e-2,on=moves and r is not None))
    for turn in range(rounds):
        on=sorted((z for z in L if z["on"]),key=lambda z:missed(z["f"],n)+z["c"])
        for z in on[max(6,len(on)//2):] if turn else []: z["on"]=False
        for z in on:
            if not z["on"]: continue
            T,th,r,f=z["T"],z["th"],z["r"],z["f"]; h=1e-4*np.maximum(np.abs(th),1e-6); J=[(left(T,th+h*e)[0]) for e in np.eye(len(th))]; z["on"]=False
            if any(a is None for a in J): continue
            J=np.stack([(w-r)/a for w,a in zip(J,h)],1); H=J.T@J; g=J.T@r
            for _ in range(4):
                st=np.linalg.lstsq(H+z["mu"]*np.diag(np.diag(H)+1e-30),-g,rcond=None)[0]; r2,f2,b2=left(T,th+st)
                if f2<f: z.update(th=th+st,r=r2,f=f2,b=b2,on=f2<=.97*f); z["mu"]/=10; break
                z["mu"]*=10
    out=[]
    for z in L:
        if z["b"] is None: continue
        o=[]
        for t,bb in zip(z["T"],z["b"]): o.append((" ".join(repr(float(z["th"][int(k[1:])-nx])) if k[0]=="x" and k[1:].isdigit() and int(k[1:])>=nx else k for k in t),float(bb)))
        out.append((missed(z["f"],n)+z["c"],z["f"],o))
    return sorted(out,key=lambda z:z[0])
def nudged(V,X,most=420):
    """for terms with numbers of their own: how the term changes when a number does -> (which terms, changes, whose)"""
    W=[i for i,v in enumerate(V) if v[3] and v[3]<3][:most]; D=[]; own=[]
    for i in W:
        t=V[i][0].split()
        for k,z in enumerate(t):
            if num.match(z) and z not in("1.0","-1.0"): u=t[:]; u[k]=repr(float(z)*1.001); d=(value(X," ".join(u))-V[i][1])*1e3; D.append(np.where(np.isfinite(d),d,0)); own.append(i)
    return W,(np.stack(D,1) if D else np.zeros((len(X),0))),np.array(own,int)
def hopeful(A,B,own,W,y,cost,shape,keep=26):
    """one term whose numbers are only roughly right, with up to three plain ones beside it: what could it miss at best, once its numbers are settled?"""
    if not len(W): return []
    n=len(y); C=np.c_[A,B]; z=np.linalg.norm(C,axis=0)+1e-300; C=C/z; G=C.T@C; g=C.T@y; yy=float(y@y); m=A.shape[1]; P=[i for i in np.argsort(cost,kind="stable") if i not in set(W)][:18]; sets=[()]+[(i,) for i in P]+list(itertools.combinations(P,2))+list(itertools.combinations(P[:11],3)); best={}
    for q in (1,2):
        T=[i for i in W if (own==i).sum()==q]
        if not T: continue
        J=np.array([[i]+[m+k for k in np.flatnonzero(own==i)] for i in T])
        for k in (0,1,2,3):
            S=np.array([s for s in sets if len(s)==k]).reshape(len([s for s in sets if len(s)==k]),k).astype(int); a=np.repeat(np.arange(len(T)),len(S)); I=np.c_[J[a],np.tile(S,(len(T),1))]; H=G[I[:,:,None],I[:,None,:]]+1e-9*np.eye(I.shape[1]); h=g[I]; b=np.linalg.solve(H,h[...,None])[...,0]; r=np.maximum(yy-(h*b).sum(1),1e-12)/n; c=cost[np.array(T)[a]]+(cost[np.tile(S,(len(T),1))].sum(1) if k else 0); v=n*np.where(r<=1,.5*r,.5*(1+np.log(np.maximum(r,1e-30))))+c
            for i in np.argsort(v)[:200]:
                s=(T[a[i]],)+tuple(int(j) for j in I[i][1+q:]); key=tuple(sorted(shape[j] for j in s))
                if key not in best or v[i]<best[key][0]: best[key]=(float(v[i]),s)
    return [(v,0.,list(s),None) for v,s in sorted(best.values())[:keep]]
