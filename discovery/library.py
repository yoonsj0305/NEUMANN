"""New operations. Many tables, none of them explained well with the present vocabulary. A network learns one curve that several tables share (each sees it stretched and shifted in its own way), nobody saying which tables or what curve.
The curve becomes an operation (F0, F1, ...) and every table is written again with it. It stays only if it shortens tables it was NOT formed from.
Then it is made exact: the smallest rule of change that runs along it. What was formed is in the vocabulary when the next one is looked for."""
from core import *; import glob
from concept import curve0,curve
import jax,jax.numpy as jnp,optax,functools
from scipy.optimize import least_squares
from scipy.integrate import solve_ivp
def nist(kind="Observed"):
    P=[]
    for f in sorted(glob.glob(os.environ.get("NIST","/home/claude/lmfit/lmfit-py/NIST_STRD")+"/*.dat")):
        t=open(f,errors="ignore").read(); n=f.split("/")[-1][:-4]
        if kind and f"{kind} Data" not in t: continue
        d=t[t.rfind("Data:"):].splitlines(); a=np.array([[float(z) for z in l.split()] for l in d[1:] if len(l.split())>=2]); y=a[:,0]; X=a[:,1:]; y=np.log(y) if n=="Nelson" else y # the reference model for Nelson is for log y
        rss=float(re.search(r"Residual Sum of Squares:\s+(\S+)",t)[1]); npar=len(re.findall(r"^\s+b\d+ =",t,re.M)); P.append(dict(name=n,X=X,Y=y,rss=rss,npar=npar))
    return P
import csv
def R_(f): return list(csv.DictReader(open(os.environ.get("RDATA","/home/claude/vincentarelbundock/Rdatasets/csv")+f"/{f}.csv")))
def measured():
    """tables that were measured, from many fields. NIST (one of each set of repeats) and the laboratory tables that come with R"""
    P=[q for q in nist() if q["name"] not in("Misra1b","Misra1c","Misra1d","Chwirut2")]
    def t(name,f,xs,y,sel=lambda r:True,mean=False):
        r=[r for r in R_(f) if sel(r)]; X=np.array([[float(a[x]) for x in xs] for a in r]); Y=np.array([float(a[y]) for a in r])
        if mean: u=np.unique(X[:,0]); Y=np.array([Y[X[:,0]==a].mean() for a in u]); X=u[:,None]
        P.append(dict(name=name,X=X,Y=Y,rss=None,npar=None))
    D="datasets/"; [t("Puromycin "+s,D+"Puromycin",["conc"],"rate",lambda r,s=s:r["state"]==s) for s in("treated","untreated")]; [t(f"theophylline {s}",D+"Theoph",["Time"],"conc",lambda r,s=s:r["Subject"]==s) for s in("1","5","10")]; [t(f"indomethacin {s}",D+"Indometh",["time"],"conc",lambda r,s=s:r["Subject"]==s) for s in("1","3","5")]
    t("oxygen demand",D+"BOD",["Time"],"demand"); [t(f"DNase assay {s}",D+"DNase",["conc"],"density",lambda r,s=s:r["Run"]==s) for s in("1","6")]; t("pine height",D+"Loblolly",["age"],"height",mean=True); [t(f"orange tree {s}",D+"Orange",["age"],"circumference",lambda r,s=s:r["Tree"]==s) for s in("2","4")]; t("mercury vapour",D+"pressure",["temperature"],"pressure")
    t("steam pressure","MASS/steam",["Temp"],"Press"); t("weight loss","MASS/wtloss",["Days"],"Weight"); t("boiling point","MASS/forbes",["bp"],"pres"); t("viscometer","MASS/stormer",["Viscosity","Wt"],"Time"); t("ryegrass dose","drc/ryegrass",["conc"],"rootl"); [t(f"cefamandole {s}","nlme/Cefamandole",["Time"],"conc",lambda r,s=s:r["Subject"]==s) for s in("1","4")]; t("wafer current","nlme/Wafer",["voltage"],"current",mean=True); t("soybean 1988F1","nlme/Soybean",["Time"],"weight",lambda r:r["Plot"]=="1988F1")
    return P
import re
def norm(P):
    for q in P: q["sx"]=np.sqrt(np.mean(q["X"]**2,0)); q["sy"]=np.std(q["Y"]); q["Z"]=q["X"]/q["sx"]; q["T"]=q["Y"]/q["sy"]; q["grain"]=max(grain(q["Y"]) if q["name"] not in("Nelson",) else 1e-3,1e-9)**2/12/q["sy"]**2; q["ref"]=q["rss"]/len(q["Y"])/q["sy"]**2 if q["rss"] else None
    return P
