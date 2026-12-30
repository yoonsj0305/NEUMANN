"""One form for every system: joints that hold a potential, parts between joints that carry something, a law for each kind of part, and conservation at the joints.
Water, gas, current, force in a frame and heat are all written here in the same way; nothing below knows which of them it is looking at.

  stretch of a part  s = n.(u_a - u_b) + lift      (how far apart its ends are)
  law of a part      s = r * chi(f)                (f what it carries, r its resistance, chi the common curve of its kind)
  conservation       sum of f at a joint = load
A part with resistance inf is not there: cutting, joining and resizing are one and the same act, giving one part another number."""
import numpy as np
class Curve:
    """chi and its slope: a power of the flow, or a learned table on a sign-log axis"""
    def __init__(s,n=1.,table=None,lin=1e-7): s.n,s.table,s.lin=(float(n) if np.ndim(n)==0 else np.asarray(n,float)),table,lin
    def __call__(s,f,on=slice(None)):
        if s.table is not None: return s.table(f,on)
        n=s.n if np.ndim(s.n)==0 else s.n[on]; a=np.abs(f)+s.lin; return f*a**(n-1),n*a**(n-1)
    straight=property(lambda s:s.table is None and np.ndim(s.n)==0 and s.n==1.)
class Whole:
    def __init__(s,a,b,r,load,fixed,xy=None,n=None,curve=None,lift=None,joints=None,parts=None,length=None,d=1,**k):
        """a, b: joints at the ends; r: resistance (inf: absent); load: (cases, joints, d); fixed: {(joint, component): value} or a mask with values; n: direction of each part (E, d)"""
        s.a,s.b=np.asarray(a,int),np.asarray(b,int); s.E=len(s.a); s.r=np.asarray(r).astype(complex if np.iscomplexobj(r) else float); s.d=d; load=np.asarray(load); s.load=load.reshape(-1,load.shape[-2] if d>1 else load.shape[-1],d) if d>1 else load.reshape(-1,load.shape[-1],1); s.J=s.load.shape[1]
        s.n=np.ones((s.E,1)) if n is None else np.asarray(n,float); s.curve=curve or Curve(); s.lift=np.zeros(s.E) if lift is None else np.asarray(lift,float); s.fix=np.zeros((s.J,d),bool); s.val=np.zeros((s.J,d),complex if np.iscomplexobj(r) else float)
        for (j,c),v in fixed.items(): s.fix[j,c]=True; s.val[j,c]=v
        s.free=np.flatnonzero(~s.fix.ravel()); s.xy=xy; s.length=np.ones(s.E) if length is None else np.asarray(length,float); s.joints=joints or list(range(s.J)); s.parts=parts or list(range(s.E)); s.solves=0; s.soil=1e-10; s.calm=False; s.__dict__.update(k)
        s.A=np.zeros((s.E,s.J*d)); i=np.arange(s.E)
        for c in range(d): s.A[i,s.a*d+c]+=s.n[:,c]; s.A[i,s.b*d+c]-=s.n[:,c]
        s.Af=s.A[:,s.free]; s.hold(s.val)
    def ties(s):
        """which joints each part ties together: part, place in the matrix of the whole, how much"""
        if getattr(s,"_t",(None,))[0] is not s.Af:
            e,i=np.nonzero(s.Af); k=np.searchsorted(e,np.arange(s.E+1)); p,q=np.array([(p,q) for a,b in zip(k,k[1:]) for p in range(a,b) for q in range(a,b)],int).reshape(-1,2).T; s._t=(s.Af,e[p],i[p]*len(s.free)+i[q],s.Af[e[p],i[p]]*s.Af[e[q],i[q]])
        return s._t[1:]
    def hold(s,val): # potentials of the held joints, the same for every load case or one row per case
        val=np.where(s.fix.ravel(),np.asarray(val).reshape(-1,s.J*s.d),0.); s.val=val; s.s0=(val.reshape(-1,s.J*s.d)@s.A.T+s.lift); s.s0=s.s0[0] if len(s.s0)==1 else s.s0
    def solve(s,r=None,load=None,f0=None,its=60,tol=1e-9):
        """all load cases at once -> State, or None when something loaded hangs loose. Newton on flow and potential together (as in Todini and Pilati)"""
        r=s.r if r is None else r; on=np.isfinite(r); A=s.Af[on]; R=r[on]; q=(s.load if load is None else load).reshape(len(s.load if load is None else load),-1)[:,s.free]; L=len(q); S0=s.s0[...,on]; s.solves+=L if not s.curve.straight else 1; T=s.r.dtype
        if s.curve.straight:
            K=(A.T/R)@A; K[np.diag_indices_from(K)]+=s.soil/np.median(np.abs(R))
            try: Ki=np.linalg.inv(K)
            except np.linalg.LinAlgError: return None
            if not np.all(np.isfinite(Ki)): return None
            u=(-q-(S0/R)@A)@Ki; f=(u@A.T+S0)/R; return State(s,r,on,u,f,np.broadcast_to(1/R,f.shape),[Ki]*L)
        f=np.where(np.abs(f0[:,on])>0,f0[:,on],1e-3) if f0 is not None else np.ones((L,len(R)))*np.maximum(np.abs(q).sum(1,keepdims=True)/max(np.sqrt(len(R)),1),1e-6)
        n=len(s.free); te,ti,tc=s.ties(); at=(np.arange(L)[:,None]*n*n+ti).ravel()
        for it in range(its):
            c,dc=s.curve(f,on); g=1/(R*dc); G=np.zeros((L,s.E)); G[:,on]=g; K=np.bincount(at,(G[:,te]*tc).ravel(),L*n*n).reshape(L,n,n)
            K[:,np.arange(K.shape[1]),np.arange(K.shape[1])]+=s.soil*np.median(np.abs(g),1)[:,None]
            e=f-g*(R*c-S0)
            try: u=np.linalg.solve(K,(-q-e@A)[...,None])[...,0]
            except np.linalg.LinAlgError: return None
            fn=e+g*(u@A.T); m=np.abs(fn-f).max(); f=fn
            if not np.isfinite(m) or np.abs(u).max()>1e12: return None
            if m<tol*max(np.abs(q).max(),1e-12): break
        else:
            if s.calm and m>1e-2*max(np.abs(q).max(),1e-12): return None # it never came to rest
        try: Kis=np.linalg.inv(K)
        except np.linalg.LinAlgError: return None
        c,dc=s.curve(f,on); return State(s,r,on,u,f,1/(R*dc),list(Kis))
