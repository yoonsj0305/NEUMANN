"""What stays the same while everything changes? In a record some sum of quantities, each with its own weight, may not move at all: then the change of one of them is told by the changes of the others, and its law need not be looked for. Such a sum is read off the records before anything is known about laws: it is the direction in which they move no more than their scatter."""
import itertools,numpy as np
def kept(runs,sig,most=1.45):
    """-> weights of the sums that do not change, one row each: as plain as the records allow"""
    d=runs[0][1].shape[1]; o=[]
    if d<2: return o
    Z=np.concatenate([z-np.average(z,axis=0,weights=1/g[:,0]**2) for (_,z),g in zip(runs,sig)]); g=np.concatenate(sig); n=len(Z)-len(runs); w=1/np.median(g,0); stir=np.sqrt((( Z/g)**2).sum(0)/n); live=[j for j in range(d) if stir[j]>4] # what hardly moves proves nothing
    def rest(v): v=np.asarray(v,float); return float(((Z@v)**2/((g**2)@(v*v))).sum()/n)
    for k in range(2,len(live)+1):
        for I in itertools.combinations(live,k):
            if any(set(np.flatnonzero(u))<=set(I) for u in o): continue
            I=list(I); A=Z[:,I]*w[I]; _,_,V=np.linalg.svd(A,full_matrices=False); v=np.zeros(d); v[I]=V[-1]*w[I]; 
            if np.abs(v[I]*np.ptp(Z[:,I],0)).min()<.02*np.abs(v[I]*np.ptp(Z[:,I],0)).max(): continue
            if rest(v)>most: continue
            i=I[int(np.argmax(np.abs(v[I])))]; v=v/v[i]
            for c in (1.,2.,3.,.5):
                u=np.zeros(d); u[I]=np.round(v[I]*c)/c
                if np.all(u[I]!=0) and rest(u)<max(1.1,rest(v)+.1): v=u; break
            o.append(v)
    return o
def owed(laws,V,names=None):
    """what the sums that are kept say about each law, from the laws of the others -> {quantity: [law, ...]}, a law being [(term, how much)]"""
    o={}
    for v in V:
        for k in np.flatnonzero(v):
            T={}
            for i in np.flatnonzero(v):
                if i!=k:
                    for t,b in laws[i]: T[t]=T.get(t,0.)-float(b)*v[i]/v[k]
            big=max([abs(b) for b in T.values()],default=0.); c=[(t,b) for t,b in T.items() if abs(b)>1e-9*big]
            o.setdefault(int(k),[]).append(c)
    return o