def grain(Y):
    """how finely the answers were written down: no law can be asked to be nearer than the last digit"""
    for k in range(-3,9):
        if np.allclose(Y*10.**k,np.round(Y*10.**k),atol=1e-6*max(1,10.**k*1e-6)): return 10.**-k
    return 1e-9
def cost(q,f,e,nops):
    """nats to say the table with the law: what is left over, the numbers, the words"""
    n=len(q["T"]); k=e.split(); c=sum(not(t in "+*/" or t in U1 or t[0] in "xF") for t in k)
    if c>max(2,n/3): return 1e6+c # as many numbers as rows can say anything and be refuted by nothing
    return .5*n*math.log(f+q["grain"])+.5*math.log(n)*c+math.log(nops+5)*len(k)
def write(q,ops,sec,seeds=(),seed=0):
    F,n=search(q["Z"],q["T"],q["Z"],q["T"],ops,sec,seeds=seeds,seed=seed,maxl=26); b=min(F,key=lambda z:cost(q,z["f"],z["e"],len(ops))); return cost(q,b["f"],b["e"],len(ops)),b["f"],b["e"]
# ---- the shared curve
@functools.partial(jax.jit,static_argnames=("steps",))
def share(key,x,y,m,steps):
    """x,y,m: problems x rows (m marks the rows that exist). one curve; every problem has its own stretch, shift and scale of it"""
    k=jax.random.split(key,3); n=x.shape[0]; P=dict(h=curve0(k[0],()),a=jnp.where(jax.random.uniform(k[1],(n,))<.5,1.,-1.),b=jnp.exp(.4*jax.random.normal(k[2],(n,)))*jnp.where(jax.random.uniform(k[2],(n,))<.5,1.,-1.),c=jnp.zeros(n),d=jnp.zeros(n)); P["h"]["a"]=P["h"]["a"]*.4
    opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.cosine_decay_schedule(8e-3,steps,.01))); S=opt.init(P)
    def f(P): u=P["b"][:,None]*x+P["c"][:,None]; return P["a"][:,None]*curve(P["h"],u.reshape(-1)).reshape(u.shape)+P["d"][:,None],u
    def loss(P):
        z,u=f(P); e=(((z-y)**2*m).sum(1)/m.sum(1)); lo=jnp.where(m>0,u,1e9).min(1); hi=jnp.where(m>0,u,-1e9).max(1); gap=jnp.maximum(0,lo.max()-hi.min()+.6*jnp.minimum(hi-lo,1.5).min()) # the problems must lie over one another on the curve, or nothing is shared
        return e.sum()+.02*gap**2+1e-4*(P["c"]**2).sum(),(e,lo.min(),hi.max())
    def step(c,_): P,S=c; g=jax.grad(lambda p:loss(p)[0])(P); u,S=opt.update(g,S,P); return (optax.apply_updates(P,u),S),0.
    (P,S),_=jax.lax.scan(step,(P,S),None,length=steps); return P,loss(P)[1]
def table(h,lo,hi,n=600): g=jnp.linspace(lo,hi,n); y=curve(h,g); d=jax.vmap(jax.grad(lambda u:curve(h,u[None])[0]))(g); return float(lo),float((hi-lo)/(n-1)),np.asarray(y),np.asarray(d)
def install(i,t): # the i-th operation of our own
    lo,h,y,d=t; y,d=arr(y),arr(d)
    while len(TAB)<=i: TAB.append(None)
    TAB[i]=(lo,h,y,d); L.concept_clear(); [L.concept_add(a,b,len(c),p(c),p(e)) for a,b,c,e in TAB]
