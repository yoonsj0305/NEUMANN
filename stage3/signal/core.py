"""The exact part. steps -> events -> machines that take turns -> a world that can be run."""
import numpy as np,ctypes as ct,os
from data import *
H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/sig.so"); P=lambda a:a.ctypes.data_as(ct.c_void_p); I=lambda a:np.ascontiguousarray(a,np.int32); F=lambda a:np.ascontiguousarray(a,np.float32)
class Fit(ct.Structure): _fields_=[(k,ct.c_float) for k in("gain","order","dur","gap")]+[(k,ct.c_int) for k in("na","nb","pairs","bad")]+[(k,ct.c_float) for k in("md","sd","mg","sg")]
RAD=F([.05,.1,.2,.35])
class Events:
    """all steps of a home; steps of both phases at the same moment are one event"""
    def __init__(s,Y,dt,thr=15.,w=5):
        s.Y,s.dt=Y,dt; c,n=Y.shape; ev=[]
        for k in range(c):
            t=np.empty(400000,np.int32); d=np.empty(400000,np.float32); m=L.steps(P(F(Y[k])),n,w,ct.c_float(thr),P(t),P(d),400000); ev+=[(int(a),k,float(b)) for a,b in zip(t[:m],d[:m])]
        ev.sort(); T=[];D=[]
        for a,k,b in ev:
            if T and a-T[-1]<=2 and D[-1][k]==0: D[-1][k]=b
            else: T.append(a); z=[0.]*c; z[k]=b; D.append(z)
        s.t=I(T); s.D=F(np.array(D).reshape(-1,c)); s.c=c; s.n=len(T); bad=~np.isfinite(Y).all(0); g=np.zeros(n+1,np.int32); r=np.flatnonzero(np.diff(np.r_[0,bad.astype(int),0])); g=np.zeros(n,np.int32)
        for a,b in zip(r[::2],r[1::2]):
            if b-a>300//dt: g[a]=1
        s.seg=I(np.cumsum(g)[s.t]); s.live=int((~bad).sum()); s.lt=np.cumsum(~bad)[s.t]                      # lt: measured time so far, gaps left out
    def windows(s,before=8,after=40):
        """the raw signal around every event, from the level just before it"""
        X=np.pad(s.Y,((0,0),(before+8,after+8)),constant_values=np.nan); i=s.t[:,None]+np.arange(-before,after)+before+8; W=X[:,i].transpose(1,0,2); b=np.nanmedian(W[:,:,:before-1],2,keepdims=True); b=np.nan_to_num(b); return np.nan_to_num(W-b)
class Machine:
    def __init__(s,**k): s.__dict__.update(k)
    def show(s): f=s.fit; return f"up {np.round(s.da).astype(int).tolist()} down {np.round(s.db).astype(int).tolist()} pairs {f.pairs} broken {f.bad} on {np.exp(f.md):.0f}x{np.exp(f.sd):.2f} off {np.exp(f.mg):.0f}x{np.exp(f.sg):.2f} gain {f.gain:.0f} unseen {s.val.gain:.0f} ({s.val.pairs} pairs, {s.val.bad} broken)"
def lab_of(ev,Z,used,m): lab=np.empty(ev.n,np.uint8); L.label(P(ev.D),P(Z),ev.c,Z.shape[1],P(used),ev.n,P(F(m.da)),P(F(m.za)),P(F(m.db)),P(F(m.zb)),ct.c_float(m.r),ct.c_float(m.rho),P(lab)); return lab
def discover(ev,Z=None,rho=(0.,),end=None,cut=.7,most=40,least=12.,start=0,say=None,lib=None):
    """machines, best first. They are formed on the first part of the experience and must also pay on the rest of it, which they have not seen"""
    Z=np.zeros((ev.n,1),np.float32) if Z is None else F(Z); q=Z.shape[1]; end=ev.n if end is None else end; l0=float(ev.lt[start]); hi=int(np.searchsorted(ev.lt,l0+cut*(ev.lt[end-1]-l0))); used=np.zeros(ev.n,np.uint8); used[end:]=1; used[:start]=1; Ts=float(ev.lt[hi]-l0); Tv=float(ev.lt[end-1]-ev.lt[hi]); out=[]; rho=F(rho); tries=0
    while len(out)<most:
        cap=20000; o=np.empty(3*cap,np.int32); fo=(Fit*cap)(); k=L.search(P(ev.t),P(ev.seg),P(ev.D),P(Z),ev.c,q,P(used),ev.n,hi,ct.c_double(Ts),P(RAD),len(RAD),P(rho),len(rho),P(o),fo,cap); tries+=k; g=np.array([fo[i].gain for i in range(k)]); done=False
        if lib is not None and k: g=g+np.where(g>0,lib.bits([ev.D[o[3*i]].sum() for i in range(k)],[fo[i] for i in range(k)],ev.dt),0)
        fail=[]
        for i in np.argsort(-g):
            if g[i]<least or len(fail)>=25: break
            a,b,r=o[3*i:3*i+3]
            if any((np.abs(ev.D[a]-x)<=.12*np.abs(x)+6).all() and (np.abs(ev.D[b]-y)<=.12*np.abs(y)+6).all() for x,y in fail): continue      # already refused in nearly the same form
            m=Machine(da=ev.D[a].copy(),za=Z[a].copy(),db=ev.D[b].copy(),zb=Z[b].copy(),r=float(RAD[r%len(RAD)]),rho=float(rho[r//len(RAD)])); ok=True
            for _ in range(2):                                                                      # the pattern moves to the middle of what it takes in
                lab=lab_of(ev,Z,used,m); lab[hi:]=0
                if (lab==1).sum()<3 or (lab==2).sum()<3: ok=False; break
                m.da=np.median(ev.D[lab==1],0); m.db=np.median(ev.D[lab==2],0); m.za=Z[lab==1].mean(0); m.zb=Z[lab==2].mean(0)
            if ok:
                lab=lab_of(ev,Z,used,m); f=Fit(); L.judge(P(ev.t),P(ev.seg),P(lab),0,hi,ct.c_double(Ts),ct.byref(f),0); v=Fit.from_buffer_copy(f); L.judge(P(ev.t),P(ev.seg),P(lab),hi,end,ct.c_double(Tv),ct.byref(v),1); m.fit,m.val=f,v; m.known=0. if lib is None else float(lib.bits([m.da.sum()],[f],ev.dt)[0])
                if f.gain+m.known>=least and v.gain+m.known/2>=least/2 and v.pairs>=3 and f.bad<=.25*(f.na+f.nb) and v.bad<=.3*(v.na+v.nb): m.lab=lab.copy(); done=True; break
            fail.append((ev.D[a],ev.D[b]))
        if not done: break
        used[(lab>0)]=1; out.append(m); say and say(len(out)-1,m.show())
    return out,used,tries
def trace(ev,m,lab,n):
    """run a machine over the events: when is it on? A fall that does not come within the longest time it was ever on ends it"""
    x=np.zeros(n,bool); st=None; most=np.exp(m.fit.md+4*max(m.fit.sd,.2))
    for i in np.flatnonzero(lab):
        if lab[i]==1: st=ev.t[i]
        elif st is not None:
            if ev.t[i]-st<=most: x[st:ev.t[i]]=1
            st=None
    return x
def run(ev,Z,M):
    free=np.zeros(ev.n,np.uint8); X=[]
    for m in M: lab=lab_of(ev,Z,free,m); free[lab>0]=1; X.append((lab,trace(ev,m,lab,ev.Y.shape[1])))
    return X
