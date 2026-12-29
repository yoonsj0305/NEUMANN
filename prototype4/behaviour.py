"""Many systems of holders and links explain the same record equally well. What they are made of is then not decided by the record - but how they behave may be.
For every reading: its own paces (how fast it settles, whether it swings) around where it was seen, how much of what is seen each pace carries, and what a lasting input finally gives.
What agrees in all readings is held; what does not is left open."""
import numpy as np; from design import plant_of
def paces(s,x,u=0.,c=0,ys=1.):
    """-> list of (time constant, period or 0, share of what is seen) of a reading around the state x"""
    f,x0,fl,_=plant_of(s,c); n=len(x0); J=np.zeros((n,n)); h=1e-5*(1+np.abs(x))
    for j in range(n): a=x.copy();b=x.copy();a[j]+=h[j];b[j]-=h[j]; J[:,j]=(f(a[:,None],u)[:,0]-f(b[:,None],u)[:,0])/(2*h[j])
    l,V=np.linalg.eig(J); o=[]
    try: W=np.linalg.inv(V)
    except np.linalg.LinAlgError: W=np.linalg.pinv(V)
    for i in range(n):
        if l[i].imag<-1e-9: continue
        r=np.abs(V[0,i])*np.abs(W[i]).max()*(2 if l[i].imag>1e-9 else 1); o.append((-1/l[i].real if abs(l[i].real)>1e-9 else np.inf,2*np.pi/l[i].imag if l[i].imag>1e-9 else 0.,float(r)))
    return sorted(o,key=lambda z:-abs(z[0]))
def finally_(s,u,c=0):
    """what is seen in the end if the input is held at u"""
    f,x0,fl,_=plant_of(s,c); x=x0[:,None].astype(float).copy(); t=0.
    from scipy.integrate import solve_ivp
    r=solve_ivp(lambda t,x:np.where(fl&(x<=0),np.maximum(f(x[:,None],u)[:,0],0),f(x[:,None],u)[:,0]),(0,400),x[:,0],method="LSODA",rtol=1e-6,atol=1e-9); return float(r.y[0,-1])
def agree(M,readings,states,us=(),c=0,tol=.15):
    """readings: systems as text; states: where each was (its mean state). -> held, open"""
    P=[paces(s,x,us[len(us)//2] if len(us) else 0.,c) for s,x in zip(readings,states)]; held={}; open_={}; n=[len(p) for p in P]
    k=min(n); A=[]
    for p in P: q=[z for z in p if z[2]>.02 and 0<z[0]<np.inf]; A.append(q)
    m=int(np.median([len(a) for a in A])); 
    S={"settles in":[max((z[0]*M.ts for z in a),default=np.nan) for a in A],"fast part":[min((z[0]*M.ts for z in a),default=np.nan) if len(a)>1 else np.nan for a in A],"swings every":[max((z[1]*M.ts for z in a),default=0.) for a in A]}
    if len(us):
        for u in (min(us),max(us)): S[f"ends at (input {u:.2g})"]=[finally_(s,u,c)*M.ys for s in readings]
    for q,v in S.items():
        v=np.array(v,float); z=v[np.isfinite(v)]
        if len(z)<max(2,.75*len(v)): open_[q]="not in all readings"; continue
        md=float(np.median(z)); ok=np.mean(np.abs(z-md)<=tol*abs(md)+1e-9)*len(z)/len(v)
        if q=="swings every" and np.mean(z==0)>=.9: held["swings"]=("no",float(np.mean(z==0)))
        elif ok>=.9: held[q]=(md,float(ok))
        else: open_[q]=(float(np.quantile(z,.1)),float(np.quantile(z,.9)))
    sh=set(tuple(sorted(l.split()[1]+l.split()[3] for l in s.split(" | ")[1:])) for s in readings); held["different builds that explain it"]=(len(sh),1.); 
    hold=[int(s.split()[0]) for s in readings]; open_["number of holders"]=f"{min(hold)} to {max(hold)} in the readings found; readings alone cannot settle it"
    if len(sh)<2: # agreement counts only between explanations that are built differently
        for q in list(held):
            if q!="different builds that explain it": open_[q]=f"{held[q][0]} (only one build was found, so nothing is confirmed)"; del held[q]
    return held,open_
def of(M,c=0,u=None):
    """the readings of a model from system.py that did equally well"""
    import system as SY; R=[M.s]+M.alt; i=np.flatnonzero(M.rec.g==c); X=[np.mean(SY.run(M.rec,s)[i],0) for s in R]; ok=[k for k,x in enumerate(X) if np.all(np.isfinite(x))]; return agree(M,[R[k] for k in ok],[X[k] for k in ok],() if u is None else np.unique(np.quantile(u,[.1,.5,.9])),c)
