"""The whole before its parts. Before any law is looked for, one question is put to the rows in many ways: is what is seen just as likely if this does not depend on that? A smooth look that is only allowed a certain build (these quantities act apart from those, by adding or by multiplying; these two act only through their product or share) has an evidence of its own, and a build that says less and is as likely is the better one. So a table of five quantities falls into tables of one and two, each a new and smaller question, and what was met once as a part is met again in other wholes.
Nothing is known here of any field or unit. What a build leaves open is read by the same reader as every other table (rough.py)."""
import math,itertools,numpy as np
from scipy.linalg import cho_factor,cho_solve
def seen(x): return np.log(x) if np.all(x>0) and x.max()/x.min()>4 else x
class Build:
    """T = sum over groups of a smooth function of the group's quantities; every quantity has one length, all groups one size. e: how large the scatter of every number may be, up to one factor"""
    def __init__(s,U,T,e,groups,p=None,its=2):
        s.U,s.G=U,groups; ok=np.isfinite(T)&np.isfinite(e)&(e>0); T=np.where(ok,T,np.median(T[ok]) if ok.any() else 0.); e=np.where(ok,e,1e6*(np.std(T)+1e-300)); s.m=float(np.average(T,weights=1/e**2)); s.T=T-s.m; s.e=e # what cannot be said of a row is no part of it
        s.sd=float(np.std(s.T))+1e-300; d=U.shape[1]
        s.D=[np.subtract.outer(U[:,j],U[:,j])**2/(2*np.var(U[:,j])+1e-300) for j in range(d)]; s.p=np.r_[np.full(d,-.7),math.log(2.),math.log(3.)] if p is None else np.array(p,float); s.v=s.evidence(s.p)
        step=np.r_[np.full(d,.9),.7,.8]
        for _ in range(its):
            for i in ([d+1]+[j for g in groups for j in g]+[d,d+1]):
                for _ in range(3):
                    hit=False
                    for z in (1,-1):
                        q=s.p.copy(); q[i]+=z*step[i]; v=s.evidence(q)
                        if v>s.v+1e-3: s.p,s.v=q,v; hit=True; break
                    if not hit: step[i]*=.5; break
    def K(s,g,p): return np.exp(2*p[-2])*np.exp(-sum(s.D[j]*math.exp(2*p[j]) for j in g))
    def evidence(s,p):
        if np.any(np.abs(p[:-1])>4): return -np.inf
        K=sum(s.K(g,p) for g in s.G)*s.sd**2+(3*s.sd)**2+np.diag((s.e*math.exp(p[-1])/3)**2+1e-9*s.sd**2)
        try: c=cho_factor(K,lower=True,check_finite=False)
        except Exception: return -np.inf
        a=cho_solve(c,s.T,check_finite=False); return float(-.5*s.T@a-np.log(np.diag(c[0])).sum())-.5*float(np.sum((p[:-2]+.7)**2)*.15)
    def parts(s):
        """-> (what each group adds at the rows, what stands apart from all of them)"""
        K=[s.K(g,s.p)*s.sd**2 for g in s.G]; c=cho_factor(sum(K)+(3*s.sd)**2+np.diag((s.e*math.exp(s.p[-1])/3)**2+1e-9*s.sd**2),lower=True); a=cho_solve(c,s.T); return [k@a for k in K],s.m+(3*s.sd)**2*float(a.sum())
    def tell(s,V):
        """what each group adds at other places -> (groups, apart)"""
        K=[s.K(g,s.p)*s.sd**2 for g in s.G]; c=cho_factor(sum(K)+(3*s.sd)**2+np.diag((s.e*math.exp(s.p[-1])/3)**2+1e-9*s.sd**2),lower=True); a=cho_solve(c,s.T); D=[np.subtract.outer(V[:,j],s.U[:,j])**2/(2*np.var(s.U[:,j])+1e-300)*math.exp(2*s.p[j]) for j in range(V.shape[1])]
        return [s.sd**2*np.exp(2*s.p[-2])*np.exp(-sum(D[j] for j in g))@a for g in s.G],s.m+(3*s.sd)**2*float(a.sum())
