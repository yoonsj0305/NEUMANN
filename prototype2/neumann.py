"""NEUMANN, prototype 2. A table goes in; a law comes out, said in the variables that matter.

  python3 neumann.py table.csv [seconds] [knowledge.json]        last column = what is to be explained

look      the exact side tries by itself first (a few rows say what is hopeless, all rows judge the rest)
field     a network learns the table; its slopes show what the answer does not depend on (field.py)
rewrite   every invariant that survives refutation makes the problem smaller (structure.py)
form      what is still entangled is taken apart into concepts by a second network (concept.py)
read      each concept is made exact while the others are undone; what is left over says which one is wrong (read.py)
refute    every candidate is fitted again without a part of the table and tested on that part
trim      whatever the data do not need is taken out
remember  shapes and learned curves stay in one memory that every later problem begins with (memory.py)"""
from core import *
from memory import Memory,subs
import re
def folds(X,rng):
    """parts of the table to be hidden"""
    n,d=X.shape; F=[]
    for j in range(d):
        u=np.unique(X[:,j])
        if 4<=len(u)<=12 and n>=12*len(u): F+=[X[:,j]==a for a in u[1:-1]]
    if F: q=rng.permutation(n); return F+[np.isin(np.arange(n),q[i::5]) for i in range(2)],"levels, and random rows"
    q=rng.permutation(n); j=[k for k in range(d) if len(np.unique(X[:,k]))>3] or list(range(d)); z=(X[:,j]-X[:,j].mean(0))/(X[:,j].std(0)+1e-300); m=np.sqrt((z**2).mean(1)); o=np.zeros(n,bool); o[np.argsort(m)[-max(2,int(.15*n)):]]=True
    return [o]+[np.isin(np.arange(n),q[i::5]) for i in range(5 if n<60 else 3 if n<400 else 2)],"outer rows and random rows"
def some(r,m,n): i=np.flatnonzero(m); return i if len(i)<=n else r.choice(i,n,replace=False)
class Judge:
    def __init__(s,X,Y,rng,n=400): s.F,s.kind=folds(X,rng); s.X,s.Y=X,Y; s.P=[(some(rng,~f,n),some(rng,f,n)) for f in s.F]; s.all=some(rng,np.ones(len(Y),bool),800); s.seen={}
    def __call__(s,e,its=25):
        k=len(e.split()); E=[]
        for a,b in s.P: f,g=fit(s.X[a],s.Y[a],e,its); d=np.mean((value(s.X[b],g)-s.Y[b])**2); E.append(min(1e6,d) if np.isfinite(d) else 1e6)
        m=float(np.mean(E)); s.last=np.log(np.array(E)+1e-24); return min(100,max(8,len(s.Y)/2))*float(s.last.mean())+1.7*k+8*strain(e),m
def trim(X,Y,e,tol=1.03,floor=1e-22,sec=6.):
    """take out, or replace by a number, everything whose absence the fit does not notice"""
    t0=time.process_time(); f,e=fit(X,Y,e,200); go=True
    while go:
        go=False; t=tree(e); C=[]
        def walk(t,put):
            if not isinstance(t,tuple): return
            C.append(put(1.)); C.append(put(0.)); [C.append(put(c)) for c in t[1:]]
            for i in range(1,len(t)): walk(t[i],lambda z,i=i:put(t[:i]+(z,)+t[i+1:]))
        walk(t,lambda z:z); C=sorted({post(c) for c in C},key=lambda c:len(c.split()))
        for c in C:
            if len(c.split())>=len(e.split()): continue
            if time.process_time()-t0>sec: return e
            g,h=fit(X,Y,c,40)
            if g<=max(f*tol,floor): g,h=fit(X,Y,c,200); e=h; f=max(min(f,g),floor/2); go=True; break
    return fit(X,Y,e,300)[1]
