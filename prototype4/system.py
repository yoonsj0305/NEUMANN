"""Systems with parts that were not measured. What is seen over time -> holders (seen or hidden), links between them, which numbers belong to the thing and which to the single record.
The state of a system and the moves on it are the same ones design.py uses to change a system."""
import ctypes as ct,numpy as np,os,time,math,re; H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/systems.so"); D=ct.c_double; DP=ct.POINTER(D); IP=ct.POINTER(ct.c_int); I=ct.c_int; S_=ct.c_char_p
L.sys_search.restype=ct.c_long; L.sys_search.argtypes=[I,IP,IP,DP,DP,DP,DP,DP,I,S_,D,I,I,I,I,I,I,S_,I]; L.sys_fit.restype=D; L.sys_fit.argtypes=[I,IP,IP,DP,DP,DP,DP,DP,I,S_,I,I,DP,DP,S_,I]; L.sys_run.argtypes=[I,IP,IP,DP,DP,DP,I,S_,DP,I]; L.sys_shape.argtypes=[S_,I,S_,I]
f_=lambda a:np.ascontiguousarray(a,dtype=np.float64); i_=lambda a:np.ascontiguousarray(a,dtype=np.int32); p=lambda a:None if a is None else a.ctypes.data_as(DP); q=lambda a:a.ctypes.data_as(IP); LAWS=["const","lin","diff","root","sat","prod","input","gate","power","off"]
def mask(names): return sum(1<<LAWS.index(n) for n in names)
class Rec:
    """records r (0,1,2..) in conditions g; t, y, weight w (0 = hidden), input u, amount given at the start"""
    def __init__(s,r,g,t,y,w=None,u=None,dose=None): s.r,s.g,s.t,s.y=i_(r),i_(g),f_(t),f_(y); s.w=f_(np.ones(len(s.y)) if w is None else w); s.u=None if u is None else f_(u); s.dose=None if dose is None else f_(dose); s.G=int(s.g.max())+1
    def hide(s,h): return Rec(s.r,s.g,s.t,s.y,s.w*(~h),s.u,s.dose)
    def part(s,m): # some records only, conditions renumbered
        g=np.unique(s.g[m]); c=np.searchsorted(g,s.g[m]); r=np.unique(s.r[m]); return Rec(np.searchsorted(r,s.r[m]),c,s.t[m],s.y[m],s.w[m],None if s.u is None else s.u[m],None if s.dose is None else s.dose[m])
def search(d,sec,seeds=(),maxn=3,maxl=6,km=3,act=False,laws=("const","lin","diff","root","sat","input","gate"),seed=0):
    b=ct.create_string_buffer(1<<22); n=L.sys_search(len(d.y),q(d.r),q(d.g),p(d.t),p(d.y),p(d.w),p(d.u),p(d.dose),d.G,"\n".join(seeds).encode(),sec,maxn,maxl,km,int(act),mask(laws),seed,b,1<<22); o=[]
    for l in b.value.decode().splitlines(): a=l.split("\t"); o.append(dict(f=float(a[0]),c=float(a[1]),k=a[2],s=a[3]))
    return o,n