def first(X,Y,w=None,most=300,seed=0):
    """a smooth look at some of the rows, as if nothing stood apart -> (rows, the look, scatter in the units of the answer times its worth w)"""
    w=np.ones(len(Y)) if w is None else w; i=np.random.default_rng(seed).permutation(len(Y))[:most]; U=np.stack([seen(X[:,j]) for j in range(X.shape[1])],1)[i]; B=Build(U,Y[i],(.01*np.std(Y[i]*w[i])+1e-300)/w[i],(tuple(range(X.shape[1])),)); return i,B,float(np.std(Y[i]*w[i]))*.01*math.exp(B.p[-1])/3
def slopes(B,V):
    """how the look changes with each of its coordinates, at V"""
    K=s_=None; g=B.G[0]; K=B.K(g,B.p)*B.sd**2+(3*B.sd)**2+np.diag((B.e*math.exp(B.p[-1])/3)**2+1e-9*B.sd**2); a=cho_solve(cho_factor(K,lower=True),B.T); L=[math.exp(2*B.p[j])/np.var(B.U[:,j]) for j in g]
    k=B.sd**2*np.exp(2*B.p[-2])*np.exp(-sum(np.subtract.outer(V[:,j],B.U[:,j])**2/2*L[j] for j in g)); return np.stack([-(k*np.subtract.outer(V[:,j],B.U[:,j])*L[j])@a for j in g],1)
def joined(X,Y,w,seen_,log=None):
    """do two quantities act only together, as one thing that nobody has named? Then what the look changes with the one stands everywhere in the same proportion to what it changes with the other: of their logarithms, and it is a product of powers; of themselves, and it is a sum -> [(how much likelier than apart, i, j, formula of the one thing, its values)], the likeliest first"""
    i_,F,sg=seen_; U=F.U; X_=X[i_]; Y_=Y[i_]; d=X.shape[1]; G=slopes(F,U); o=[]; dl=np.stack([np.ones(len(U)) if np.allclose(U[:,j],X_[:,j]) else 1/X_[:,j] for j in range(d)],1)*G; v0=F.v; e=sg/w[i_]; C=[]; ok_=np.all(X_>0,0)
    for how,D in (("^",dl*X_),("+",dl)):
        for i,j in itertools.combinations(range(d),2):
            if how=="^" and not np.any(ok_[[i,j]]): continue
            A=D[:,[i,j]]; s2=np.linalg.svd(A,full_matrices=False); share=s2[1][1]**2/(np.sum(s2[1]**2)+1e-300); a,b=s2[2][0]
            if abs(a)<abs(b) if how=="+" or np.all(ok_[[i,j]]) else ok_[i]: i,j,a,b=j,i,b,a # of a power only the base may have a sign
            if share<.03 and .02<abs(b/(a+1e-300))<9: C.append((share,how,i,j,float(b/a)))
    C.sort()
    for share,how,i,j,c in C[:5]:
        if how=="^": r=min((1,-1,.5,-.5,1/3,-1/3,2/3,-2/3,.25,-.25),key=lambda z:abs(z-c)); c=r if abs(c-r)<.12 else c
        else: c=round(c) if abs(c-round(c))<.06 and round(c) else c
        u=lambda X:X[:,i]*X[:,j]**c if how=="^" else X[:,i]+c*X[:,j]
        q=u(X_); keep_=[k for k in range(d) if k not in(i,j)]; V=np.c_[np.log(q) if np.all(q>0) and q.max()/q.min()>4 else q,U[:,keep_]]; B=Build(V,Y_,e,(tuple(range(d-1)),),np.r_[0.,F.p[keep_],F.p[-2:]],its=2)
        f=(f"x{i} x{j} *" if c==1 else f"x{i} x{j} inv *" if c==-1 else f"x{i} x{j} abs {float(c)!r} ^ *") if how=="^" else f"x{i} x{j} +" if c==1 else f"x{i} x{j} -1.0 * +" if c==-1 else f"x{i} x{j} {float(c)!r} * +"
        if log: log(f"  {f}: {share:.3f} {B.v:.1f} against {v0:.1f}")
        if B.v>v0-1: o.append((B.v-v0,i,j,f,u(X)))
    return sorted(o,key=lambda z:-z[0])
