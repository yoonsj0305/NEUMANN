"""Chance that the main criterion passes, from assumed success rates only (no model was run). A world is won when a representation is promoted; tasks are then solved at 80%, else at 10%.
30 worlds, 20 later tasks each, both methods on the same worlds; worlds differ in difficulty (shared). Criterion: mean difference >= 10 points and lower end of the 95% world bootstrap > 0."""
import numpy as np
r=np.random.default_rng(1); W,T=30,20
def one(p,q,rho=.5):
    z=r.normal(size=W); f=lambda a:(rho**.5*z+(1-rho)**.5*r.normal(size=W))<np.quantile(r0,a); a,b=f(p),f(q); x=r.binomial(T,np.where(a,.8,.1))/T-r.binomial(T,np.where(b,.8,.1))/T; m=x[r.integers(0,W,(400,W))].mean(1); return x.mean()>=.10 and np.quantile(m,.025)>0
r0=r.normal(size=200000)
for q in (.2,.4,.6): print('best control promotes',q,{f'+{int(100*d)}':round(np.mean([one(min(q+d,.99),q) for _ in range(500)]),2) for d in (0,.1,.2,.3,.4)})
