"""NEUMANN, first running prototype. A table goes in; a law comes out, with the concepts it is made of, or, where no exact law is found, the network's concepts as they are.

  python3 neumann.py table.csv [seconds]        last column = what is to be explained

look      the exact side tries by itself first
form      where that is not enough, the network forms concepts (concept.py)
read      each concept is made exact while the others are undone (read.py)
refute    every candidate is fitted again without a part of the table and tested on that part: a whole level of a variable where there are levels, the outer rows, and random rows
trim      whatever the data do not need is taken out
remember  parts of laws found so far are offered to the next search (Memory); operations formed by itself join the vocabulary (library.py)"""
from core import *
import re
class Memory:
    """laws found so far; their parts are used again. ops: the present vocabulary"""
    def __init__(s,ops=None): s.ops=list(ops or "sq cube sqrt exp log sin cos tanh abs inv".split()); s.laws=[]; s.concepts=[]
    def parts(s,K,most=40):
        out=[]
        for l in s.laws[-20:]:
            for t in subs(tree(l["e"])):
                v=sorted({a for a in post(t).split() if a[0]=="x"})
                if len(post(t).split())>=4 and len(v)==1: out+=[re.sub(r"x\d+",f"x{k}",post(t)) for k in range(K)]
        return list(dict.fromkeys(out))[:most]
def subs(t):
    if isinstance(t,tuple):
        yield t
        for c in t[1:]: yield from subs(c)
def folds(X,rng):
    """parts of the table to be hidden"""
    n,d=X.shape; F=[]
    for j in range(d):
        u=np.unique(X[:,j])
        if 4<=len(u)<=12 and n>=12*len(u): F+=[X[:,j]==a for a in u[1:-1]]
    if F: return F,"levels"
    z=(X-X.min(0))/(np.ptp(X,0)+1e-300); m=np.max(np.abs(z-.5),1); q=rng.permutation(n)
    F=[m>=np.quantile(m,.85)]+[np.isin(np.arange(n),q[i::5]) for i in range(5 if n<60 else 2)]; return F,"outer rows and random rows"
def some(r,m,n): i=np.flatnonzero(m); return i if len(i)<=n else r.choice(i,n,replace=False)
class Judge:
    def __init__(s,X,Y,rng,n=400): s.F,s.kind=folds(X,rng); s.X,s.Y=X,Y; s.P=[(some(rng,~f,n),some(rng,f,n)) for f in s.F]; s.all=some(rng,np.ones(len(Y),bool),800); s.seen={}
    def __call__(s,e,its=25):
        k=len(e.split()); E=[]
        for a,b in s.P: f,g=fit(s.X[a],s.Y[a],e,its); d=np.mean((value(s.X[b],g)-s.Y[b])**2); E.append(min(1e6,d) if np.isfinite(d) else 1e6)
        m=float(np.mean(E)); return min(100,max(15,len(s.Y)/20))*math.log(m+1e-24)+1.2*k,m
def trim(X,Y,e,tol=1.03,floor=1e-22):
    """take out, or replace by a number, everything whose absence the fit does not notice"""
    f,e=fit(X,Y,e,200); go=True
    while go:
        go=False; t=tree(e); C=[]
        def walk(t,put):
            if not isinstance(t,tuple): return
            C.append(put(1.)); C.append(put(0.)); [C.append(put(c)) for c in t[1:]]
            for i in range(1,len(t)): walk(t[i],lambda z,i=i:put(t[:i]+(z,)+t[i+1:]))
        walk(t,lambda z:z); C=sorted({post(c) for c in C},key=lambda c:len(c.split()))
        for c in C:
            if len(c.split())>=len(e.split()): continue
            g,h=fit(X,Y,c,40)
            if g<=max(f*tol,floor): g,h=fit(X,Y,c,200); e=h; f=max(min(f,g),floor/2); go=True; break
    return fit(X,Y,e,300)[1]