def fit(d,s,its=60,mu=None,pr=None): b=ct.create_string_buffer(1<<18); mu=None if mu is None else f_(mu); pr=None if pr is None else f_(pr); f=L.sys_fit(len(d.y),q(d.r),q(d.g),p(d.t),p(d.y),p(d.w),p(d.u),p(d.dose),d.G,s.encode(),its,0 if mu is None else len(mu),p(mu),p(pr),b,1<<18); return f,b.value.decode()
def run(d,s,sub=0): n=int(s.split()[0]); o=np.zeros((len(d.y),n)); ok=L.sys_run(len(d.y),q(d.r),q(d.g),p(d.t),p(d.u),p(d.dose),d.G,s.encode(),p(o),sub); return o if ok else np.full((len(d.y),n),np.nan)
def shape(s,G=1): b=ct.create_string_buffer(1<<12); L.sys_shape(s.encode(),G,b,1<<12); return b.value.decode()
def varying(s): return np.array([[float(z) for z in m.split(",")] for m in re.findall(r"\{([^}]*)\}",s)])
def with_(s,V): V=iter(V); return re.sub(r"\{[^}]*\}",lambda m:"{"+",".join(f"{z:.8g}" for z in next(V))+"}",s)
def regroup(s): return re.sub(r"\{([^}]*)\}",lambda m:"?%.7g"%np.mean([float(z) for z in m.group(1).split(",")]),s)
def settle(d,s,its=40,rounds=2):
    n=int((d.w>0).sum()); f,s=fit(d,s,its); V=varying(s); k=len(V); npar=len(re.findall(r"-?[\d.]+(?:e-?\d+)?",re.sub(r"\{[^}]*\}","",s.split("|",1)[-1])))
    if not k or f>1e29: return s,None,None,f*n/max(1,n-4)
    mu=pr=None
    for r in range(rounds):
        P=k*d.G*(1 if r==0 else .6)+3; s2=f*n/max(n-P,.25*n); mu=np.median(V,1); dv=np.abs(V-mu[:,None]); tau=np.clip(np.minimum(V.std(1),1.4826*np.median(dv,1)*(1 if d.G>5 else 2)+.02),.01,1.5); V=np.clip(V,(mu-4*tau)[:,None],(mu+4*tau)[:,None]); mu=V.mean(1); tau=np.maximum(V.std(1),.01); pr=s2/tau**2; g,s_=fit(d,with_(s,V),its,mu,pr)
        if g>1e29: break
        s=s_; V=varying(s); r_=(run(d,s)[:,0]-d.y)[d.w>0]; f=float(np.mean(r_**2))
    return s,mu,pr,s2
def newcond(d,s,mu,pr,its=60):
    """records never met: what belongs to the thing is kept, what belongs to the record is settled from its few rows"""
    if mu is None: return s
    M=[];Q=[];k=[0]
    def f(m):
        a=m.group(0)
        if a[0]=="{": M.append(mu[k[0]]); Q.append(pr[k[0]]); k[0]+=1
        else: M.append(float(a)); Q.append(1e7)
        return "?%.8g"%M[-1]
    P=s.split(" | "); h=re.sub(r"(?<=[=:])(\{[^}]*\}|-?[\d.]+(?:e-?\d+)?)",f,P[0]); o=[h]
    for l in P[1:]: a=l.split(" ",4); o.append(" ".join(a[:4]+[re.sub(r"\{[^}]*\}|-?[\d.]+(?:e-?\d+)?",f,a[4])]))
    return fit(d,regroup(" | ".join(o)),its,M,Q)[1]
def say(s,names=None,ts=1.,scale=None):
    """names[0] is what was seen; hidden holders are H1, H2. rates per unit of time"""
    P=s.split(" | "); h=P[0].replace(" floor","_").split(); n=int(h[0]); fl=[a[-1]=="_" for a in h]; h=[a.rstrip("_") for a in h]; names=names or ["seen"]+[f"H{i}" for i in range(1,n)]; val=lambda a:(lambda v:f"{np.exp(v)/ts:.3g}")(float(a)) if a[0] not in "{?" else "kᵢ≈%.3g"%(np.exp(np.mean([float(z) for z in a.strip("{}?").split(",")]))/ts); o=[]
    for i in range(n): a=h[1+i]; o.append(f"{names[i]} starts "+("empty" if a=="0" else "with what is given" if a[0]=="D" else "with something"+(" (differs)" if "{" in a else ""))+(", cannot fall below nothing" if fl[1+i] else ""))
    for l in P[1:]:
        a=l.split(); A=int(a[0]);B=int(a[2]); w={"lin":"in proportion","diff":"by the difference","root":"as the square root","sat":"up to a limit","const":"steadily","input":"as the input","off":"as the input is held back","gate":"in proportion, times the input","prod":"by both","power":"as a power"}[a[3]]; ar={"->":"→","+>":"raises","-|":"lowers"}[a[1]]; o.append(f"{names[A] if A>=0 else 'outside'} {ar} {names[B] if B>=0 else 'outside'} {w} ({val(a[4])})")
    return "; ".join(o)
