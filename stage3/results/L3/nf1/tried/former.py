"""neural formation of concepts: reads a world's own experience, writes bodies, pools the evidence of all problems for each body"""
import sys,os,ctypes,pickle,time,itertools,random,collections,numpy as np,jax,jax.numpy as jnp
from model import *; from ns_score import *; import abs_lang as L; from symb import sols,sx
TOK="inc dec dbl half sq add sub mul div mod max min x r1 r2 r3 #0 #1 #2".split(); ID={t:i for i,t in enumerate(TOK)}
lib=ctypes.CDLL("./libgen3.so"); ptr=lambda a:a.ctypes.data_as(ctypes.c_void_p); BIG=1e15
_r=random.Random("NF-PROBE"); _pk=lambda:float(_r.choice((_r.randint(0,9),_r.randint(0,60),_r.randint(0,900)))); ENV={k:np.array([_pk() for _ in range(64)]) for k in ("#0","#1","#2")+L.LEAVES}
def holes(t): return sorted({l for l in L.leaves(t) if l[0]=="#"})
def ident(t):
    """identity as a function up to the names of the holes"""
    h=holes(t); best=None
    for p in itertools.permutations(h):
        v=L.value(t,{**ENV,**{a:ENV[f"#{i}"] for i,a in enumerate(p)}}); k=np.where(np.isnan(v),-1.,v).tobytes(); best=k if best is None or k<best else best
    return len(h),best
SMALL={ident(t) for l in ("#0","#1")+L.LEAVES for t in [l]+[(o,l) for o in L.UN]+[(o,l,q) for o in L.BN for q in ("#0","#1")+L.LEAVES]}
def usable(t):
    if L.ops(t)<2: return None
    v=L.value(t,ENV)
    if np.isnan(v).mean()>.5: return None
    for h in holes(t):
        if L._bi and np.array_equal(np.nan_to_num(L.value(t,{**ENV,h:ENV[h][::-1]}),nan=-1),np.nan_to_num(v,nan=-1)): return None
    k=ident(t); return None if k in SMALL else k
def dec(tk):
    it=iter(tk)
    def g():
        a=next(it); 
        if a>=12: return TOK[a]
        return (TOK[a],g()) if a<5 else (TOK[a],g(),g())
    try: t=g()
    except StopIteration: return None
    m={}; 
    def ren(t): return t if isinstance(t,str) and t[0]!="#" else m.setdefault(t,f"#{len(m)}") if isinstance(t,str) else (t[0],)+tuple(ren(c) for c in t[1:])
    return ren(t)
def enc(t):
    """written form used in training: larger part of a commutative operation first, holes named in order"""
    def srt(t):
        if isinstance(t,str): return t
        a=[srt(c) for c in t[1:]]; rk=lambda c:40 if isinstance(c,str) and c[0]!="#" else 30 if isinstance(c,str) else ID[c[0]]
        if t[0] in ("add","mul","max","min") and rk(a[1])<rk(a[0]): a=a[::-1]
        return (t[0],)+tuple(a)
    m={}; out=[]
    def w(t):
        if isinstance(t,str): out.append(ID[m.setdefault(t,f"#{len(m)}")] if t[0]=="#" else ID[t])
        else: out.append(ID[t[0]]); [w(c) for c in t[1:]]
    w(srt(t)); return out
class Sub:
    def __init__(s,fn,kind="net"):
        s.P=jax.tree.map(jnp.asarray,pickle.load(open(fn,"rb"))); s.kind=kind; s.h=jax.jit(lambda F,M:trunk(s.P,F,M,kind))
        def smp(h,key):
            st=start(s.P,h); prev=jnp.full(h.shape[:1],NT); need=jnp.ones(h.shape[0],int); out=[]
            for i in range(7):
                st=cell(s.P,st,s.P["emb"][prev]); key,k=jax.random.split(key); l=logits(s.P,st,h); t=jax.random.categorical(k,l); t=jnp.where(need>0,t,-1); need=need+jnp.where(t<0,0,jnp.where(t<5,0,jnp.where(t<12,1,-1))); out.append(t); prev=jnp.maximum(t,0)
            return jnp.stack(out,1),need
        s.smp=jax.jit(smp)
        def many(h,T):                                   # goals x bodies
            return jax.vmap(lambda t:logp(s.P,h,jnp.broadcast_to(t,(h.shape[0],8)),kind))(T).T
        s.many=jax.jit(many)
    def feat(s,V,m):
        n=len(V); N=(n+63)//64*64; F=np.zeros((N,13,NF),np.float32); lib.featg(n,ptr(np.ascontiguousarray(V)),ptr(np.array(m,np.int32)),ptr(F)); M=np.zeros((N,13),np.float32)
        for i,k in enumerate(m): M[i,:k]=1
        M[n:,0]=1; return np.concatenate([np.asarray(s.h(F[i:i+64],M[i:i+64])) for i in range(0,N,64)])[:n]
def rows(p,la):
    v=p["v"][:16]
    if la: v=[0]+[v[i]-v[i-1] for i in range(1,16)]
    if min(v)<0: return None
    s=3+la; return {"x":[p["off"]+i for i in range(s,16)],**{f"r{k}":[v[i-k] for i in range(s,16)] for k in (1,2,3)}},v[s:16]