TAB=[]
# ---- made exact: g carried along and changed by a rule; the smallest rule that runs along the curve
RULES=[("g' = a g",1,lambda q,g:[q[0]*g[0]],1),("g' = a g + b",1,lambda q,g:[q[0]*g[0]+q[1]],2),("g' = a g + b g^2",1,lambda q,g:[q[0]*g[0]+q[1]*g[0]**2],2),("g' = a + b g^2",1,lambda q,g:[q[0]+q[1]*g[0]**2],2),("g'' = a g",2,lambda q,g:[g[1],q[0]*g[0]],1),("g'' = a g' ",2,lambda q,g:[g[1],q[0]*g[1]],1),("g'' = a g + b g'",2,lambda q,g:[g[1],q[0]*g[0]+q[1]*g[1]],2),("g'' = a g + b g' + c",2,lambda q,g:[g[1],q[0]*g[0]+q[1]*g[1]+q[2]],3)]
def exacts(t):
    lo,h,y,d=t; u=np.linspace(lo,lo+h*(len(y)-1),121); yy=np.interp(u,lo+h*np.arange(len(y)),y); s=np.std(y); m=(y.min()+y.max())/2; out=[]; H=u[1]-u[0]
    for name,o,f,k in RULES:
        best=None
        def run(Q): # many settings at once, small steps of sums and products
            q=Q.T; g=q[k:k+o].copy(); R=[g[0].copy()]; F=lambda g:np.array(f(q[:k],np.clip(g,-1e4,1e4)))
            for _ in range(120): a=F(g); b=F(g+H/2*a); c=F(g+H/2*b); e=F(g+H*c); g=np.clip(g+H/6*(a+2*b+2*c+e),-1e4,1e4); R.append(g[0].copy())
            return ((np.array(R)+q[-1]).T-yy)/s
        for a0 in(1.,-1.,.2,-3.):
            for sh in((0.,) if name not in("g' = a g","g'' = a g") else (y.min()-.3*s,y.max()+.3*s,m)): # where nothing is: free, as every use may add its own constant
                q=np.r_[a0,np.zeros(k-1),y[0]-sh,([d[0]] if o==2 else []),sh]; r=run(q[None])[0]; c=r@r; la=1e-2
                for _ in range(60):
                    e=1e-6*(1+np.abs(q)); J=(run(q+np.diag(e))-r)/e[:,None]; A=J@J.T; g=J@r; up=False
                    for _ in range(6):
                        n=q-np.linalg.lstsq(A+la*np.diag(np.diag(A)+1e-12),g,rcond=None)[0]; r2=run(n[None])[0]; c2=r2@r2
                        if c2<c: up=c2<c*(1-1e-5); q,r,c=n,r2,c2; la*=.2; break
                        la*=6
                    if not up: break
                if best is None or c<best[0]: best=(c,q)
        out.append((math.sqrt(best[0]/len(yy)),name,best[1],o,f,k))
    return out
def exact_table(c,t,far=6.):
    """the rule runs on, beyond where the curve was learned"""
    e,name,q,o,f,k=c; lo,h,y,d=t; hi=lo+h*(len(y)-1); W=hi-lo; r=[]
    for a,b in((lo,lo-far*W),(lo,hi+far*W)):
        ev=lambda _,g:abs(g[0])-1e8; ev.terminal=True; s=solve_ivp(lambda _,g:f(q[:k],g),(a,b),q[k:k+o],rtol=1e-10,atol=1e-12,method="LSODA",dense_output=True,events=ev); r.append((s.sol,s.t[-1]))
    A,B=r[0][1],r[1][1]; n=6000; u=np.linspace(A,B,n); g=np.where(u<lo,r[0][0](np.minimum(u,lo)),r[1][0](np.maximum(u,lo))); dg=np.array([f(q[:k],g[:,i])[0] for i in range(n)]); return float(A),float((B-A)/(n-1)),g[0]+q[-1],dg

def holes(q):
    """what a part of the present law has to be, were it something else: the rest is undone from the answers. (x, values) for parts that hang on one variable"""
    t0=tree(q["e"]); Z,T=q["Z"],q["T"]; out=[]
    def val(t): return value(Z,post(t)) if isinstance(t,tuple) else Z[:,int(t[1:])] if isinstance(t,str) else np.full(len(T),t)
    def go(t,z,depth):
        v=sorted({a for a in post(t).split() if a[0]=="x"}); 
        if depth and len(v)==1 and len(post(t).split())>=3 and np.all(np.isfinite(z)) and np.std(z)>1e-9 and np.abs(z-np.median(z)).max()<12*np.std(z): out.append((Z[:,int(v[0][1:])],z))
        if not isinstance(t,tuple) or depth>4: return
        with np.errstate(all="ignore"):
            if t[0]=="+": go(t[1],z-val(t[2]),depth+1); go(t[2],z-val(t[1]),depth+1)
            elif t[0]=="*": go(t[1],z/val(t[2]),depth+1); go(t[2],z/val(t[1]),depth+1)
            elif t[0]=="/": go(t[1],z*val(t[2]),depth+1); go(t[2],val(t[1])/z,depth+1)
            elif t[0]=="inv": go(t[1],1/z,depth+1)
            elif t[0]=="sq": a=val(t[1]); go(t[1],np.sqrt(np.maximum(z,0))*np.sign(a),depth+1) if np.all(z>-1e-3) else None
            elif t[0][0]=="F":
                lo,h,y,d=TAB[int(t[0][1:])]; a=val(t[1]); u=lo+h*np.arange(len(y)); m=(u>=a.min()-.3*np.ptp(a)-.1)&(u<=a.max()+.3*np.ptp(a)+.1); s=np.sign(d[m])
                if m.sum()>5 and np.all(s==s[0]) and s[0]!=0: g=y[m]*s[0]; go(t[1],np.where((z*s[0]>g[0])&(z*s[0]<g[-1]),np.interp(z*s[0],g,u[m]),np.nan),depth+1)
    go(t0,T,0); return out
