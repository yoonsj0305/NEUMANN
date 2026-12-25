"""Which middles of which problems come from one hidden function. N reads every middle, lets problems exchange what they saw twice, starts a group, adds a member or stops. L: a logistic on 270 exact facts of an agreeing pair.
Lessons: worlds the system made for itself (their hidden laws are its own): those of I0 first, then those of selfviews.py, seen as the loop sees them.  python3 groups.py <folder of worlds> <n> <seeds|L> <epochs> <out folder>"""
import os,sys,time,pickle,glob
os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"); H=os.path.dirname(os.path.abspath(__file__))
import numpy as np
NF,NG,D,NP,KEEP,W=60,12,48,18,64,85; NK=NP*KEEP; NE=NK*50; NA,NC=10,96
def init(seed):
    r=np.random.default_rng(seed); w=lambda i,o,s=1.:[r.normal(0,s*(2/i)**.5,(i,o)).astype(np.float32),np.zeros(o,np.float32)]
    return dict(a=w(NF,64),b=w(64,64),c=w(128+NG,96),d=w(96,D),m1=w(2*D+1,D),m2=w(2*D+1,D),u1=w(2*D,D,.3),u2=w(2*D,D,.3),s1=w(2*D+NG+4,64),s2=w(64,1,.1),n1=w(3*D+NG+3,64),n2=w(64,1,.1),stop=w(D+1,1,.1),none=[np.zeros(1,np.float32),np.zeros(1,np.float32)])
class Net:
    """the same formulas for lessons (jax) and for the loop (numpy); xp says which"""
    def __init__(s,xp): s.xp=xp
    def li(s,P,x): return x@P[0]+P[1]
    def rl(s,x): return s.xp.maximum(x,0)
    def unit(s,z): return z/s.xp.sqrt((z*z).sum(-1,keepdims=True)+1e-6)
    def vec(s,P,mean,mx,glob): return s.unit(s.li(P["d"],s.rl(s.li(P["c"],s.xp.concatenate([mean,mx,glob],1)))))
    def talk(s,P,z,own,use,k,top):
        """twice: every problem listens to its eight strongest links with other problems, and tells its own middles. top: (z)->(similarity, partner vector) of the closest middle of another problem"""
        for a in("1","2"):
            sim,zp=top(z); m=s.rl(s.li(P["m"+a],s.xp.concatenate([z,zp,sim[:,None]],1))); h=k(m,sim,own,use); z=s.unit(z+s.li(P["u"+a],s.xp.concatenate([z,h[own]],1)))
        return z,h
    def seed(s,P,z,h,glob,t4): return s.li(P["s2"],s.rl(s.li(P["s1"],s.xp.concatenate([z,h,glob,t4],-1))))[...,0]
    def nxt(s,P,g,c,gl,ex): return s.li(P["n2"],s.rl(s.li(P["n1"],s.xp.concatenate([g*c,abs(g-c),c,gl,ex],-1))))[...,0]
def load(f):
    z=np.load(f); d={k:z[k] for k in z.files}; n=len(d["own"]); A=np.full((n,W),-1,np.int32); A[d["row"].astype(int),d["place"].astype(int)[d["ent"].astype(int)]]=d["ent"]; d["A"]=A; b=np.zeros(A.shape,np.float32)
    c=np.bincount(d["ent"].astype(int),minlength=len(d["place"])); pl=d["place"].astype(int); tot=np.bincount(pl,c,W); kind=np.bincount(pl,minlength=W); w=-np.log2((c+1)/(tot[pl]+kind[pl]+1)); b[A>=0]=w[A[A>=0]]; d["bits"]=b; return d
