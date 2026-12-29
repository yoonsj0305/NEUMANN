"""Does a change that NEUMANN proposes from what it measured help on the true thing?
Five systems whose true equations are kept from it. It sees noisy records of one holder and the input, finds a system, and builds a change of structure on what it found. The very same parts are then attached to the TRUE system and measured there.
python3 designtest.py <seconds to understand> <seconds to design> <seed> [systems]
blind: the same design made on a picture without hidden holders. oracle: the design made on the true equations."""
import sys,os,json,numpy as np,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from system import *; import design as DS
def tank(x,u,a=1.1,b=.5,c=.25): return np.array([u*1.0-a*x[0]+c*x[1],a*x[0]-b*x[1]-c*x[1]])
def heat(x,u,a=.9,b=.6,c=.35): return np.array([a*(u-x[0])-b*(x[0]-x[1]),b*(x[0]-x[1])-c*x[1]])
def grow(x,u,a=1.3,b=.45,c=.6): g=a*x[0]*x[1]/(1+np.abs(x[1])); return np.array([g-b*x[0],-c*g+.3*u])
def coil(x,u,a=1.,b=.55,c=.8): return np.array([a*x[1]-b*x[0],c*u-1.2*x[0]])
def chain(x,u,a=.8,b=.5,c=.7): return np.array([a*x[1]-b*x[0]+.2*u,c*u-a*x[1]])
# four more, written after system.py and design.py were fixed
def motor(x,u,k=1.4,f=.5,R=1.2,L=.6,q=.8): return np.array([k*x[1]-f*x[0],(u-R*x[1]-q*x[0])/L])
def gene(x,u,k=.9,d=.6,a=1.6,m=.8): return np.array([k*x[1]-d*x[0],a*u/(1+x[0]**2)-m*x[1]])
def row(x,u,a=.9,b=.7,c=.6): return np.array([b*x[1]-c*x[0],a*x[2]-b*x[1],u-a*x[2]])
def oven(x,u,a=1.1,b=.5,c=.3,e=.35): return np.array([a*u-b*(x[0]-x[1])-e*np.abs(x[0])**3*x[0],b*(x[0]-x[1])-c*x[1]])
NEW={"motor with load":(motor,[.3,.3]),"gene that holds itself back":(gene,[.4,.3]),"three in a row":(row,[.3,.3,.3]),"oven that glows":(oven,[.5,.2])}
LW=("const","lin","diff","sat","prod","input","gate")
TRUE={"two tanks":(tank,[1.,.2]),"heat through a wall":(heat,[.6,.2]),"growth on food":(grow,[.5,2.]),"coil and store":(coil,[.4,.6]),"two in a row":(chain,[.3,.4])}
TRUE.update(NEW)
def true_plant(nm): f,x0=TRUE[nm]; return (lambda x,e:f(x,e)),np.array(x0),np.array([True]*len(x0) if nm not in("coil and store","motor with load") else [False]*2),list(TRUE).index(nm)
def inputs(seed,n=260,k=16):
    """things that could be done: steps of different lengths and heights"""
    r=np.random.default_rng(5000+seed); o=[]
    for j in range(k):
        L=int([8,16,40,80,130][j%5]); a=r.uniform(0,.8); b=a+r.uniform(.2,1.2); u=np.zeros(n)
        for i in range(0,n,L): u[i:i+L]=r.uniform(a,b)
        o.append(np.minimum(u,1.6))
    return o
def record(nm,seed,n=260,noise=.03,u=None):
    r=np.random.default_rng(seed); W=DS.World(T=n*.08,h=.08); W.u=np.zeros(n) if u is None else u
    if u is None:
        for i in range(0,n,40): W.u[i:i+40]=r.uniform(.2,1.2)
    Y=DS.simulate(true_plant(nm),[DS.BASE],W,1.,False)[0][:,0]; return W.t,W.u,Y*(1+noise*r.normal(size=n)),Y
