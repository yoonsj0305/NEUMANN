"""A system whose laws are known can be asked what was never tried: what a change in one place does everywhere, by which way and in which order; and backwards, which change, in which place, would bring about what is wanted, and what else it would bring.
Nothing here is learned: it is what laws are for. That it holds has to be seen on the system itself."""
import numpy as np
from sayings import summed,said
from core import walk
def parts(E):
    """the laws as a list of what drives each quantity -> [(quantity, term, how much)]"""
    return [(j,said(m),float(c)) for j,e in enumerate(E) for m,c in summed(e).items()]
def run(P,d,u0,t,by=None,sub=8):
    """by: numbers to multiply the terms with (or many such rows, all told at once) -> path (nan where it runs away)"""
    c=np.array([q[2] for q in P]); B=np.atleast_2d(np.ones(len(P)) if by is None else np.asarray(by,float)); L=[" ".join(f"{P[i][1]} x{d+i} *"+(" +" if n else "") for n,i in enumerate(I)) or "0.0" for j in range(d) for I in [[i for i,q in enumerate(P) if q[0]==j]]]
    T=walk(L,np.tile(np.asarray(u0,float),(len(B),1)),B*c,np.tile(np.diff(t),(len(B),1)),sub,None,None); bad=~np.isfinite(T).all((1,2))|(np.abs(np.nan_to_num(T,nan=np.inf)).max((1,2))>1e9); T[bad]=np.nan; return T[0] if by is None or np.ndim(by)<2 else T
def reads(P,d): # whose law reads whom
    return [{int(z[1:]) for i,(k,t,_) in enumerate(P) if k==j for z in t.split() if z[0]=="x" and z[1:].isdigit()} for j in range(d)]
def ripple(E,u0,t,by):
    """what a change does: by {number of a term in parts(E): factor}. For every quantity how far it moves (in shares of its own spread), and what of it comes at once, what by one other quantity, what by two ... each step lets the news go one quantity further"""
    P=parts(E); d=len(E); b=np.ones(len(P)); [b.__setitem__(i,v) for i,v in by.items()]; old=run(P,d,u0,t); new=run(P,d,u0,t,b); w=np.ptp(old,0)+1e-300; R=reads(P,d); at={P[i][0] for i in by}; far=[None]*d; now=set(at); k=1
    while now: [far.__setitem__(j,k) for j in now if far[j] is None]; now={j for j in range(d) if far[j] is None and R[j]&{i for i in range(d) if far[i] is not None}}; k+=1
    return dict(old=old,new=new,moved=np.sqrt(np.nanmean((new-old)**2,0))/w,order=far,when=[next((float(t[i]) for i in range(len(t)) if abs(new[i,j]-old[i,j])>.02*w[j]),None) for j in range(d)])
def aim(E,u0,t,goal,most=8,reach=6.):
    """what is wanted: goal(path) is nought where it is met. Every place is tried backwards: by what factor would this one term have to change, or can it go altogether? -> [dict(term, of, factor, misses, aside: how much everything else moves)], the gentlest first"""
    P=parts(E); d=len(E); old=run(P,d,u0,t); w=np.ptp(old,0)+1e-300; o=[]; g0=float(goal(old))
    for i,(j,e,c) in enumerate(P):
        def tell(F): b=np.ones((len(F),len(P))); b[:,i]=F; p=run(P,d,u0,t,b); return [float(goal(q)) if np.all(np.isfinite(q)) else np.nan for q in p],p
        G=np.r_[0.,np.exp(np.linspace(-np.log(reach),np.log(reach),25))]; V,_=tell(G); S=[(G[k],G[k+1],V[k],V[k+1]) for k in range(len(G)-1) if np.isfinite(V[k]) and np.isfinite(V[k+1]) and V[k]*V[k+1]<=0]
        for a,b,x,y in sorted(S,key=lambda s:abs(np.log(max(s[0]*s[1],1e-6)**.5)))[:1]:
            for _ in range(5): # ten at a time between the two that part at the goal
                g=np.linspace(a,b,12); v,_=tell(g); k=next((k for k in range(11) if np.isfinite(v[k]) and np.isfinite(v[k+1]) and v[k]*v[k+1]<=0),None)
                if k is None: break
                a,b=g[k],g[k+1]
            f=float((a+b)/2); z,p=tell([f]); z,p=z[0],p[0]; o.append(dict(place=i,of=j,term=e,factor=f,misses=z,aside=float(np.sqrt(np.nanmean(((p-old)/w)**2))),gentle=abs(np.log(max(f,1e-3)))))
    return sorted(o,key=lambda q:q["gentle"]+q["aside"])[:most]
