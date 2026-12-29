"""Where wholes come from: public benchmark problems and small random ones. This file only writes them in the common form."""
import numpy as np,json,os,sys
from whole import Whole,Curve
IN=.0254
def frame(xy,ab,load,held,E,size,d=2,**k):
    xy=np.array(xy,float); ab=np.array(ab,int); D=xy[ab[:,0]]-xy[ab[:,1]]; L=np.linalg.norm(D,axis=1); size=np.asarray(size,float); fixed={(j,c):0. for j,cs in held.items() for c in cs}
    return Whole(ab[:,0],ab[:,1],np.where(size>0,L/(E*np.maximum(size,1e-300)),np.inf),-np.array(load,float),fixed,xy=xy,n=D/L[:,None],length=L,d=d,kind="frame",resist=lambda z,e: np.where(z>0,L[e]/(E*np.maximum(z,1e-300)),np.inf),E_=E,**k)
SECTIONS=[1.62,1.80,1.99,2.13,2.38,2.62,2.63,2.88,2.93,3.09,3.13,3.38,3.47,3.55,3.63,3.84,3.87,3.88,4.18,4.22,4.49,4.59,4.80,4.97,5.12,5.74,7.22,7.97,11.5,13.5,13.9,14.2,15.5,16.0,16.9,18.8,19.9,22.0,22.9,26.5,30.0,33.5]
class Want:
    """what is asked of a whole: sizes on offer, their price, and limits on measures (a measure adds up potentials with weights)"""
    def __init__(s,w,sizes,price,M,lo,hi,group=None,name="",tree=False,goal=None,must=None,zero=True): s.w,s.sizes,s.price,s.M,s.lo,s.hi,s.name,s.tree,s.goal=w,list(sizes),price,M,lo,hi,name,tree,goal; s.group=np.arange(w.E) if group is None else np.asarray(group); s.G=s.group.max()+1; s.must=must; s.zero=zero; s.own=None; s.extra=0; s.relax=1.
def tenbar(cut=True,case=1):
    P=[(720,360),(720,0),(360,360),(360,0),(0,360),(0,0)]; ab=[(4,2),(2,0),(5,3),(3,1),(3,2),(1,0),(4,3),(5,2),(2,1),(3,0)]; q=np.zeros((1,6,2)); q[0,1,1]=q[0,3,1]=-1e5
    w=frame(P,ab,q,{4:(0,1),5:(0,1)},1e7,[33.5]*10); return want_frame(w,SECTIONS,.1,2.,25e3,"10-bar frame",cut)