def batch(d,r):
    """KEEP middles of every problem (marked ones first, up to a third), and NA questions: given these members, who comes next, or stop?"""
    own=d["own"].astype(int); y=d["y"].astype(int); A=d["A"]; idx=np.zeros(NK,int); use=np.zeros(NK,np.float32)
    for p in range(own.max()+1):
        q=np.nonzero(own==p)[0]; m=r.permutation(q[y[q]>0])[:KEEP//3]; o=r.permutation(np.setdiff1d(q,m))[:KEEP-len(m)]; q=np.concatenate([m,o]); idx[p*KEEP:p*KEEP+len(q)]=q; use[p*KEEP:p*KEEP+len(q)]=1
    T=np.where(use[:,None]>0,A[idx],-1); B=d["bits"][idx]; yy=y[idx]*(use>0); ow=np.repeat(np.arange(NP),KEEP); ent=T[T>=0]; row=np.nonzero(T>=0)[0]
    if len(row)>NE: return None
    pos=np.nonzero(yy)[0]; neg=np.nonzero((use>0)&(yy==0))[0]; mem=np.zeros((NA,2),int); cand=np.zeros((NA,NC),int); cu=np.zeros((NA,NC),np.float32); ex=np.zeros((NA,NC,3),np.float32); good=np.zeros((NA,NC+1),np.float32); aw=np.zeros(NA,np.float32)
    def agree(q): sh=(T>=0)&(q>=0); n=sh.sum(1); return np.nonzero(((T==q)|~sh).all(1)&(n>=8))[0],n,sh
    for a in range(NA):
        t=r.choice(pos) if len(pos) and a<6 else r.choice(neg); ms=[t]; q=T[t]
        for turn in range(1+(a%2)):
            c,n,sh=agree(q); c=c[~np.isin(ow[c],ow[ms])]
            if turn<a%2:
                g=c[(yy[c]==yy[t])&(yy[t]>0)]; e=g if len(g) else c
                if not len(e): break
                j=r.choice(e); ms.append(j); q=np.maximum(q,T[j])
        if len(ms)==1+(a%2): c,n,sh=agree(q); c=c[~np.isin(ow[c],ow[ms])]
        k=yy[ms[0]]; k=k if k and all(yy[m]==k for m in ms) else 0; g=(yy[c]==k)&(k>0); c=np.concatenate([r.permutation(c[g])[:NC//3],r.permutation(c[~g])]).astype(int)[:NC]
        if not len(c): continue
        aw[a]=1; mem[a]=[ms[0],ms[-1]]; cand[a,:len(c)]=c; cu[a,:len(c)]=1; ex[a,:len(c)]=np.stack([n[c]/64,(B[c]*sh[c]).sum(1)/128,np.full(len(c),len(ms)-1.)],1); w=(yy[c]==k)&(k>0); good[a,:len(c)]=w; good[a,NC]=not w.any()
    pad=lambda a,v:np.concatenate([a,np.full(NE-len(a),v,a.dtype)]); U=np.unique(ent); return dict(pf=d["pf"][pad(ent,0)].astype(np.float32),row=pad(row,NK-1).astype(np.int32),w=pad(np.ones(len(row),np.float32),0),glob=d["glob"][idx].astype(np.float32),own=ow,use=use,y=(yy>0).astype(np.float32),mem=mem,cand=cand,cu=cu,ex=ex,good=good,aw=aw)
def trainer(steps,lr=1.2e-3):
    import jax,jax.numpy as jnp,optax; N=Net(jnp)
    def fwd(P,b):
        e=N.rl(N.li(P["b"],N.rl(N.li(P["a"],b["pf"]))))*b["w"][:,None]; S=lambda x:jax.ops.segment_sum(x,b["row"],NK); z=N.vec(P,S(e)/jnp.maximum(S(b["w"]),1)[:,None],jnp.maximum(jax.ops.segment_max(e,b["row"],NK),0),b["glob"]); far=(b["own"][:,None]==b["own"][None])|(b["use"][None]==0)
        def top(z): s=jnp.where(far,-1.,z@z.T); j=s.argmax(1); return jnp.take_along_axis(s,j[:,None],1)[:,0],z[j]
        def k(m,sim,own,use): q=jnp.where(use>0,sim,-2.).reshape(NP,KEEP); v,i=jax.lax.top_k(q,8); g=jnp.take_along_axis(m.reshape(NP,KEEP,D),i[...,None],1); o=(v>-2)[...,None]; return (g*o).sum(1)/jnp.maximum(o.sum(1),1)
        z,h=N.talk(P,z,b["own"],b["use"],k,top); s=jnp.where(far,-1.,z@z.T).reshape(NK,NP,KEEP).max(2); return z,h,-jnp.sort(-s,1)[:,:4]
    def loss(P,b):
        z,h,t4=fwd(P,b); s=jnp.where(b["use"]>0,N.seed(P,z,h[b["own"]],b["glob"],t4),-1e9); a=jnp.concatenate([s,P["none"][0]]); la=jax.nn.log_softmax(a); any_=b["y"].max(); l1=-jnp.where(any_>0,jax.nn.logsumexp(jnp.where(b["y"]>0,la[:-1],-1e9)),la[-1])
        g=z[b["mem"]].mean(1); c=z[b["cand"]]; q=N.nxt(P,jnp.broadcast_to(g[:,None],c.shape),c,b["glob"][b["cand"]],b["ex"]); q=jnp.where(b["cu"]>0,q,-1e9); st=N.li(P["stop"],jnp.concatenate([g,(b["mem"][:,:1]!=b["mem"][:,1:]).astype(jnp.float32)],1)); lq=jax.nn.log_softmax(jnp.concatenate([q,st],1)); l2=-jax.nn.logsumexp(jnp.where(b["good"]>0,lq,-1e9),1)
        l2=(l2*b["aw"]).sum()/jnp.maximum(b["aw"].sum(),1); return l1+l2,(l1,l2)
    op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.warmup_cosine_decay_schedule(0,lr,max(1,min(200,steps//10)),steps,lr*.03)))
    @jax.jit
    def up(P,s,b): (l,a),g=jax.value_and_grad(loss,has_aux=True)(P,b); u,s=op.update(g,s,P); return optax.apply_updates(P,u),s,a
    return op,up
# ---- L
def sums(d,idx):
    A=d["A"][idx]; own=np.nonzero(A>=0)[0]; e=A[A>=0]; q=d["pf"][e].astype(np.float32); st=np.searchsorted(own,np.arange(len(idx))); return np.concatenate([np.add.reduceat(q,st,0)/np.bincount(own,minlength=len(idx))[:,None],np.maximum.reduceat(q,st,0),d["glob"][idx]],1).astype(np.float32)
def pairfacts(d,a,b,F=None):
    """270 exact facts of pairs of middles"""
    if F is None: u,i=np.unique(np.concatenate([a,b]),return_inverse=True); f=sums(d,u); x,y=f[i[:len(a)]],f[i[len(a):]]
    else: x,y=F[a],F[b]
    p,q=d["A"][a]>=0,d["A"][b]>=0; s=(p&q).sum(1); m=np.minimum(p.sum(1),q.sum(1)); sh=np.stack([s/64,s/np.maximum(m,1),m/64],1).astype(np.float32); return np.concatenate([abs(x-y),x*y,sh,sh*sh],1)
if __name__=="__main__":
    folder,n,what,EP,out=sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4]),sys.argv[5]; warm=sys.argv[6] if len(sys.argv)>6 else None; F=[f"{folder}/train{i}.npz" for i in range(n)]; F=[f for f in F if os.path.exists(f)]; os.makedirs(out,exist_ok=True); T=time.process_time; t0=T()
    if what=="L":
        import jax,jax.numpy as jnp,optax; r=np.random.default_rng(11); X=[];Y=[]
        for f in F:
            d=load(f); p=d["pairs"].astype(int); y=d["y"]
            if not len(p): continue
            s=(y[p[:,0]]>0)&(y[p[:,0]]==y[p[:,1]]); k=np.concatenate([r.permutation(np.nonzero(s)[0])[:48],r.permutation(np.nonzero(~s)[0])[:48]]); X.append(pairfacts(d,p[k,0],p[k,1])); Y.append(s[k])
        X,Y=np.concatenate(X),np.concatenate(Y).astype(np.float32); mu,sd=X.mean(0),X.std(0)+1e-3; X=(X-mu)/sd; va=r.random(len(Y))<.1; best=None; auc=lambda s,y:(lambda q:(q[y>0].sum()-y.sum()*(y.sum()+1)/2)/(y.sum()*(len(y)-y.sum())))(np.argsort(np.argsort(s))+1.)
        for lam in(1e-5,1e-3,1e-2):
            op=optax.adam(3e-3); P=(jnp.zeros(X.shape[1]),jnp.zeros(())); S=op.init(P)
            @jax.jit
            def up(P,S,x,y): g=jax.grad(lambda P:jax.nn.softplus(-(2*y-1)*(x@P[0]+P[1])).mean()+lam*(P[0]**2).sum())(P); u,S=op.update(g,S,P); return optax.apply_updates(P,u),S
            for e in range(12):
                q=r.permutation(np.nonzero(~va)[0])
                for i in range(0,len(q)-512,512): P,S=up(P,S,X[q[i:i+512]],Y[q[i:i+512]])
            a=auc(X[va]@np.asarray(P[0]),Y[va]); print("L penalty",lam,"own check, pairs AUC",round(float(a),3),flush=True); best=max(best or (0,),(a,lam,np.asarray(P[0]),float(P[1])),key=lambda z:z[0])
        pickle.dump(dict(w=best[2],b=best[3],mu=mu,sd=sd,cpu=T()-t0),open(f"{out}/groups_L.pkl","wb")); print("L pairs",len(Y),"CPU",round(T()-t0)); sys.exit()
    import jax; steps=EP*len(F)
    for seed in map(int,what.split(",")):
        t0=T(); r=np.random.default_rng(100+seed); P=pickle.load(open(f"{warm}/groups_N{seed}.pkl","rb"))["P"] if warm else init(seed); op,up=trainer(steps); S=op.init(P); av=[]; k=0
        for e in range(EP):
            for i in r.permutation(len(F)):
                b=batch(load(F[i]),r); k+=1
                if b is None: continue
                P,S,a=up(P,S,b); av.append([float(x) for x in a])
                if k%400==0: print("N",seed,k,"start, next:",np.round(np.mean(av[-400:],0),3),"CPU",round(T()-t0),flush=True)
        pickle.dump(dict(P=jax.tree.map(np.asarray,P),cpu=T()-t0),open(f"{out}/groups_N{seed}.pkl","wb")); print("N",seed,"weights",sum(x.size for v in P.values() for x in v),"CPU",round(T()-t0),flush=True)