if __name__=="__main__":
    su,sd,seed=float(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); T=sys.argv[4].replace("_"," ").split(",") if len(sys.argv)>4 else list(TRUE)
    for nm in T:
        F=f"{H}/run/design_{nm.replace(' ','-')}_{seed}.json"
        if os.path.exists(F): continue
        t,u,y,clean=record(nm,seed); z=np.zeros(len(t),int); ys=float(np.sqrt((y**2).mean())); P=true_plant(nm); W=DS.World(seed=100+seed); W2=DS.World(seed=900+seed); star=DS.level(P,W); o=dict(system=nm,seed=seed)
        def see(maxn): return discover(z,z,t,y,u=u,sec=su,seed=seed,act=1,laws=LW,maxn=maxn,maxl=6,log=lambda s:None,frames=(1.,ys))
        def on_true(c): e,q=DS.score(P,[c],W2,star); return float(e[0]),float(q[0]) # disturbances it has not met in the design
        o["asis"]=on_true(DS.BASE); print(f"== {nm}: as it is {o['asis'][0]:.3f}",flush=True); models={}
        for who,maxn in(("found",3),("blind",1)):
            M=see(maxn); w=DS.World(T=len(t)*.08); w.u=u; pl=[]
            for s in [M.s]+M.alt[:4]:
                try: pl.append((DS.plant_of(s),star/M.ys,1.,1.)); 
                except Exception: pass
            err=float(np.mean((predict(M,z,z,t,u=u)-clean)**2)/np.var(clean)); o[who+"_model"]=dict(text=M.text,s=M.s,err=err,hidden=M.hidden,others=len(M.alt)); models[who]=pl; models.setdefault("_M",M); print(f"   {who}: true record missed by {err:.4f}, {len(pl)} readings: {M.text[:170]}",flush=True)
        M=models["_M"]; opt=inputs(seed); j,dis=ask(M,t,opt,.03*ys); jr=int(np.random.default_rng(seed).integers(len(opt))); o["ask"]=dict(chosen=j,random=jr,disagreement=dis)
        for who,i in(("asked",j),("random",jr)): # one more record of the true system, chosen or not
            _,u2,y2,_=record(nm,seed+77,u=opt[i]); r2=np.r_[z,z+1]; g2=np.zeros(len(r2),int); M2=discover(r2,g2,np.r_[t,t],np.r_[y,y2],u=np.r_[u,u2],sec=su,seed=seed,act=1,laws=LW,maxn=3,maxl=6,log=lambda s:None,frames=(1.,ys),seeds=[M.s]+M.alt); pl=[(DS.plant_of(s),star/M2.ys,1.,1.) for s in [M2.s]+M2.alt[:4]]; models[who]=pl
            _,ut,_,ct=record(nm,seed+555); e=float(np.mean((predict(M2,z,z,t,u=ut)-ct)**2)/np.var(ct)); e0=float(np.mean((predict(M,z,z,t,u=ut)-ct)**2)/np.var(ct)); o[who+"_model"]=dict(text=M2.text,s=M2.s,new=e,new_before=e0,others=len(M2.alt)); print(f"   {who} (disagreement {dis[i]:.2f}): a new true record missed by {e:.5f} (before {e0:.5f}), {len(pl)} readings: {M2.text[:120]}",flush=True)
        for who,pl in(("found",models["found"]),("asked",models["asked"]),("random",models["random"]),("blind",models["blind"]),("oracle",[(P,star,1.,1.)])):
            for st in((False,True) if who in("found","oracle") else (True,)):
                b,arc,n=DS.improve(pl,W,sd,st,seed=seed); e=on_true(b[3]); k=who+("_structure" if st else "_tuning"); o[k]=dict(expected=b[1],true=e[0],used=e[1],what=b[3].text(),links=len(b[3].l),n=n); print(f"   {k:18s} expected {b[1]:.3f}  on the true system {e[0]:.3f} (used {e[1]:.2f})  {b[3].text()}",flush=True)
        json.dump(o,open(F,"w"))
