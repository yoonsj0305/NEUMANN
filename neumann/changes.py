"""The law of changes. A whole is asked, by itself, what one change of one part does to it; the answers become a table like any other, and the same law finder reads it.
Small wholes are cheap to ask. What is found there is then tried on larger ones and on other kinds."""
import sys,os,json,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H]
from whole import *; from kinds import *
NAMES=["k","K","s","t","R","z","L","m"] # stiffness before and after; stretch of the part under the real load, under a push where we measure, under a push across the part itself, under a push somewhere else; its length; the measure now
KNOBS=["load","push","other push","stiffness","length"] # things of a whole that can be turned as one
def rows(W,rng,n=8,knob=None,by=1.):
    """n changes of random parts of one whole, each worked out in full. knob: the same questions asked of the same whole with one thing turned"""
    w=W.w; X=[];Y=[]; c={q:(by if q==knob else 1.) for q in KNOBS}; r0=w.r*np.exp(rng.uniform(-1.5,1.5,w.E))/c["stiffness"]; load=w.load*c["load"]; S=w.solve(r0,load) # every whole starts with uneven parts
    if S is None: return X,Y
    for _ in range(n):
        e=rng.integers(w.E); l=rng.integers(S.L); u,v=rng.random(),rng.uniform(-2,2); j,z=rng.choice(len(w.free),2,replace=False); r=S.r.copy(); r[e]=np.inf if u<.3 else r[e]*np.exp(v); T=w.solve(r,load)
        if T is None: continue
        I=np.eye(len(w.free)); p=S.push(l,np.stack([I[j]*c["push"],I[z]*c["other push"],w.Af[e]]))@w.Af[e]; k=S.k[l,e]; K=k*S.r[e]/r[e]
        X.append([k,K,S.s[l,e],p[0],p[2],p[1],w.length[e]*c["length"],S.uf[l,j]*c["push"]]); Y.append((T.uf[l,j]-S.uf[l,j])*c["push"])
    return X,Y
def table(make,seed,wholes,n=8,**k):
    rng=np.random.default_rng(seed); X=[];Y=[];G=[]
    for g in range(wholes): x,y=rows(make(rng),np.random.default_rng([seed,g]),n,**k); X+=x;Y+=y;G+=[g]*len(y)
    return np.array(X),np.array(Y),np.array(G)
def together(make,seed,wholes=3):
    """turn one thing of the whole and watch which columns move, and with what power: what always moves together can only enter the law together"""
    A,a,_=table(make,seed,wholes); P=[]
    for q in KNOBS:
        B,b,_=table(make,seed,wholes,knob=q,by=1.7); Z=np.c_[A,a],np.c_[B,b]; ok=np.abs(Z[0])>1e-9; g=np.where(ok,np.log(np.abs(Z[1])/np.where(ok,np.abs(Z[0]),1)+1e-300)/np.log(1.7),np.nan); m=np.nanmedian(g,0)
        if np.nanmax(np.abs(g-m))>1e-6: continue # not a clean power: this knob says nothing
        P.append(np.round(m,6))
    return np.array(P) # knobs x (columns, answer)
def units(P):
    """columns that serve as units (each turned by its own knob), and every other column measured in them"""
    d=P.shape[1]-1; piv=[]
    for j in range(d):
        if np.linalg.matrix_rank(P[:,piv+[j]])>len(piv): piv.append(j)
    E=np.linalg.lstsq(P[:,piv],P,rcond=None)[0].T; return piv,np.round(E,6) # column j ~ product of units ** E[j]
def bare(X,Y,piv,E):
    U=lambda j:np.prod(np.abs(X[:,piv])**E[j]*np.sign(X[:,piv])**(np.abs(E[j])==1),1); rest=[j for j in range(X.shape[1]) if j not in piv]; return np.stack([X[:,j]/U(j) for j in rest],1),Y/U(X.shape[1]),rest
if __name__=="__main__":
    P=together(small_frame,1); piv,E=units(P); print(P); print([NAMES[j] for j in piv]); print(E)
