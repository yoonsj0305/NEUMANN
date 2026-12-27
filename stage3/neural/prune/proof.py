"""Proof that two chains of the system's own operations are the same on every list, of any length.
Only for operations whose inside is known (formed rules and machines) and that keep the order or turn it round. Such an operation writes for each element something that depends on the element, on a finite summary of what stands before it and on a finite summary of what stands after it.
Two of them in a row are again of this kind: the summary before the second depends on the part after only through finitely many cases, so it is kept as a table over those cases.
What stands before and what stands after an element are independent of each other. So if, for every pair of summaries that can occur and every symbol, both chains write the same for the element, they are the same function. All cases are gone through; no list is sampled.
It can fail to prove something true (the same answer written by different elements, sorting, too many summaries). Then the statement stays `seen`."""
from rule import *
from scan import Scan
class No(Exception): pass
class Way:
    """f0, f(state,symbol), b0, b(state,symbol), w(front,back,symbol); turned: the result is then read backwards"""
    def __init__(s,f0,f,b0,b,w,turned=False): s.f0,s.f,s.b0,s.b,s.w,s.turned=f0,f,b0,b,w,turned
def close(x0,step,most):
    seen=[x0]; have={x0}
    for x in seen:
        for a in range(4):
            y=step(x,a)
            if y not in have:
                have.add(y); seen.append(y)
                if len(seen)>most: raise No("too many")
    return seen
def of_rule(r):
    p=r.parts()
    if any(t>=r.nb1 for t in p["relations"]) or p["order"]=="by": raise No("order or depth")
    T=p["relations"]; R=r.rel1.reshape(8,16,16); side=r.side; par=lambda t:any((R[t][i]!=R[t][i^m]).any() for i in range(16) for m in(1,2)) or any((R[t][:,j]!=R[t][:,j^m]).any() for j in range(16) for m in(1,2)); use=bool(p["stay_parity"]) or any(par(t) for t in T); rel=[any((R[t][:,j]!=R[t][:,j^m]).any() for j in range(16) for m in(1,2)) for t in T]; far=any(rel); mp=r.map.tolist(); cnt=r.cnt
    def step(z,a): k,S=z; return ((k^1) if use else 0,frozenset({(x,q,(d^1) if far else 0) for x,q,d in S}|{(a,k if far else 0,1 if far else 0)}) if T else S)      # my parity on this side, and who has been passed: symbol, its parity on this side, whether it stands an odd number of places away
    def w(F,B,a):
        (fp,P_),(bp,Q)=F,B; b=a<<2|(1-fp if False else fp)<<1|bp; h=0
        for t in T:
            if side[t]==0: y=any(R[t][b,x<<2|q<<1|((bp^d)&1)] for x,q,d in P_)
            else: y=any(R[t][b,x<<2|((fp^d)&1)<<1|q] for x,q,d in Q)
            h|=int(y)<<(4+t)
        return (mp[a],)*int(cnt[b|h])
    z0=(0,frozenset()); return Way(z0,step,z0,step,w,p["order"]=="reversed")
def of_scan(m):
    c=m._c; nf,nb=[[list(c_[4*h:4*h+4]) for h in range(len(c_)//4)] for c_ in(c.nf,c.nb)]
    def go(N,lim):
        def f(h,a):
            y=N[h][a]
            if y>=lim: raise No("undecided")
            return y
        return f
    f,b=go(nf,16),go(nb,8)
    def out(h,g,a):
        k=(h*8+g)*4+a; n=c.el[k]
        if n>2: raise No("undecided")
        return tuple(c.es[2*k+q] for q in range(n))
    if not m.each: return Way(0,f,0,b,out)
    each=lambda q:(lambda z,a:tuple(q(z[s],int(s!=a)) for s in range(4)))
    def o1(F,B,a):
        n=c.el[(F[a]*8+B[a])*4]
        if n>2: raise No("undecided")
        return (a,)*n
    return Way((0,)*4,each(f),(0,)*4,each(b),o1)
ID=Way(0,lambda h,a:0,0,lambda h,a:0,lambda F,B,a:(a,))
mirror=lambda m:Way(m.b0,m.b,m.f0,m.f,lambda F,B,a:m.w(B,F,a)[::-1],m.turned)
def after(g,f,most):
    """g after f, as one of the same kind"""
    if f.turned: g=mirror(g)
    BF=close(f.b0,f.b,most); FF=close(f.f0,f.f,most); bi={b:k for k,b in enumerate(BF)}; fi={h:k for k,h in enumerate(FF)}
    def fs(z,w):
        for c in w: z=g.f(z,c)
        return z
    def bs(z,w):
        for c in reversed(w): z=g.b(z,c)
        return z
    def F(z,a): h,t=z; return (f.f(h,a),tuple(fs(t[bi[f.b(b,a)]],f.w(h,b,a)) for b in BF))
    def B(z,a): b,t=z; return (f.b(b,a),tuple(bs(t[fi[f.f(h,a)]],f.w(h,b,a)) for h in FF))
    def w(X,Y,a):
        (h,t),(b,u)=X,Y; m=f.w(h,b,a); L_=t[bi[f.b(b,a)]]; R_=u[fi[f.f(h,a)]]; out=()
        for k,c in enumerate(m): out+=g.w(fs(L_,m[:k]),bs(R_,m[k+1:]),c)
        return out
    return Way((f.f0,tuple(g.f0 for _ in BF)),F,(f.b0,tuple(g.b0 for _ in FF)),B,w,f.turned!=g.turned)
def same(p,q,most=48,cases=60000):
    """are the two chains (outermost first) the same function? True only when it is proven"""
    try:
        Z=[]
        for z in(p,q):
            m=ID
            for o in reversed(z): m=of(o) if m is ID else after(of(o),m,most)
            Z.append(m)
        a,b=Z
        if a.turned!=b.turned: return False
        X=close((a.f0,b.f0),lambda z,s:(a.f(z[0],s),b.f(z[1],s)),4*most); Y=close((a.b0,b.b0),lambda z,s:(a.b(z[0],s),b.b(z[1],s)),4*most)
        if len(X)*len(Y)*4>cases: return False
        return all(a.w(x[0],y[0],s)==b.w(x[1],y[1],s) for x in X for y in Y for s in range(4))
    except No: return False
def of(o): return of_scan(o) if isinstance(o,Scan) else of_rule(o)
def runs(m,x):
    """the operation carried out through its summaries, to test that the translation is right"""
    F=[m.f0]; B=[m.b0]
    for a in x: F.append(m.f(F[-1],a))
    for a in reversed(x): B.append(m.b(B[-1],a))
    o=tuple(c for k,a in enumerate(x) for c in m.w(F[k],B[len(x)-1-k],a)); return o[::-1] if m.turned else o