def want_frame(w,sizes,rho,umax,smax,name,cut=True,group=None,joints=None):
    # measures: displacement of every free place, and stretch of every part (stress = E stretch / length)
    n=len(w.free); I=np.eye(n) if joints is None else np.eye(n)[[i for i,q in enumerate(w.free) if q//w.d in joints]]; M=np.concatenate([I/umax,w.Af*(w.E_/w.length/smax)[:,None]]); W=Want(w,sizes,lambda z,e:rho*w.length[e]*z,M,-1.,1.,name=name,zero=cut,group=group); W.own=np.r_[np.full(len(I),-1),np.arange(w.E)]; return W
def small_frame(rng,joints=None,cases=None):
    """a random small frame on a jittered grid, every near pair of joints a possible part"""
    c,r=rng.integers(2,4),2; P=np.array([(x+rng.uniform(-.2,.2)*(x>0),y+rng.uniform(-.2,.2)*(x>0)) for x in range(c+1) for y in range(r)]); ab=[(i,j) for i in range(len(P)) for j in range(i) if np.linalg.norm(P[i]-P[j])<1.75 and not(P[i,0]==0 and P[j,0]==0)]; L=cases or rng.integers(1,3); q=np.zeros((L,len(P),2))
    for l in range(L):
        for j in rng.choice(np.arange(r,len(P)),rng.integers(1,3),replace=False): t=rng.uniform(0,2*np.pi); q[l,j]=np.array([np.cos(t),np.sin(t)])*rng.uniform(.5,1.5)
    w=frame(P,ab,q,{0:(0,1),1:(0,1)},1.,np.ones(len(ab))); u=np.abs(w.solve().u).max(); return want_frame(w,list(np.round(1.3**np.arange(-9,10),3)),1.,u*rng.uniform(.6,2.),np.abs(w.solve().s/w.length).max()*rng.uniform(.6,2.),"small frame")
def small_net(rng,curve=1.,power=None,joints=None):
    """a random small net carrying something from one source: current, heat (curve 1) or a fluid (curve 1.85, 2)"""
    J=joints or rng.integers(6,11); P=rng.uniform(0,1,(J,2)); D=np.linalg.norm(P[:,None]-P[None],axis=2); near=np.argsort(D,1)[:,1:4]; ab=sorted({tuple(sorted((i,int(j)))) for i in range(J) for j in near[i]}); 
    while True: # all of one piece
        lab=np.arange(J)
        for _ in range(J):
            for i,j in ab: lab[i]=lab[j]=min(lab[i],lab[j])
        if lab.max()==0: break
        i,j=min(((i,j) for i in range(J) for j in range(J) if lab[i]<lab[j]),key=lambda t:D[t]); ab.append((i,j))
    ab=np.array(ab); L=D[ab[:,0],ab[:,1]]; power=power or rng.uniform(1.,3.); g=power*curve; res=lambda z,e:np.where(z>0,L[e]/np.maximum(z,1e-300)**g,np.inf); q=rng.uniform(.2,1.,(1,J)); q[:,0]=0; beta=rng.uniform(.5,1.)*power
    w=Whole(ab[:,0],ab[:,1],res(np.ones(len(ab)),np.arange(len(ab))),q,{(0,0):0.},xy=P,curve=Curve(curve),length=L,kind="net",resist=res); u=np.abs(w.solve().u).max(); n=len(w.free); return Want(w,list(np.round(1.25**np.arange(-9,10),3)),lambda z,e:L[e]*np.maximum(z,0)**beta,np.eye(n)/(u*rng.uniform(.5,2.)),-1.,1.,name="small net",zero=True)
# ---------------------------------------------------------------- water: public design problems
HW=lambda L,C,D:10.667*L/(C**1.852*D**4.871)
def hanoi(cut=True,law=None):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/../prototype4"); from world import HANOI; q=np.array(HANOI[0])/3600; T=HANOI[1]; a=np.array([t[0]-1 for t in T]); b=np.array([t[1]-1 for t in T]); L=np.array([t[2] for t in T],float); S=np.array([12,16,20,24,30,40.]); f=law or (lambda L,D:HW(L,130.,D))
    res=lambda z,e:np.where(z>0,f(L[e],np.maximum(z,1e-9)*IN),np.inf); w=Whole(a,b,res(np.full(34,40.),np.arange(34)),q,{(0,0):100.},curve=Curve(1.852),length=L,kind="water",resist=res); W=Want(w,S,lambda z,e:1.1*L[e]*z**1.5/1e6,np.eye(31),30.,1e9,name="Hanoi",zero=cut); W.mid=100.; W.lo=np.full(31,30.); W.hi=np.full(31,1e9); return W
def newyork(law=None):
    """tunnels that no longer give enough: which should get a second one beside them, and how wide?"""
    A=[(1,2,11600,180),(2,3,19800,180),(3,4,7300,180),(4,5,8300,180),(5,6,8600,180),(6,7,19100,180),(7,8,9600,132),(8,9,12500,132),(9,10,9600,180),(11,9,11200,204),(12,11,14500,204),(13,12,12200,204),(14,13,24100,204),(15,14,21100,204),(1,15,15500,204),(10,17,26400,72),(12,18,31200,72),(18,19,24000,60),(11,20,14400,60),(20,16,38400,60),(9,16,26400,72)]
    q=np.array([0,92.4,92.4,88.2,88.2,88.2,88.2,88.2,170,1,170,117.1,117.1,92.4,92.4,170,57.5,117.1,117.1,170])*.0283168; low=np.full(20,255.); low[15]=260; low[16]=272.8; FT=.3048; n=len(A); a=np.array([t[0]-1 for t in A]*2); b=np.array([t[1]-1 for t in A]*2); L=np.array([t[2] for t in A]*2,float); D0=np.array([t[3] for t in A]*2,float); f=law or (lambda L,D:HW(L,100.,D)); old=lambda e:np.asarray(e)<n
    res=lambda z,e:np.where(old(e),f(L[e]*FT,D0[e]*IN),np.where(z>0,f(L[e]*FT,np.maximum(z,1e-9)*IN),np.inf)); S=np.arange(36,205,12.); w=Whole(a,b,res(np.full(2*n,204.),np.arange(2*n)),q,{(0,0):300*FT},curve=Curve(1.852),length=L,kind="water",resist=res); must=np.ones((2*n,len(S)+1),bool); must[:n]=False; must[:n,1]=True
    W=Want(w,S,lambda z,e:np.where(old(e),0.,1.1*L[e]*z**1.24/1e6),np.eye(19),None,None,name="New York tunnels",must=must); W.lo=low[1:]*FT; W.hi=np.full(19,1e9); W.mid=300*FT; return W
def cantilever(nx=5,ny=3,reach=2.3,umax=None,cases=1,sizes=None):
    """every joint of a grid may be tied to every near one: which ties should there be?"""
    P=[(x,y) for x in range(nx) for y in range(ny)]; import math; ab=[(i,j) for i in range(len(P)) for j in range(i) if np.linalg.norm(np.subtract(P[i],P[j]))<reach and math.gcd(P[i][0]-P[j][0],P[i][1]-P[j][1])==1 and not(P[i][0]==0 and P[j][0]==0)]; q=np.zeros((cases,len(P),2)); m=ny//2
    q[0,P.index((nx-1,m)),1]=-1.
    if cases>1: q[1,P.index((nx-1,ny-1)),0]=.7; q[1,P.index((nx-1,0)),1]=.5
    w=frame(P,ab,q,{P.index((0,y)):(0,1) for y in range(ny)},1.,np.ones(len(ab))); return want_frame(w,sizes or list(np.round(.05*1.15**np.arange(0,38),4)),1.,umax or 1e9,1.,f"cantilever {nx}x{ny}",True)
def lp(W):
    """the known way for one load and strength limits only: linear programming over the forces (Dorn, Gomory, Greenberg 1964); sizes are then rounded up"""
    from scipy.optimize import linprog; w=W.w; A=w.Af.T; q=w.load.reshape(1,-1)[0,w.free]; L=w.length; E=w.E; r=linprog(np.r_[L,L],A_eq=np.c_[A,-A],b_eq=-q); f=np.abs(r.x[:E]-r.x[E:]); S=np.array(W.sizes); z=np.array([0 if x<1e-7 else int(np.searchsorted(S,x-1e-9))+1 for x in f]); return r.fun,z
def mid_frame(rng):
    """a larger random frame than anything played on"""
    c,r=4,3; P=np.array([(x+rng.uniform(-.2,.2)*(x>0),y+rng.uniform(-.2,.2)*(x>0)) for x in range(c+1) for y in range(r)]); ab=[(i,j) for i in range(len(P)) for j in range(i) if np.linalg.norm(P[i]-P[j])<1.6 and not(P[i,0]==0 and P[j,0]==0)]; L=rng.integers(1,3); q=np.zeros((L,len(P),2))
    for l in range(L):
        for j in rng.choice(np.arange(r,len(P)),rng.integers(1,4),replace=False): t=rng.uniform(0,2*np.pi); q[l,j]=np.array([np.cos(t),np.sin(t)])*rng.uniform(.5,1.5)
    w=frame(P,ab,q,{(j):(0,1) for j in range(r)},1.,np.ones(len(ab))); S=w.solve(); return want_frame(w,list(np.round(1.3**np.arange(-9,10),3)),1.,np.abs(S.u).max()*rng.uniform(.6,2.),np.abs(S.s/w.length).max()*rng.uniform(.6,2.),"middle frame")
# ---------------------------------------------------------------- electricity: potentials and flows are complex numbers, the form is the same
class Grid(Whole):
    """loads draw power, not current: the current is brought into line with the potential in a few rounds"""
    def solve(s,r=None,load=None,**k):
        V=np.ones(s.J,complex)*s.V0; S=None
        for _ in range(7):
            q=np.conj(s.power/V); S=super().solve(r,q[None,:,None])
            if S is None: return None
            W=s.V0+S.u[0]; 
            if not np.all(np.isfinite(W)) or np.abs(W).min()<.3 or np.abs(W).max()>2: W=np.where(np.abs(W-s.V0)<.5,W,s.V0)
            V=W
        s.want.M[0]=np.conj(q)[s.free]+s.extra_row; return S
def grid(name):
    """a real distribution network, run as a tree (which lines are switched on?); what is wanted is little loss. Each source is a joint of its own, tied to the first by a short part that keeps their difference"""
    import importlib.util; sp=importlib.util.spec_from_file_location("world4",os.path.dirname(os.path.abspath(__file__))+"/../prototype4/world.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); wd=m.World("power "+name); X=wd.what; src=X["source"]; no=[src[0]]+src[1:]+[n for n in X["nodes"] if n not in src]; ix={n:i for i,n in enumerate(no)}; Zb=X["kv"]**2; ls=X["links"]; r0=wd.ask(); v0=r0["v"][src[0]]; P=np.zeros(len(no),complex); tiny=1e-5; m2=len(src)-1
    for n,(p,q) in X["load"].items(): P[ix[n]]+=complex(p,q)
    dl=np.array([r0["v"][n]-v0 for n in src[1:]]); z=np.r_[np.full(m2,tiny+0j),[complex(l["r"],l["x"])/Zb for l in ls]]; w=Grid([0]*m2+[ix[l["a"]] for l in ls],list(range(1,m2+1))+[ix[l["b"]] for l in ls],z,np.zeros((1,len(no))),{(0,0):0.},kind="grid",resist=lambda q,e:np.where(q>0,z[e],np.inf),length=np.abs(z),lift=np.r_[dl,np.zeros(len(ls))]); w.power=P; w.V0=v0; F=len(w.free); w.extra_row=np.zeros(F); w.extra_row[:m2]=dl/tiny; const=float((dl**2).sum()/tiny)
    W=Want(w,[1.],lambda q,e:np.zeros(len(e)),np.r_[np.zeros((1,F)),np.eye(F)].astype(complex),None,None,name=name,tree=True,goal=lambda v:(const-np.real(v[...,0,0]))*1e3); low=min(.9,min(r0["v"].values())-.005); W.usage=lambda v:np.concatenate([np.zeros(v.shape[:-1]+(1,)),np.where(np.isfinite(v[...,1:]),np.maximum(low/np.maximum(np.abs(v0+v[...,1:]),1e-9),np.abs(v0+v[...,1:])/1.1),1e6)],-1); w.want=W; W.world=wd; W.z0=np.r_[np.ones(m2,int),[int(l["open"]) for l in ls]]; W.must=np.ones((w.E,2),bool); W.must[:m2,0]=False; W.m2=m2; W.lines=ls
    def true(q):
        q=q[m2:]; r=wd.ask(closed=[l["name"] for l,o in zip(ls,q) if o],opened=[l["name"] for l,o in zip(ls,q) if not o]); return sum(v[0]+v[2] for v in r["line"].values())*1e3 if r["ok"] else None
    W.true=true; return W
