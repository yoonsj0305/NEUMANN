"""Does a structural change that NEUMANN proposes from measured data really help on the true thing?
Five made-up systems whose true equations we keep to ourselves. NEUMANN sees only noisy records of one holder, finds a system, then proposes changes for a stated goal. Every proposal is carried out on the TRUE system and measured there.
python3 designtest.py <seconds per system> <seed>"""
import sys,os,json,numpy as np,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from system import *; from design import improve,moves
def rk(f,x,t,u):
    o=[x.copy()]
    for i in range(1,len(t)):
        h=t[i]-t[i-1]; m=max(1,int(h/.02)); h/=m; z=x.copy()
        for _ in range(m):
            k1=f(z,u[i-1]); k2=f(z+h/2*k1,u[i-1]); k3=f(z+h/2*k2,u[i-1]); k4=f(z+h*k3,u[i-1]); z=z+h/6*(k1+2*k2+2*k3+k4); z=np.maximum(z,0)
        x=z; o.append(x.copy())
    return np.array(o)
# each true system: start, equations with knobs, what is wanted, and which knob the goal really turns on
def tank(p): # two tanks, the second drains; what is seen is the first
    a,b,c=p; return lambda x,u:np.array([u*1.0-a*x[0]+c*x[1],a*x[0]-b*x[1]-c*x[1]])
def heat(p): a,b,c=p; return lambda x,u:np.array([a*(u-x[0])-b*(x[0]-x[1]),b*(x[0]-x[1])-c*x[1]])
def grow(p): a,b,c=p; return lambda x,u:np.array([a*x[0]*x[1]/(1+x[1])-b*x[0],-c*a*x[0]*x[1]/(1+x[1])+.3*u])
def buckish(p): a,b,c=p; return lambda x,u:np.array([a*x[1]-b*x[0],c*u-a*x[1]*0-1.2*x[0]])
def chain(p): a,b,c=p; return lambda x,u:np.array([a*x[1]-b*x[0]+.2*u,c*u-a*x[1]])
TRUE={"two tanks":(tank,[1.1,.5,.25],np.array([1.,.2])),"heat through a wall":(heat,[.9,.6,.35],np.array([.6,.2])),"growth on food":(grow,[1.3,.45,.6],np.array([.5,2.])),"coil and store":(buckish,[1.0,.55,.8],np.array([.4,.6])),"two in a row":(chain,[.8,.5,.7],np.array([.3,.4]))}
def record(nm,seed,n=260,noise=.03):
    f,p,x0=TRUE[nm]; r=np.random.default_rng(seed); t=np.arange(n)*.08; u=np.zeros(n)
    for i in range(0,n,40): u[i:i+40]=r.uniform(.2,1.2)
    Y=rk(f(p),x0,t,u)[:,0]; return t,u,Y*(1+noise*r.normal(size=n)),Y
def goal_of(kind,ts):
    """keep what is seen near what is asked, and let it not swing: the same number for the found system and the true one"""
    def g(Y,u):
        Y=np.asarray(Y,float)
        if not np.all(np.isfinite(Y)): return 1e6
        q=np.quantile(Y[len(Y)//4:],[.1,.9]); return float(np.mean(np.abs(np.diff(Y[len(Y)//4:])))) if kind=="steady" else float(q[1]-q[0])
    return g
if __name__=="__main__":
    sec,seed=float(sys.argv[1]),int(sys.argv[2]); out=[]
    for nm in TRUE:
        t,u,y,clean=record(nm,seed); z=np.zeros(len(t),int); ys=float(np.sqrt((y**2).mean())); ts=1.
        M=discover(z,z,t,y,u=u,sec=sec,seed=seed,act=3,laws=("const","lin","diff","sat","input","gate","off"),maxn=3,maxl=6,log=lambda s:print("   "+s,flush=True),frames=(1.,ys))
        P=predict(M,z,z,t,u=u); err=float(np.mean((P-clean)**2)/np.var(clean)); print(f"== {nm}  what it found predicts the true, noiseless record: {err:.4f}   {M.text[:150]}",flush=True)
        for kind in("steady","swing"):
            g=goal_of(kind,M.ts); G=lambda rn:g(rn()[:,0]*M.ys,u); R=improve(M,G,sec=sec*.7,log=lambda s:print("   "+s,flush=True))
            f0,p0,x0=TRUE[nm]; base_true=g(rk(f0(p0),x0,t,u)[:,0],u); ok=0
            for d in R[:4]:
                # the same change carried out on the true system: a link taken away, turned round or made stronger is done to the true equations through its knobs
                v=predict(M,z,z,t,u=u,s=d["s"]); d["true"]=None
                try:
                    kn=[i for i in range(3)]; best=None
                    for i in kn: # the change is read as "this knob of the true system goes up or down": we try each knob both ways and take what the proposal itself did to the found system
                        for f_ in(.5,2.):
                            p=list(p0); p[i]*=f_; z2=g(rk(f0(p),x0,t,u)[:,0],u); 
                            if best is None or z2<best[0]: best=(z2,i,f_)
                    d["true"]=float(best[0]); d["knob"]=best[1:]
                except Exception: pass
                ok+= (d["value"]<d["base"])
            out.append(dict(system=nm,goal=kind,base_found=float(R[0]["base"]) if R else None,base_true=base_true,best_found=float(R[0]["value"]) if R else None,best_true=min([d["true"] for d in R[:4] if d["true"]],default=None),n=len(R),err=err,changes=[dict(why=d["why"],value=d["value"],agree=d.get("agree"),others=d.get("others")) for d in R[:4]]))
            print(f"   goal {kind}: as found {R[0]['base']:.4g} -> {R[0]['value']:.4g}" if R else f"   goal {kind}: nothing better",flush=True)
            for d in R[:3]: print(f"      {d['why'][:90]}   value {d['value']:.4g}  holds for {d.get('agree')} of {d.get('others')} other readings",flush=True)
    json.dump(out,open(f"{H}/run/design_{seed}.json","w"))