def drops(s):
    """the same system with a link less, or a number made common or free"""
    P=s.split(" | "); C=[" | ".join(P[:i]+P[i+1:]) for i in range(1,len(P)) if len(P)>2]; T=re.findall(r"\{[^}]*\}",s)
    C+=[" | ".join([P[0].replace(" floor","",1)]+P[1:])] if " floor" in P[0] else []
    for t in T: C.append(s.replace(t,"%.7g"%np.mean([float(z) for z in t[1:-1].split(",")]),1))
    return C
def thin(d,k):
    m=np.arange(len(d.y))//k; r=np.maximum.reduceat; a=np.flatnonzero(np.r_[True,(m[1:]!=m[:-1])|(d.r[1:]!=d.r[:-1])]); w=np.add.reduceat(d.w,a); y=np.add.reduceat(d.w*d.y,a)/np.maximum(w,1e-9); u=None if d.u is None else np.add.reduceat(d.u,a)/np.diff(np.r_[a,len(d.y)]); tm=np.add.reduceat(d.t,a)/np.diff(np.r_[a,len(d.y)]); return Rec(d.r[a],d.g[a],tm,y,(w>0)*1.,u,None if d.dose is None else d.dose[a])
def smooth(t,y,w,h):
    """value and slope at every row from a small parabola around it, with rows that do not belong given little weight"""
    n=len(t); v=np.zeros(n); s=np.zeros(n)
    for i in range(n):
        a,b=np.searchsorted(t,[t[i]-h,t[i]+h]); x=t[a:b]-t[i]; k=(1-(x/h/1.001)**2)*w[a:b]; A=np.stack([np.ones(len(x)),x,x*x],1); r=np.ones(len(x))
        for _ in range(2): q=k*r; B=(A.T*q)@A+1e-9*np.eye(3); c=np.linalg.solve(B,(A.T*q)@y[a:b]); e=y[a:b]-A@c; m=np.median(np.abs(e))+1e-6; r=1/(1+(e/(3*m))**2)
        v[i],s[i]=c[0],c[1]
    return v,s
def reveal(d,floor=True,log=None,laws=("off",)):
    """one holder is hidden: if it feeds what is seen, then what is seen, undone, shows it. z = y' + c y for each possible loss c; then z' is read as links from what is known"""
    o=[]
    for a in np.unique(d.r)[:3]:
        i=np.flatnonzero(d.r==a); t,y,w=d.t[i],d.y[i],d.w[i]; u=None if d.u is None else d.u[i]
        if len(i)<60: return []
        for f in(.012,.025,.05):
            h=max(f*(t[-1]-t[0]),6*np.median(np.diff(t))); v,s=smooth(t,y,w,h)
            for c in(0.,.02,.05,.1,.2,.5,1.,2.):
                z=s+c*v; zs,zd=smooth(t,z,np.ones(len(t)),h); C=[("const",np.ones(len(t))),("y",v),("z",zs)]+([("off",1-smooth(t,u,w,h)[0])] if u is not None and "off" in laws else [("input",smooth(t,u,w,h)[0])] if u is not None and "input" in laws else []); live=np.ones(len(t),bool)
                if floor: live=zs>np.quantile(zs,.02)+.1*(np.quantile(zs,.98)-np.quantile(zs,.02))
                for m in({False} if os.environ.get("NOFLOOR") else {True,floor}):
                    q=live if m else np.ones(len(t),bool); K=list(range(len(C)))
                    while len(K)>=2:
                        A=np.stack([C[k][1][q] for k in K],1); b,*_=np.linalg.lstsq(A,zd[q],rcond=None); e=zd[q]-A@b; r2=e.var()/zd[q].var(); P=[f"2 ={math.log(max(v[0],1e-3)):.5g} ={math.log(max(zs[0]-(np.quantile(zs,.02) if m else 0),1e-3)):.5g}"+(" floor" if m else ""),"1 +> 0 lin 0"]+([f"0 -> -1 lin {math.log(c):.4g}"] if c else [])
                        for k,x in zip(K,b):
                            g=f"{math.log(abs(x)+1e-9):.4g}"; nm=C[k][0]; P.append((f"-1 {'+>' if x>0 else '-|'} 1 {nm} {g}") if nm in("const","off","input") else f"0 {'+>' if x>0 else '-|'} 1 lin {g}" if nm=="y" else f"1 -> -1 lin {g}" if x<0 else "")
                        if all(P): o.append((r2*len(K)**.2," | ".join(P)))
                        imp=[abs(x)*A[:,j].std()+ (abs(x)*abs(A[:,j].mean()) if C[K[j]][0]=="const" else 0) for j,x in enumerate(b)]; K.pop(int(np.argmin(imp)))
    o.sort(key=lambda z:z[0]); R=[]; seen=set()
    for r,s in o: # each picture is made to run and fitted for a moment; the best of every form go on
        k=shape(s,d.G)
        if k in seen and sum(k==shape(x[1],d.G) for x in R)>=4: continue
        seen.add(k); f,e=fit(d,s,6); R.append((f,e))
        if len(R)>=60: break
    R=sorted([z for z in R if z[0]<1e29],key=lambda z:z[0]); R=sorted([fit(d,e,25) for _,e in R[:16]],key=lambda z:z[0]); 
    if log and R: log(f"  what is seen, undone, shows a hidden holder: {len(o)} readings, best {R[0][0]/np.var(d.y[d.w>0]):.4f} of the spread")
    return [e for _,e in R[:8]]
