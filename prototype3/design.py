"""Changing a system that was understood from data. The system as found (holders, links, some never seen) is run together with parts that can be attached from outside:
what is asked (U), what is seen (Y), what enters the system (E), new holders (N1, N2..). The parts are links of the same kind the system itself is written in, and they are changed by the same moves:
take away, turn round, connect elsewhere, put a new holder in between, add, make stronger or weaker. No controller, filter or feedback is given; if one appears it was built from links.
A new holder is either a store (it is filled and emptied only by what flows to and from what is seen: nothing comes from nothing) or a signal (it acts, but holds nothing that could flow).
Wanted: what is seen follows what is asked in spite of disturbances (error), with little used (cost). Tuning walks along the trade-off; a change of structure may move it."""
import time,os,ctypes as ct,numpy as np
_L=ct.CDLL(os.path.dirname(os.path.abspath(__file__))+"/designs.so"); _D=ct.POINTER(ct.c_double); _L.design_run.argtypes=[ct.c_char_p,ct.c_int,ct.c_int,_D,ct.c_int,ct.c_double,ct.c_double,ct.c_int,ct.c_int,_D,ct.c_int,ct.c_double,_D,_D,_D,ct.c_double,ct.c_int,_D,_D]
# a change: list of links (a, b, sign, log k). nodes: 0 U, 1 Y, 2 E, 3.. new holders. links into E add up at once; links into holders fill them; ("flow") Y -> outside or Y <-> holder carry
SRC=lambda n:[0,1]+list(range(3,3+n)); NAME=lambda i:["asked","seen","entry"][i] if i<3 else f"N{i-2}"
class Change:
    def __init__(s,n=0,links=()): s.n=n; s.l=[tuple(l) for l in links]
    def key(s): return (s.n,tuple(sorted((a,b,g,kd) for a,b,g,kd,k in s.l)))
    def text(s): return "; ".join(f"{NAME(a)} {'→' if g>0 else '⊣'} {NAME(b)} ×{np.exp(k):.2g}" if kd=="act" else (f"{NAME(a)} drained ×{np.exp(k):.2g}" if b<0 else f"{NAME(a)} ⇄ {NAME(b)} ×{np.exp(k):.2g}") for a,b,g,kd,k in s.l)
BASE=Change(0,[(0,2,1,"act",0.)])
def plant_of(s,c=0):
    """a system as system.py writes it -> f(x,e), its start"""
    P=s.split(" | "); num=lambda a:float(a.strip("{}").split(",")[c]) if a[0]=="{" else float(a.strip("?")); h=P[0].split(); n=int(h[0]); x0=[]; fl=[]; 
    for a in h[1:]:
        if a=="floor": fl[-1]=True
        else: x0.append(0. if a=="0" else np.exp(num(a.split(":")[-1].lstrip("=")))); fl.append(False)
    L=[(int(a[0]),a[1],int(a[2]),a[3],np.exp(min(num(a[4]),12)),np.exp(min(num(a[5]),12)) if len(a)>5 else 0.) for a in (l.split() for l in P[1:])]
    def f(x,e):
        d=np.zeros_like(x)
        for a,k,b,w,p,p2 in L:
            A=x[a] if a>=0 else 1.; B=x[b] if b>=0 else 0.
            q=p*(1. if w=="const" else A if w=="lin" else A-B if w=="diff" else np.sqrt(np.maximum(A,0)) if w=="root" else A/(p2+np.abs(A)) if w=="sat" else A*B if w=="prod" else e if w=="input" else e*A if w=="gate" else 1-e if w=="off" else (np.maximum(A,0)+1e-9)**p2)
            if k=="->":
                if a>=0: d[a]-=q
                if b>=0: d[b]+=q
            else: d[b]+=q if k=="+>" else -q
        return d
    import system as SY
    one=SY.with_(s,[[v[c]] for v in SY.varying(s)]) if "{" in s else s
    return f,np.array(x0),np.array(fl),one
