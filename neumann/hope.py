"""What will come of it if I go on thinking? Every time a reading does not tell its record yet, there is a choice: search deeper or leave it. How it stood at that moment, what it cost to go on and whether a law came of it is kept; a small network learns from these, from what succeeded and from what failed, how likely it is that going on will bring a law, and for what price. It decides nothing about truth: only about work. It is believed only if it foretells lessons kept aside better than the mere share of successes does; and asleep everything is searched in full whatever it says."""
import math,numpy as np
AS=8. # a law may cost so many times what laws have cost altogether
def stands(d,chi,white,wide,stuck,fine,n,known,runs,spent):
    l=lambda v:math.log(max(v,1e-3)); return [d/3,l(min(chi,1e4))/3,white,wide/2,stuck,fine/d,d-fine>1,l(n)/5,float(bool(known)),runs/3,spent,l(min(chi,1e4))/3*wide/2,white*wide/2]
def note(store,R,true,tells,most=600):
    """one more life's lessons"""
    L=store.facts.setdefault("ahead",dict(seen=[],of=0))
    for r in R:
        ok=int(bool(true and tells(r)))
        for f,t in r.get("ways",[]): L["seen"].append([[round(float(v),3) for v in f],ok,round(max(r["cpu"]-t,.01),2)])
    del L["seen"][:-most]; L["all"]=L.get("all",0)+sum(len(r.get("ways",[])) for r in R)
    if len(L["seen"])>=40 and L["all"]>=1.25*L["of"]: learn(L)
def out(P,X): return np.tanh(X@P["A"]+P["a"])@P["B"]+P["b"]
def learn(L,seed=0,h=6,steps=600,lr=.02,l2=3e-3):
    X=np.array([z[0] for z in L["seen"]]); y=np.array([z[1] for z in L["seen"]],float); c=np.log([z[2] for z in L["seen"]]); m,s=X.mean(0),X.std(0)+1e-6; X=(X-m)/s; cm,cs=c.mean(),c.std()+1e-6; L["of"]=L["all"]; T=np.stack([y,(c-cm)/cs],1)
    def fit(I):
        g=np.random.default_rng(seed); P=dict(A=g.normal(size=(X.shape[1],h))*.3,a=np.zeros(h),B=np.zeros((h,2)),b=np.array([math.log((y[I].mean()+.01)/(1.01-y[I].mean())),0.])); M={k:np.zeros_like(v) for k,v in P.items()}; V={k:np.zeros_like(v) for k,v in P.items()}; x,t=X[I],T[I]
        for i in range(1,steps+1):
            H=np.tanh(x@P["A"]+P["a"]); o=H@P["B"]+P["b"]; e=np.stack([1/(1+np.exp(-o[:,0]))-t[:,0],.3*(o[:,1]-t[:,1])],1)/len(I); q=(e@P["B"].T)*(1-H*H); G=dict(A=x.T@q+l2*P["A"],a=q.sum(0),B=H.T@e+l2*P["B"],b=e.sum(0))
            for k in P: M[k]=.9*M[k]+.1*G[k]; V[k]=.99*V[k]+.01*G[k]**2; P[k]=P[k]-lr*(M[k]/(1-.9**i))/(np.sqrt(V[k]/(1-.99**i))+1e-8)
        return P
    loss=lambda p,y:-np.mean(y*np.log(p+1e-6)+(1-y)*np.log(1-p+1e-6)); n=len(y); k=max(8,n//5); aside=np.arange(n-k,n); rest=np.arange(n-k); P=fit(rest); a,b=loss(np.full(k,y[rest].mean()),y[aside]),loss(1/(1+np.exp(-out(P,X[aside])[:,0])),y[aside]) # the newest are foretold from what was before
    L.update(blind=round(float(a),3),seeing=round(float(b),3)); L["P"]=None if b>=.95*a else dict({k:np.round(v,4).tolist() for k,v in fit(np.arange(n)).items()},m=np.round(m,4).tolist(),s=np.round(s,4).tolist(),c=[float(cm),float(cs)])
def ahead(store,f):
    """-> (how likely a law comes of it, what it will cost), or None where nothing was learned"""
    P=((store.facts.get("ahead") or {}) if store else {}).get("P")
    if not P: return None
    o=out({k:np.array(P[k]) for k in "AaBb"},(np.array(f)-P["m"])/P["s"]); return 1/(1+math.exp(-o[0])),math.exp(min(o[1]*P["c"][1]+P["c"][0],9))
def leave(store,f):
    """not worth it: what a law would cost here is more than so many times what it costs elsewhere"""
    z=ahead(store,f); D=(store.facts.get("depths") or []) if store else []
    return bool(z and D and z[1]>AS*z[0]*sum(d[2] for d in D)/(1+sum(d[1] for d in D)))