def shaky(X,Y):
    """how much of the answer is scatter, as far as a smooth look can tell -> its share of the spread"""
    return first(X,Y,most=200 if len(Y)<1000 else 450)[2]/(np.std(Y)+1e-300)
def builds(X,Y,w,seen_,log=None):
    """-> ([(how much likelier than undivided, way, groups, the look built so)], the likeliest first. seen_: what first() saw. way: "+" the groups add up to the answer, "*" they multiply"""
    d=X.shape[1]; i,F,sg=seen_; U=F.U; Y=Y[i]; sg=sg/w[i]; full=(tuple(range(d)),); P_,c_=F.parts(); look=c_+P_[0]; o=[]; W=[("+",np.arange(len(Y)),Y,sg)]
    k=np.flatnonzero((np.abs(look)>5*sg)&(np.sign(look)==np.sign(Y)))
    if len(k)>=40+10*d: W.append(("*",k,np.log(np.abs(Y[k])),sg[k]/np.abs(look[k])))
    for way,k,T,e in W if d>1 else []:
        B=Build(U[k],T,e,full,np.r_[F.p[:-1],math.log(3.)]); best=(B.v,full,B.p); v0=B.v
        while True: # the likeliest split of the groups there are
            N=[]
            for g in best[1]:
                for m in range(1,len(g)//2+1):
                    for a in itertools.combinations(g,m):
                        b=tuple(j for j in g if j not in a)
                        if len(a)==len(b) and a>b: continue
                        G=tuple(sorted([h for h in best[1] if h!=g]+[a,b])); N.append((Build(U[k],T,e,G,best[2],its=1),G))
            if not N: break
            B,G=max(N,key=lambda z:z[0].v)
            if log: log(f"  {way} {G} {B.v:.1f} against {best[0]:.1f}")
            if B.v<best[0]-1: break
            best=(B.v,G,B.p); o.append((B.v-v0,way,G,B))
    return sorted(o,key=lambda z:-z[0])
def children(X,Y,sg,way,B):
    """the questions that are left when the whole is taken apart sg: the scatter of each row -> [(quantities, answer, its scatter)]: what a group adds, or multiplies, when the others are taken as they look; the look itself may be off by a little"""
    from scipy.spatial import cKDTree
    U=np.stack([seen(X[:,j]) for j in range(X.shape[1])],1); P,c=B.tell(U); o=[]; whose=False
    for i,g in enumerate(B.G):
        r=sum(p for k,p in enumerate(P) if k!=i)
        if way=="+": o.append((g,Y-r-(c if i else 0.),1.1*sg)); continue
        f=np.exp(r+(c if i else 0.)); T=np.abs(Y)/f
        if not whose and (np.all(Y[f>np.median(f)]<0) or not np.all(Y[f>np.median(f)]>0)): # whose is the sign? It goes with the group in which neighbours share it
            V=U[:,list(g)]/U[:,list(g)].std(0); big=T>.2*np.median(T); k=np.flatnonzero(big); n_=cKDTree(V[k]).query(V[k],k=4)[1][:,1:]; same=float(np.mean(np.sign(Y[k])[n_]==np.sign(Y[k])[:,None]))
            if same>.85: whose=True; T=Y/f
        o.append((g,T,np.sqrt((sg/f)**2+(.007*T)**2)))
    return o if whose or way=="+" or np.mean(Y>0)>.98 else []