def goals(P,fn,g,ids=None):
    """[(problem, goal rows, m, solved)]: every part of an own solution, and the untouched problem where there is none"""
    out=[]
    for l in open(fn):
        a=l.split()
        if a[0]!=g or (ids is not None and a[1] not in ids): continue
        p=P[a[1]]
        if a[8]!="-":
            E,y=rows(p,int(a[7])); env={k:np.array(z,float) for k,z in E.items()}; seen=set()
            def w(t):
                if isinstance(t,str): return
                [w(c) for c in t[1:]]
                if L.ops(t)<2: return
                u=L.value(t,env)
                if u.tobytes() in seen or np.isnan(u).any(): return
                seen.add(u.tobytes()); out.append((a[1],env,u,1))
            w(parse(a[8]))
        else:
            for la in (0,1):
                r=rows(p,la)
                if r: out.append((a[1],{k:np.array(z,float) for k,z in r[0].items()},np.array(r[1],float),0))
    V=np.zeros((len(out),13,6)); m=[]
    for i,(_,e,y,_) in enumerate(out):
        k=len(y); m.append(k)
        for j,q in enumerate(("x","r1","r2","r3")): V[i,:k,j]=e[q]
        V[i,:k,4]=V[i,:k,5]=y
    return out,V,m
def reference(s,n=256):
    z=lambda *q:np.zeros(q,np.int32); F=np.zeros((n,13,NF),np.float32);M=np.zeros((n,13),np.float32); lib.gen(ctypes.c_uint64(777),n,ptr(F),ptr(M),ptr(z(n,24)),ptr(z(n,2)),0,ptr(z(n,6)),ptr(z(n,8))); return np.asarray(s.h(F,M))
def propose(s,G,V,m,ref,S=64,keep=320,eps=.2,seed=0):
    """bodies written for each goal, then judged by all problems together: sum over problems of log(1-eps+eps*P(body|goal)/P(body))"""
    h=s.feat(V,m); key=jax.random.PRNGKey(seed); C={}; pr=sorted({x[0] for x in G}); ix={p:i for i,p in enumerate(pr)}; sup=collections.defaultdict(set)
    N=(len(h)+31)//32*32; hp=np.zeros((N,h.shape[1]),np.float32); hp[:len(h)]=h
    for i in range(0,N,32):
        key,k=jax.random.split(key); T,need=s.smp(jnp.repeat(hp[i:i+32],S,0),k); T=np.asarray(T); need=np.asarray(need)
        for j in range(32*S):
            a=i+j//S
            if a>=len(h) or need[j]: continue
            tk=tuple(int(x) for x in T[j] if x>=0); C.setdefault(tk,set()).add(ix[G[a][0]])
    by={}
    for tk,ps in C.items():
        t=dec(tk); k=usable(t) if t else None
        if k is None: continue
        b=by.setdefault(k,[t,set()]); b[1]|=ps
        if (L.ops(t),len(repr(t)))<(L.ops(b[0]),len(repr(b[0]))): b[0]=t
    top=sorted(by.items(),key=lambda x:-len(x[1][1]))[:keep]; T=np.full((keep,8),-1,np.int32)
    for i,(k,b) in enumerate(top): e=enc(b[0]); T[i,:len(e)]=e
    lp=np.concatenate([np.asarray(s.many(jnp.asarray(hp[i:i+32]),T)) for i in range(0,N,32)])[:len(h)]; p0=np.asarray(s.many(jnp.asarray(ref),T)); p0=np.log(np.exp(p0).mean(0)+1e-9)
    best=np.full((len(pr),keep),-1e9)
    for a,x in enumerate(G): best[ix[x[0]]]=np.maximum(best[ix[x[0]]],lp[a])
    sc=np.log(1-eps+eps*np.exp(np.clip(best-p0,-20,12))).sum(0); o=[i for i in np.argsort(-sc) if i<len(top)]
    return [(top[i][1][0],float(sc[i]),len(top[i][1][1])) for i in o],len(by)
def blind(s,G,m,ref,seed,S=64):
    """control: the same number of bodies, written without the problem in view (states of unrelated self-made problems), ordered by frequency"""
    key=jax.random.PRNGKey(seed+99); C=collections.Counter(); n=len(G)*S; h=jnp.asarray(ref); i=0
    while i<n:
        key,k=jax.random.split(key); T,need=s.smp(jnp.repeat(h,8,0),k); T=np.asarray(T); need=np.asarray(need); i+=len(T)
        for t,q in zip(T,need):
            if q==0: C[tuple(int(x) for x in t if x>=0)]+=1
    by={}
    for tk,c in C.items():
        t=dec(tk); k=usable(t) if t else None
        if k is not None: b=by.setdefault(k,[t,0]); b[1]+=c
    return [(b[0],b[1],b[1]) for b in sorted(by.values(),key=lambda b:-b[1])],len(by)
if __name__=="__main__":
    import json; pre,fn=sys.argv[1:3]; P=truth(pre+"_learn.txt"); H=json.load(open(pre+"_lib.json")); s=Sub(sys.argv[3],sys.argv[4]); ref=reference(s); tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); tot=collections.Counter()
    for g in H:
        t0=time.process_time(); G,V,m=goals(P,fn,g); R,n=propose(s,G,V,m,ref); t1=time.process_time(); hid=[ident(tt(c["body"])) for c in H[g]]; rk={ident(r[0]):i for i,r in enumerate(R)}
        fo=[ident(parse(l.strip())) for l in open(f"form/{g}.txt")]; st={}
        ranks=[rk.get(h) for h in hid]; print(g,"goals",len(G),"bodies",n,"cpu %.1f"%(t1-t0),"rank of hidden concepts",ranks,"| in form",[int(h in fo) for h in hid]); print("   top:",[sx(r[0]) for r in R[:10]])
        for h in hid: r=rk.get(h); tot["hidden"]+=1; tot["form"]+=h in fo; tot["top16"]+=r is not None and r<16; tot["top48"]+=r is not None and r<48; tot["any"]+=r is not None
    print(dict(tot))