class World:
    """the task: steps of what is asked, and a disturbance that enters the system unseen. level(u): what the system as it stands gives for a constant u"""
    def __init__(s,T=48.,h=.08,seed=0,emax=2.5,sense=.01):
        r=np.random.default_rng(seed); s.t=np.arange(0,T,h); s.h=h; n=len(s.t); s.u=np.zeros(n); s.d=np.zeros(n); s.noise=sense*r.normal(size=n)
        for i in range(0,n,int(12/h)): s.u[i:i+int(12/h)]=[.5,1.,.7,.4,.9][(i//int(12/h))%5]
        for i in range(0,n,int(1.6/h)): s.d[i:i+int(1.6/h)]=.35*r.choice([-1,1])*r.uniform(.4,1)
        s.emax=emax
def slow(plant,Cs,W,ys=1.,disturb=True,ts=1.):
    """many changes at once on one plant -> what is seen (times x changes), what was used. ys: size of Y in the plant's own units (seen and asked are compared in units of the level at u=1)"""
    f,x0,fl=plant[:3]; m=len(Cs); nN=max(c.n for c in Cs); nx=len(x0); x=np.repeat(np.array(x0)[:,None],m,1).astype(float); N=np.zeros((nN,m)); K=max(len(c.l) for c in Cs); Y=np.zeros((len(W.t),m)); Q=np.zeros((len(W.t),m))
    G=np.zeros((3+nN,3+nN,m)); F=np.zeros((nN+1,m)) # act gains [to][from]; flows Y<->N, F[0]: Y drained
    for j,c in enumerate(Cs):
        for a,b,g,kd,k in c.l:
            if kd=="act": G[b,a,j]+=g*np.exp(k)
            elif b<0: F[0,j]+=np.exp(k)
            else: F[b-2,j]+=np.exp(k)
    def der(x,N,u,d,no):
        y=x[0]/ys; z=y+no; e=G[2,0]*u+G[2,1]*z
        for i in range(nN): e=e+G[2,3+i]*N[i]
        e=np.clip(e,0,W.emax); dx=f(x,np.maximum(e+d,0)); dN=np.zeros_like(N); dx[0]=dx[0]-F[0]*x[0]
        for i in range(nN):
            dN[i]=G[3+i,0]*u+G[3+i,1]*z+sum(G[3+i,3+q]*N[q] for q in range(nN)); w=F[i+1]*(y-N[i]); dN[i]=dN[i]+w; dx[0]=dx[0]-w*ys
        return dx*ts,dN*ts,e
    sub=3; h=W.h/sub
    with np.errstate(all="ignore"):
        for i in range(len(W.t)):
            Y[i]=x[0]/ys; u=W.u[i]; d=W.d[i] if disturb else 0.; no=W.noise[i] if disturb else 0.
            for q in range(sub):
                a,b,e=der(x,N,u,d,no)
                if q==0: Q[i]=e
                a2,b2,_=der(x+h*a/2,N+h*b/2,u,d,no); a3,b3,_=der(x+h*a2/2,N+h*b2/2,u,d,no); a4,b4,_=der(x+h*a3,N+h*b3,u,d,no); x=x+h/6*(a+2*a2+2*a3+a4); N=N+h/6*(b+2*b2+2*b3+b4); 
                x=np.where(fl[:,None],np.maximum(x,0),x); x=np.clip(np.nan_to_num(x,nan=1e6),-1e6,1e6); N=np.clip(np.nan_to_num(N,nan=1e6),-1e6,1e6)
    return Y,Q
def simulate(plant,Cs,W,ys=1.,disturb=True,ts=1.):
    """the same as slow(), compiled. plant: (f, start, floors, what it is: a system as text or the number of a true one)"""
    f,x0,fl,what=plant; T=len(W.t); p=lambda a:a.ctypes.data_as(_D); z=np.zeros(T); Y=np.zeros((T,len(Cs))); Q=np.zeros((T,len(Cs))); y=np.zeros(T); q=np.zeros(T); x0=np.ascontiguousarray(x0,float); fb=sum(1<<i for i,a in enumerate(fl) if a); id_=what if isinstance(what,int) else -1; st=b"" if id_>=0 else what.replace("?","").encode()
    d,n=(W.d,W.noise) if disturb else (z,z)
    for j,c in enumerate(Cs):
        l=np.array([[a,b,g,kd!="act",k] for a,b,g,kd,k in c.l],float); _L.design_run(st,id_,len(x0),p(x0),fb,ys,ts,c.n,len(l),p(l),T,W.h,p(np.ascontiguousarray(W.u,float)),p(d),p(n),W.emax,3,p(y),p(q)); Y[:,j]=y; Q[:,j]=q
    return Y,Q
def level(plant,W,ys=1.,ts=1.):
    """what the untouched system settles to at u=1: the unit in which asked and seen are compared"""
    V=World(T=80,h=W.h); V.u[:]=1; V.d[:]=0; V.noise[:]=0; return float(simulate(plant,[BASE],V,ys,False,ts)[0][-1,0])
def score(plant,Cs,W,ys=1.,ts=1.):
    """-> error (rms distance of what is seen from what is asked, in units of the level at u=1), used (relative to what the untouched system uses)"""
    Y,Q=simulate(plant,Cs,W,ys,True,ts); k=W.t>4; e=np.sqrt(np.mean((np.clip(Y[k],-50,50)-W.u[k][:,None])**2,0)); return e,Q[k].mean(0)/W.u[k].mean()
def moves(c,rng,structure=True):
    L=list(c.l); n=c.n; r=rng.random()
    if not structure or r<.45: # stronger or weaker
        i=rng.integers(len(L)); a,b,g,kd,k=L[i]; L[i]=(a,b,g,kd,float(np.clip(k+rng.normal()*rng.choice([.1,.4,1.]),-5,4))); return Change(n,L)
    k=float(rng.normal()-.5)
    if r<.65: # add a link
        if rng.random()<.8: L.append((int(rng.choice(SRC(n))),int(rng.choice([2]+list(range(3,3+n)))),int(rng.choice([-1,1])),"act",k))
        else: b=int(rng.choice([-1]+list(range(3,3+n)))); L.append((1,b,1,"flow",k))
    elif r<.75 and len(L)>1: L.pop(rng.integers(len(L)))
    elif r<.80: i=rng.integers(len(L)); a,b,g,kd,k0=L[i]; L[i]=(a,b,-g if kd=="act" else g,kd,k0)
    elif r<.88:
        i=rng.integers(len(L)); a,b,g,kd,k0=L[i]
        if kd=="act": L[i]=(int(rng.choice(SRC(n))),b,g,kd,k0) if rng.random()<.5 else (a,int(rng.choice([2]+list(range(3,3+n)))),g,kd,k0)
    elif n<2: # a new holder: in the middle of a link, or gathering what is asked and what is seen
        i=rng.integers(len(L)); a,b,g,kd,k0=L[i]; m=3+n; n+=1
        if kd=="act": L[i]=(a,m,g,kd,k); L.append((m,b,1,"act",k0))
        else: L.append((1,m,1,"flow",k))
        if kd=="act" and rng.random()<.5: L.append((m,m,-1,"act",k))
    S={}
    store={b for a,b,g,kd,q in L if kd=="flow" and b>2}
    if any(kd=="act" and b in store for a,b,g,kd,q in L): return c # a store cannot be filled by a signal
    for a,b,g,kd,k in L: S[(a,b,kd)]=(a,b,g,kd,k)
    return Change(n,S.values()) if S and any(b==2 for a,b,*_ in S.values()) else c
def improve(plants,W,sec=30.,structure=True,seed=0,start=BASE,maxl=7,most=1.1,pen=.004,log=None):
    """plants: [(plant, ys, ts, level)], the system as found and the others that did as well; a change has to do well on all of them. most: how much may be used
    -> the best change and the whole front (error against used)"""
    rng=np.random.default_rng(seed); t0=time.process_time(); A={}
    def ev(Cs):
        E=[];U=[]
        for p,ys,ts,lv in plants: e,u=score(p,Cs,W,ys*lv,ts); E.append(np.nan_to_num(e,nan=50.)); U.append(np.nan_to_num(u,nan=50.))
        E,U=np.array(E),np.array(U); return .5*E.mean(0)+.5*E.max(0),U.max(0)
    tune0=Change(0,list(start.l)+[(1,-1,1,"flow",-3.)]); pool=[start] if structure else [start,tune0]; arc=[]; val=lambda e,u,c:e+pen*len(c.l)+3*max(0,u-most); n=0
    e,u=ev(pool); arc=[(val(a,b,c),float(a),float(b),c) for a,b,c in zip(e,u,pool)]; front=list(arc)
    while time.process_time()-t0<sec:
        C=[]
        while len(C)<60:
            i=int(len(arc)*rng.random()**2); c=arc[i][3]
            for _ in range(1+(rng.random()<.4)+(rng.random()<.15)): c=moves(c,rng,structure)
            if len(c.l)<=maxl: C.append(c)
        e,u=ev(C); n+=len(C); R=arc+[(val(a,b,c),float(a),float(b),c) for a,b,c in zip(e,u,C)]; R.sort(key=lambda z:z[0]); arc=[]; cnt={}
        for z in R: # a few of every structure stay, so that a new one has time to find its numbers
            k=z[3].key(); cnt[k]=cnt.get(k,0)+1
            if cnt[k]<=3 and len(arc)<60: arc.append(z)
        front+=[z for z in R[:20]]
        front=[z for z in front if not any(q[1]<z[1]-1e-9 and q[2]<=z[2] for q in front)][:200] if n%1200==0 else front[-2000:]
    if log: log(f"  {n} changes tried ({time.process_time()-t0:.0f} s)")
    return arc[0],arc,n