def solve(X,Y,names=None,mem=None,sec=300.,seed=0,log=print,name="",use=("reduce","concepts")):
    """-> dict(e: law over x/scale -> y/scale, predict, text, hidden, by, ...)"""
    X,Y=arr(X),arr(Y); n,d=X.shape; names=names or [f"x{j}" for j in range(d)]; mem=mem or Memory(); rng=np.random.default_rng(seed); t0=time.process_time(); left=lambda:sec-(time.process_time()-t0)
    sx=np.sqrt(np.mean(X**2,0))+1e-300; sy=np.std(Y)+1e-300; Z=X/sx; T=Y/sy; J=Judge(Z,T,rng); pool={}; lev=J.kind!="outer rows and random rows"; inner=[]; nets=[]; states=[]; floor=None
    def offer(es,by,its=25,st=None):
        for e in es:
            if pool and left()<.03*sec: break
            if st is not None: e=st.law(e)
            e=calm(e)
            k=" ".join(re.sub(r"^-?[\d.]+(e[-+]?\d+)?$","#",t) for t in e.split())
            if len(k)>600: continue
            s,m=J(e,its)
            if k not in pool or s<pool[k][0]: pool[k]=(s,m,e,by)
    best=lambda:min(pool.values(),key=lambda z:z[0])
    done=lambda t=1e-14:bool(pool) and min(z[1] for z in pool.values())<t
    def front(F):
        m=np.inf; o=[]
        for z in F:
            if z["f"]<m*.98: m=z["f"]; o.append(z["e"])
        return o
    parts=mem.parts(d); order=[i for i in range(len(J.P))] if lev else [1,0]+list(range(2,len(J.P)))
    def look(st,s,k,seeds=(),parts=(),maxl=36):
        a,b=J.P[order[k%len(order)]]; q=qv=None; A,Ta,B,Tb=Z[a],T[a],Z[b],T[b]
        if st is not None:
            A,Ta,q=st.table(A,Ta); B,Tb,qv=st.table(B,Tb)
            if st.pre=="1.0": q=qv=None
        F,m=search(A,Ta,B,Tb,mem.ops,s,seeds=seeds,parts=parts,w=q,wv=qv,seed=seed*7+k*13+(0 if st is None else 100+len(st.V)),maxl=maxl); offer(front(F),"exact side alone" if st is None else "invariants, then exact side",st=st); return m
    small=n<80 or d==1; m=0
    def plain(Z,T): # what anyone would try first: a weighted sum, a product of powers, an exponential of a sum
        L=" ".join(f"x{j} 0.1 * {'+' if j else ''}" for j in range(d))+" 0.1 +"; o=[L]
        if np.all(Z>0): P=" ".join(f"x{j} 0.5 ^ {'*' if j else ''}" for j in range(d)); o+=[f"{P} 1.0 *",f"{P} 1.0 * 0.0 +"]
        if np.all(T>0): o+=[f"{L} exp"]
        return [fit(Z,T,e,200)[1] for e in o]
    first=[]; A=J.P[1][0]
    for e in plain(Z[A],T[A]): first+=[e]+([trim(Z[A],T[A],e,1.02)] if d>1 else [])
    offer(first,"plain first try",60)
    for k in range(2): 
        if not done(): m+=look(None,sec*(.45 if small else .07),k,seeds=first,parts=parts)
    log(f"  exact side alone: hidden part {best()[1]:.1e}   ({m} expressions, {sec-left():.0f} s; hidden: {J.kind})")
    if not small and not done():
        from structure import reduce,State
        h=len(J.F)-1; b=J.P[h][1]; a=some(rng,~J.F[h],6000); noisy=False
        if mem.curves and "concepts" in use and d>1: # learn a little, and see whether what is known already says it
            from concept import CNet; from read import Reading
            c=CNet(Z[a],T[a],Z[b],T[b],K=1,starts=1,steps=1200,batch=192,seed=seed)
            if c.v<.02:
                u=np.arange(len(a))[:600]; R=Reading(Z[a][u],T[a][u],Z[b],T[b],c.curves(Z[a][u])[0],c.curves(Z[b])[0],np.asarray(c.P["w"]),c.P["b"],ops=mem.ops,seed=seed,log=log,parts=mem.parts(1)); r=R.recall()
                if 1e-12<r[0]<1e-5: r=R.run(min(left()*.55,sec*.4)) # nearly said already: go on from here
                if r[2]: offer([r[2]],"memory",60)
                if r[0]<1e-12: inner+=[e for (k,j),e in R.E.items() if (k,j) not in R.dead]; nets.append((c.v,1,c))
            log(f"  a first short look with what is known: network {c.v:.1e}   ({sec-left():.0f} s)")
        if "reduce" in use and d>1 and not done():
            st=reduce(Z[a],T[a],Z[b],T[b],names,seed=seed,log=log,sec=sec*.35); floor=st[0].v; whole=st[0]
            if floor>1e-3 and best()[1]>.5*floor: noisy=True; log("  the table is noisy or rough: invariants are judged by whether they predict better"); st=reduce(Z[a],T[a],Z[b],T[b],names,seed=seed,log=log,sec=sec*.2,noisy=True,steps=3000); floor=min(floor,st[0].v)
            states=[s for s in st[1:]][::-1][:3]
            for k in range(2):
                for s in states[:2]:
                    if not done(): look(s,sec*(.1 if len(s.V)>1 else .06),k,parts=mem.parts(len(s.V)))
            if states: log(f"  said in the new variables: hidden part {best()[1]:.1e}   ({sec-left():.0f} s)")
        base=next((s for s in states if len(s.V)>=2),None) if states else State([f"x{j}" for j in range(d)]) # a one-variable problem has nothing left to take apart
        if "concepts" in use and base is not None and len(base.V)>1 and not done(1e-13) and left()>.2*sec:
            from concept import CNet; from read import Reading
            U,Tu,q=base.table(Z[a],T[a]); Uv,Tv,qv=base.table(Z[b],T[b])
            if len(base.V)==d and hasattr(st[0].F,"curves"): nets.append((st[0].v,1,st[0].F)) # already learned
            for K in((1,2) if not nets else (2,)):
                if nets and nets[0][0]<2e-4: break # one product of concepts already carries the table
                c=CNet(U,Tu,Uv,Tv,K=K,starts=1,steps=5000,seed=seed,known=mem.nets if K==1 else ()); v=float(np.mean(((c(Uv)-Tv)*qv)**2)); nets.append((v*(1.5 if K>1 else 1),K,c)); log(f"  network of concepts, {K} term(s) over {len(base.V)} variables: hidden part {v:.1e}{' (started from what is known)' if getattr(c,'warm',False) else ''}   ({sec-left():.0f} s)")
            nets.sort(key=lambda z:z[0]); v,K,net=nets[0]
            if v<max(30*(floor or 1),1e-3) or v<best()[1]:
                u=np.arange(len(a))[:1500]; g,sp=net.curves(Uv); live=int((sp>.004).sum()); per=max(4.,left()*.8/(live*2.2+.01))
                R=Reading(U[u],Tu[u],Uv,Tv,net.curves(U[u])[0],net.curves(Uv)[0],np.asarray(net.P["w"]),net.P["b"],ops=mem.ops,sec=per,seed=seed,log=log,parts=mem.parts(1)); r=R.run(left()*.85); 
                if r[2]: offer([r[2]],"concepts read",60,st=base); inner+=[e for (k,j),e in R.E.items() if (k,j) not in R.dead]
                log(f"  concepts read: whole law, hidden part {r[0]:.1e}   ({sec-left():.0f} s)")
    i=2
    while left()>max(4,.1*sec) and not done(1e-18): # the rest of the time goes to what is best so far, on another hidden part each time
        top=sorted(pool.values())[:6]; es=[z[2] for z in top]; ps=[post(t) for e in es[:3] for t in subs(tree(e)) if 3<len(post(t).split())<16]; look(None,max(3,min(left()*.7,sec*.15)),i,seeds=es,parts=ps[:24]+parts,maxl=44); i+=1
        if i>12: break
    C=[(J(e,60)[0],e) for _,_,e,_ in sorted(pool.values())[:5]]; C+=[(J(e2,60)[0],e2) for _,e in C[:3] for e2 in[trim(Z[J.all],T[J.all],e)]]; s,e=min(C)
    if J(e,60)[1]>1e-6: # with noise: the plainest law that is not clearly worse on the hidden parts
        J(e,60); E0=J.last.copy(); K=lambda e:1.7*len(e.split())+8*strain(e); cand=[e]
        for z in sorted(pool.values(),key=lambda z:z[1])[:60]+[(0,0,x) for x in first]:
            if left()<.05*sec: break
            J(z[2],60); D=J.last-E0
            if D.mean()<=.5*D.std()/math.sqrt(len(D)-1)+.02: cand.append(z[2])
        e=min(cand,key=K); e=min([e]+[t for t in[trim(Z[J.all],T[J.all],e,1.01)] if J(t,60)[1]<=J(e,60)[1]*1.02],key=K)
    f,e=fit(Z[J.all],T[J.all],e,300); m=J(e,60)[1]; B=best()
    law=dict(e=e,sx=sx.tolist(),sy=float(sy),names=names,fit=f,hidden=m,by=B[3],cpu=time.process_time()-t0,text=say(e,[f"({a}/{b:.4g})" for a,b in zip(names,sx)]),len=len(e.split()),floor=floor); law["predict"]=lambda X:value(arr(X)/sx,e)*sy; law["variables"]=[say(v,names) for v in states[0].V]+([f"in front: {say(states[0].pre,names)}"] if states[0].pre!="1.0" else []) if states else None
    law["full"]=law["predict"]; law["unnamed"]=0.
    if floor and n>=200 and m>1.15*floor and m>1e-6: # what the law does not say but the network sees is kept, and said to be unnamed
        from field import Field
        a,b=J.P[-1]; a=some(rng,~J.F[-1],6000); w=max(1,min(60,int(len(a)**.5))); R_=T-value(Z,e); G=Field(Z[a],R_[a],Z[b],R_[b],W=64,steps=6000,seed=seed+3,wd=1e-2); r0=float(np.mean(R_[b]**2)); law["unnamed"]=1-G.v/r0
        if G.v<.9*r0: law["full"]=lambda X:(value(arr(X)/sx,e)+G(arr(X)/sx))*sy
        log(f"  what the law leaves unsaid: the network accounts for {max(0,law['unnamed']):.0%} of the remainder")
    if m<1e-6 or (floor and m<1.2*floor): law["learned"]=mem.learn(name or "table",e,nets[0][2] if nets and nets[0][0]<1e-3 else None,inner)
    return law
if __name__=="__main__":
    a=np.genfromtxt(sys.argv[1],delimiter=",",names=True); N=a.dtype.names; l=solve(np.stack([a[n] for n in N[:-1]],1),a[N[-1]],list(N[:-1]),mem=Memory(sys.argv[3] if len(sys.argv)>3 else None),sec=float(sys.argv[2]) if len(sys.argv)>2 else 300.,name=N[-1]); print(f"{N[-1]} = {l['sy']:.6g} * [ {l['text']} ]\nvariables that matter: {l['variables']}\nhidden part {l['hidden']:.2e}, by: {l['by']}, {l['cpu']:.0f} CPU s")