class State:
    """a solved whole, which can be asked further questions: what would a small push do?"""
    def __init__(s,w,r,on,u,f,k,Ki): s.w,s.r,s.on,s.uf,s.Ki=w,r,on,u,Ki; s.L=len(u); s.f=np.zeros((s.L,w.E),u.dtype); s.f[:,on]=f;  s.k=np.zeros((s.L,w.E),u.dtype); s.k[:,on]=k; s.u=np.broadcast_to(w.val.reshape(-1,w.J*w.d),(s.L,w.J*w.d)).copy(); s.u[:,w.free]=u; s.s=u@w.Af.T+w.s0
    def push(s,l,Q): """answer of the whole (case l) to small unit pushes Q (many, free places)"""; return Q@s.Ki[l]
    def echo(s,l,rows=None): """how a push across one part is felt across every other: (parts, parts)"""; A=s.w.Af if rows is None else s.w.Af[rows]; return A@s.Ki[l]@s.w.Af.T
    def stands(s):
        """does every joint still in use hold by itself (nothing left as a mechanism)?"""
        w=s.w; A=w.Af[s.on]; use=np.any(np.abs(A)>0,0); K=(A[:,use].T*np.abs(s.k[0,s.on]))@A[:,use]; e=np.linalg.eigvalsh((K+K.conj().T)/2) if use.any() else np.array([1.]); return bool(e[0]>1e-7*e[-1]) and not np.any(np.abs(w.load.reshape(s.L,-1)[:,w.free][:,~use])>0)