class Model:
    def __init__(self,**k): self.__dict__.update(k)
def discover(r,g,t,y,u=None,dose=None,sec=60.,seed=0,log=print,seeds=(),act=False,laws=("const","lin","diff","root","sat"),maxn=3,maxl=6,km=2,rounds=3,names=None,weight=None,pos=True,frames=None,block=1,coarse=1):
    """-> Model. every record begins at its first row"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); t=f_(t); y=f_(y); ts,ys=frames or (float(np.median([t[r==k].max()-t[r==k].min() for k in np.unique(r)]))/4,float(np.sqrt(np.mean(y**2)))); d=Rec(r,g,t/ts,y/ys,weight,u,None if dose is None else dose); rng=np.random.default_rng(seed); seen_=np.flatnonzero(d.w>0); vv=float(np.var(d.y[seen_])); F=[]; k=4; fo=np.full(len(d.y),-1); blk=np.arange(len(d.y))//block
    for a in np.unique(d.r): i=np.flatnonzero((d.r==a)&(d.w>0)); b=np.unique(blk[i]); m=dict(zip(b,(rng.permutation(len(b))+rng.integers(k))%k)); fo[i]=[m[z] for z in blk[i]]
    F=[fo==a for a in range(k)]; end=np.zeros(len(d.y),bool)
    for a in np.unique(d.r): i=np.flatnonzero((d.r==a)&(d.w>0)); end[i[-max(1,int(.2*len(i))):]]=True
    F.append(end); e2=np.zeros(len(d.y),bool)
    for a in np.unique(d.r): i=np.flatnonzero((d.r==a)&(d.w>0)); e2[i[-int(.4*len(i)):]]=len(i)>5
    F+=[e2] if e2.any() else []; pool={}; tried=0; S=list(seeds); memo={}
    if maxn>1 and act: S+=reveal(thin(d.hide(F[0]),coarse) if coarse>1 else d.hide(F[0]),act>1,log,laws)
    S0=S
    for z in range(rounds):
        D_=d.hide(F[z%k]); D_=D_ if coarse==1 or z==rounds-1 else thin(D_,coarse) # first the rough picture on few rows, then all of them
        o,n=search(D_,left()*.6/(rounds-z),S,maxn,maxl,km,act,laws,seed*17+z); tried+=n
        for a in o[:16]: pool.setdefault(shape(a["s"],d.G),a["s"])
        S=S0+[regroup(a["s"]) for a in o[:4]]
    top=max(1e-9,float(np.abs(d.y[seen_]).max())); I=[np.flatnonzero(d.r==a) for a in np.unique(d.r)]; E=lambda v,f:np.concatenate([np.r_[v[i],f(v[i])] for i in I]); L_=lambda v:np.full(12,v[-1]); later=Rec(E(d.r,L_),E(d.g,L_),E(d.t,lambda t:t[-1]+(t[-1]-t[0])*np.arange(1,13)/12),np.zeros(len(d.y)+12*len(I)),None,None if d.u is None else E(d.u,L_),None if d.dose is None else E(d.dose,L_))
    def sound(s): q=run(later,s)[:,0]; return bool(np.all(np.isfinite(q)) and np.abs(q).max()<6*top) # left alone for as long again, a real thing does not run away
    def J(s):
        k=shape(s,d.G)
        if k in memo: return memo[k]
        o=[]
        for j,h in enumerate(F):
            a=settle(d.hide(h),s,20)[0]; e=run(d,a)[h,0]-d.y[h]; e=np.where(np.isfinite(e),e,9.); o.append(np.minimum(e*e,4*vv))
            if j==0 and not sound(a): o=[np.full(int(h.sum()),4*vv) for h in F]; break
            if j==0 and memo and o[0].mean()>12*min(m[0].mean() for m in memo.values()): o+=[np.full(int(h.sum()),4*vv) for h in F[1:]]; break
        memo[k]=o; pool.setdefault(k,s); return o
    for s in list(pool.values()):
        if left()<.12*sec and memo: break
        J(s)
    size=lambda s:3*(s.count("|"))+4*int(s.split()[0])+4*s.count("{")+1.5*(s.count("+>")+s.count("-|"))+2*s.count("floor")+s.count("sat")+s.count("D:")*0
    nr=sum(int(h.sum()) for h in F[:k])
    def even():
        """inside and beyond what was seen weigh the same, each in units of the best that any system reached there"""
        M={a:np.concatenate(v) for a,v in memo.items()}; p,q=[min(v[z].mean() for v in M.values())+1e-9*vv for z in(slice(0,nr),slice(nr,None))]; w=len(next(iter(M.values()))); return {a:np.r_[v[:nr]/p*(.5*w/nr),v[nr:]/q*(.5*w/(w-nr))] for a,v in M.items()}
    def pick():
        R=even(); m={a:v.mean() for a,v in R.items()}; b=min(m,key=m.get); ok=[]
        for a in R: z=R[a]-R[b]; nb=max(3,len(z)/block); ok+=[a] if z.mean()<=max(1e-3*m[b],z.std()/math.sqrt(nb)) and m[a]<=1.3*m[b] else []
        return min(ok,key=lambda a:size(pool[a])+.5*len(seen_)/block*math.log(m[a])),b
    s,b=pick()
    for it in range(3):
        for a in {s,b}:
            for z in drops(pool[a]):
                if left()>.05*sec: J(z)
        s2,b=pick()
        if s2==s: break
        s=s2
    e,mu,pr,s2=settle(d,pool[s],80); m0=np.concatenate(memo[s]); alt=[]; R=even()
    for k in sorted(memo,key=lambda k:R[k].mean()):
        z=R[k]-R[s]
        if k!=s and z.mean()<=1.5*z.std()/math.sqrt(max(3,len(z)/block)) and len(alt)<8: alt.append(settle(d,pool[k],40)[0])
    best=np.array([np.min([v[j].mean() for v in memo.values()]) for j in range(len(F))]); M=Model(s=e,mu=mu,pr=pr,s2=s2,ts=ts,ys=ys,G=d.G,hidden=float(m0[:nr].mean()/vv),beyond=float(m0[nr:].mean()/vv),alt=alt,tried=tried,forms=len(memo),shape=s,holds=float(np.mean([memo[s][j].mean()<=1.5*best[j]+1e-9*vv for j in range(len(F))])),rec=d,cpu=time.process_time()-t0,text=say(e,names,ts)); log(f"  {tried} systems tried, {len(memo)} put to the test: hidden part {M.hidden:.4f}, beyond what was seen {M.beyond:.3f}, {len(alt)} others do as well   ({M.cpu:.0f} s)"); return M
def predict(M,r,g,t,u=None,dose=None,s=None): d=Rec(r,g,f_(t)/M.ts,np.zeros(len(t)),None,u,dose); return run(d,s or M.s)[:,0]*M.ys

def ask(M,t,options,noise):
    """which thing to do to the system next: the one about which the readings that did equally well disagree most, against the noise. options: inputs over the times t -> index, disagreement of each"""
    o=[]
    for u in options:
        z=np.zeros(len(t),int); P=[]
        for s in [M.s]+M.alt:
            y=predict(M,z,z,t,u=u,s=s)
            if np.all(np.isfinite(y)): P.append(y)
        o.append(float(np.mean(np.std(np.array(P),0)/noise)) if len(P)>1 else 0.)
    return int(np.argmax(o)),o
