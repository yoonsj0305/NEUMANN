"""What was learned from other phenomena, kept as what they have in common rather than as whole laws: single curves with their conditions taken out, how conditions were found to differ, and what held of the curves.
A known curve is tried on the rows of ALL conditions laid over each other, so trying one costs almost nothing. It is worth more the more phenomena it says."""
import json,os; from shared import *
def master(e):
    """the one curve behind a law: what differed between conditions becomes an ordinary number"""
    return " ".join("%.5g"%np.median([float(z) for z in t.strip("{}?").split(",")]) if isn(t) else t for t in e.split())
def nx(e): return 1+max([int(t[1:]) for t in e.split() if t[0]=="x"],default=-1)
class Library:
    def __init__(s,path=None):
        s.path=path; s.curves={}; s.ways={}; s.held={}; s.systems={}
        if path and os.path.exists(path): z=json.load(open(path)); s.curves,s.ways,s.held,s.systems=(z[k] for k in("curves","ways","held","systems"))
    def add(s,e,table,found=True):
        e=master(e); f=s.curves.setdefault(shape(e),dict(e=e,on=[],from_=[]))
        if table not in f["on"]: f["on"].append(table)
        if found and table not in f["from_"]: f["from_"].append(table)
    def learn(s,law,table):
        for e,w in law.readings:
            if e is not None and w>=.03: s.add(e,table)
        s.ways[table]=law.ways; s.held[table]={k:v[0] for k,v in law.held.items() if v[1]>=.9}
    def learn_system(s,m,table):
        import system as Y
        for z in [m.s]+m.alt[:2]:
            f=s.systems.setdefault(Y.shape(z,m.G),dict(s=Y.regroup(z),on=[]))
            if table not in f["on"]: f["on"].append(table)
    def seeds(s): return [f["s"] for f in sorted(s.systems.values(),key=lambda f:-len(f["on"]))]
    def save(s,path=None): json.dump(dict(curves=s.curves,ways=s.ways,held=s.held,systems=s.systems),open(path or s.path,"w"),indent=0)
    def forms(s,K): return sorted([f for f in s.curves.values() if nx(f["e"])<=K],key=lambda f:(-len(f["on"]),len(f["e"].split())))
    def said(s): n=max(2,len(s.curves)); return {k:3+math.log2(n)-math.log2(len(f["on"])) for k,f in s.curves.items() if len(f["on"])>=2} # only what more than one phenomenon has shown is quick to say
def same_curve(A,B,xa,tol=.012):
    """can curve B, made taller, faster, moved or lifted, be curve A (as it was seen on xa)? formulas do not matter, only the curve"""
    from scipy.optimize import least_squares
    x=xa; y=value(x[:,None],np.zeros(len(x),int),1,A); R=np.ptp(y)
    if not np.all(np.isfinite(y)) or R<1e-9: return False
    w=np.ptp(x)
    def r(p):
        q=value((x*np.exp(np.clip(p[0],-8,8))+p[1]*w)[:,None],np.zeros(len(x),int),1,B); q=np.nan_to_num(q,nan=1e3,posinf=1e3,neginf=-1e3); q=np.clip(q,-1e4,1e4); C=np.stack([q,np.ones(len(q))],1); c=np.linalg.lstsq(C.T@C+1e-10*np.eye(2),C.T@y,rcond=None)[0]; return (C@c-y)/R
    for s in((0.,0.),(1.,0.),(-1.,0.),(.3,.2),(.3,-.2),(-2.,.1),(2.,0.)):
        try: z=least_squares(r,s,max_nfev=25)
        except Exception: continue
        if np.sqrt(np.mean(z.fun**2))<tol: return True
    return False
def families(items,log=None):
    """items: (table, curve, range, trust). the fewest curves that can be the trusted curve of every table; the plainest is taken as the name of the family"""
    from conditions import plain
    U=[]; 
    for t,e,xr,w in sorted(items,key=lambda z:plain(z[1])):
        if len([u for u in U if u[0]==t])<4 or w>.2: U.append((t,e,xr,w))
    M=np.zeros((len(U),len(U)),bool)
    for i,(t,e,xr,w) in enumerate(U):
        x=np.linspace(*xr,33)
        for j,(t2,e2,_,_) in enumerate(U): M[i,j]=i==j or (plain(e2)<=plain(e)+6 and same_curve(e,e2,x))
    return U,M
def starts(e,rng,n):
    o=[e]
    for i in range(n): m=.5+.5*(i%2); o.append(" ".join("%.5g"%(float(t)*math.exp(m*rng.normal()) if float(t) else .3*m*rng.normal()) if isn(t) else t for t in e.split()))
    return o
def recall(lib,x,v,a,rng,sec,n=14,its=25):
    """x: laid-over columns, v: laid-over y, a: weight -> known curves that say it, best first (error on rows left out, curve with its numbers settled)"""
    t0=time.process_time(); m=len(v); h=np.zeros(m,bool); h[rng.permutation(m)[:max(3,m//4)]]=True; h2=np.zeros(m,bool); h2[np.argsort(x[:,0])[-max(2,m//10):]]=True; z=np.zeros(m,int); R=[]
    for f in lib.forms(x.shape[1]):
        if time.process_time()-t0>sec: break
        b=(1e30,None)
        for e in starts(f["e"],rng,n):
            r=fit(x[~h],v[~h],z[~h],1,e,its,a[~h])
            if r[0]<b[0]: b=r
        if b[1] is None: continue
        q=value(x[h],z[h],1,b[1]); er=np.mean(np.minimum(np.nan_to_num(((q-v[h])*a[h])**2,nan=1e3),1e3)); R.append((float(er+.3*b[0]),b[1],f))
    R.sort(key=lambda r:r[0]); return R
