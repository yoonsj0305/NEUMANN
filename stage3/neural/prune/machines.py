"""Hidden operations nobody gave a name to."""
import random; from scan import *
def draw(r,kf=None,kb=None,each=None):
    """a random machine"""
    c=MachC(); c.kf,c.kb=(kf,kb) if kf else r.choice(((2,1),(1,2),(3,1),(1,3),(2,2))); c.each=int(r.random()<.35 if each is None else each)
    for K,N in((c.kf,c.nf),(c.kb,c.nb)):
        for h in range(K):
            for a in range(4): N[h*4+a]=r.randrange(K)
    for f in range(c.kf):
        for b in range(c.kb):
            for a in range(4):
                u=r.random(); e=[] if u<.35 else [a] if u<.85 or c.each and u<.93 else [a,a] if c.each else [r.randrange(4)]; k=(f*MJ+b)*4+a; c.el[k]=0 if c.each and a==1 else len(e)
                for i,q in enumerate(e): c.es[2*k+i]=q
    return Scan(c)