def solve(X,Y,names=None,mem=None,sec=300.,seed=0,use_net=True,log=print,tough=1e-10):
    """-> dict(e: law over x/scale -> y/scale, ...)"""
    X,Y=arr(X),arr(Y); n,d=X.shape; names=names or [f"x{j}" for j in range(d)]; mem=mem or Memory(); rng=np.random.default_rng(seed); t0=time.process_time(); left=lambda:sec-(time.process_time()-t0)
    sx=np.sqrt(np.mean(X**2,0))+1e-300; sy=np.std(Y)+1e-300; Z=X/sx; T=Y/sy; J=Judge(Z,T,rng); pool={}; how={}
    def offer(es,by,its=25):
        for e in es:
            k=" ".join(re.sub(r"^-?[\d.]+(e[-+]?\d+)?$","#",t) for t in e.split())
            s,m=J(e,its)
            if k not in pool or s<pool[k][0]: pool[k]=(s,m,e); how[k]=by
    def best(): k=min(pool,key=lambda k:pool[k][0]); return pool[k]+(how[k],)
    def front(F):
        m=np.inf; o=[]
        for z in F:
            if z["f"]<m*.98: m=z["f"]; o.append(z["e"])
        return o
    nf=len(J.P) if J.kind=="levels" else 2; tried=0
    for i in range(nf):
        a,b=J.P[i] if J.kind=="levels" else J.P[[1,0][i]]; F,k=search(Z[a],T[a],Z[b],T[b],mem.ops,sec*(.18 if use_net else .9)/nf,parts=mem.parts(d),seed=seed*7+i,maxl=36); tried+=k; offer(front(F),"exact side alone")
        if best()[1]<1e-20: break
    s,m,e,by=best(); log(f"  exact side alone: hidden part {m:.1e}   ({tried} expressions, {sec-left():.0f} s; hidden: {J.kind})"); net=None; notes=[]
    if use_net and m>tough and n>=60:
        from concept import CNet; from read import Reading
        h=1 if len(J.P)>1 else 0; a,b=J.P[h]; a=some(rng,~J.F[h],6000); nets=[]
        for K,out in(((1,False),(2,False)) if d>1 else ((1,False),)): 
            if nets and nets[0][0]<2e-4: break # one product of concepts already carries the table
            c=CNet(Z[a],T[a],Z[b],T[b],K=K,out=out,starts=1,steps=5000,seed=seed); nets.append((c.v*(1.5 if K>1 else 1),K,c)); log(f"  network of concepts, {K} term(s): hidden part {c.v:.1e}   ({sec-left():.0f} s)")
        nets.sort(key=lambda z:z[0]); _,K,net=nets[0]; g,sp=net.curves(Z[b]); u=a[:1500]; live=int((sp>.004).sum()); per=max(4.,left()*.8/(live*2.2+.01))
        R=Reading(Z[u],T[u],Z[b],T[b],net.curves(Z[u])[0],net.curves(Z[b])[0],np.asarray(net.P["w"]),net.P["b"],ops=mem.ops,sec=per,seed=seed,log=log)
        r=R.run(left()*.85); offer([r[2]],"concepts read",60); log(f"  concepts read: whole law, hidden part {r[0]:.1e}   ({sec-left():.0f} s)")
        if left()>10 and best()[1]>1e-18:
            es=[z[2] for z in sorted(pool.values())[:6]]; parts=[post(t) for e in es[:3] for t in subs(tree(e)) if 3<len(post(t).split())<16]
            for i in range(min(2,len(J.P))): a,b=J.P[i]; F,k=search(Z[a],T[a],Z[b],T[b],mem.ops,max(3,left()/(2-i)*.8),seeds=[trim(Z[a],T[a],e,1.02) for e in es],parts=parts,seed=seed*7+50+i,maxl=44); offer(front(F),"after the concepts, exact side")
    top=sorted(pool.values())[:5]; C=[(J(e,60)[0],e) for _,_,e in top]; C+=[(J(e2,60)[0],e2) for _,e in C[:3] for e2 in[trim(Z[J.all],T[J.all],e)]]; s,e=min(C); f,e=fit(Z[J.all],T[J.all],e,300); m=J(e,60)[1]; by=best()[3]
    law=dict(e=e,sx=sx.tolist(),sy=float(sy),names=names,fit=f,hidden=m,by=by,cpu=time.process_time()-t0,text=say(e,[f"({a}/{b:.4g})" for a,b in zip(names,sx)]),len=len(e.split())); law["predict"]=lambda X:value(arr(X)/sx,e)*sy; law["net"]=net
    if m<1e-6: mem.laws.append(dict(e=e))
    return law
if __name__=="__main__":
    a=np.genfromtxt(sys.argv[1],delimiter=",",names=True); N=a.dtype.names; l=solve(np.stack([a[n] for n in N[:-1]],1),a[N[-1]],list(N[:-1]),sec=float(sys.argv[2]) if len(sys.argv)>2 else 300.); print(f"{N[-1]} = {l['sy']:.6g} * [ {l['text']} ]\nhidden part {l['hidden']:.2e}, by: {l['by']}, {l['cpu']:.0f} CPU s")
