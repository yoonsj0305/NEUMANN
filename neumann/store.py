"""What NEUMANN knows, in one place and one form. A principle says something that can be carried out, where it was seen to hold, how often it held and failed, and what it cost to find.
Curves are kept without their clothes: stretched, turned over, raised or multiplied by a power it is still the same curve, so a thousand laws leave a few dozen curves. Finding the right one does not take longer because there are more of them (bank)."""
import os,json,time,math,re,numpy as np
from eye import *
from core import value,fit,search,tree,post,say
OPS="sq cube sqrt exp log sin cos tanh abs inv".split()
POWERS=(1.,-1.,2.,-2.,.5,-.5); OUT=(0,1,-1,2,-2,.5,-.5,3,-3,-4,-5,4)
def nmse(a,b): return float(np.mean((a-b)**2)/(np.var(b)+1e-300))
def put(e,arg): return " ".join(arg if t=="x0" else t for t in e.split())
class Store:
    def __init__(s,path=None): 
        s.path=path; s.curves=[dict(e=e,on=True,held=1,failed=0,born=0,seen=[],lo=0.,hi=9.,cost=0.) for e in("x0","x0 log")]; s.laws={}; s.facts={}; s.log=[]
        if path and os.path.exists(path): d=json.load(open(path)); s.curves,s.laws,s.facts,s.log=d["curves"],d["laws"],d["facts"],d["log"]
    def save(s): 
        if s.path: json.dump(dict(curves=s.curves,laws=s.laws,facts=s.facts,log=s.log[-500:]),open(s.path,"w"))
    def active(s): return [c for c in s.curves if c["on"]]
    # ------------------------------------------------------------ is it one I know?
    def recognise(s,q,A,tol,wide=True,top=3,only=None):
        """-> [(miss, formula of q, which curve)], the plainest first. wide: the answer may carry a power of q in front"""
        o=np.argsort(q); o=o[np.linspace(0,len(o)-1,min(48,len(o))).astype(int)]; x,y=q[o],A[o]; one=np.all(x>0); vy=np.var(y)+1e-300; out=[]; sx=np.exp(np.mean(np.log(np.abs(x)+1e-300))); P=[p for p in POWERS if one or p in(1.,2.,-1.) and np.all(x!=0) or p in(1.,2.)]; a=np.geomspace(1e-3,1e3,31); X=np.concatenate([a[:,None]*(np.abs(x)/sx)**p*(np.sign(x) if p%2==1 else 1) for p in P]); ms=OUT if wide and np.all(x!=0) else (0,)
        for c in (s.active() if only is None else only):
            h=value(X.reshape(-1,1),c["e"]).reshape(X.shape); ok=np.all(np.isfinite(h),1); best=[]
            for m in ms:
                if m and not one and not float(m).is_integer(): continue
                w=(np.abs(x)/sx)**m*(np.sign(x) if m%2==1 else 1); H=np.where(ok[:,None],h,0)*w; 
                if m==0: Hc=H-H.mean(1,keepdims=True); yc=y-y.mean(); n=(Hc*Hc).sum(1); r=1-(Hc@yc)**2/((n+1e-300)*(yc@yc+1e-300)); r=np.where(ok&(n>1e-12*(H*H).sum(1)),r,9); 
                else: n=(H*H).sum(1); r=(y@y-(H@y)**2/(n+1e-300))/(len(y)*vy); r=np.where(ok&(n>0),r,9)
                k=int(np.argmin(r)); best.append((float(r[k])*(1+.2*abs(m)),m,k))
            best.sort()
            for r,m,k in best[:3]:
                if r>.05: break
                p=P[k//len(a)]; al=a[k%len(a)]/sx**p; e=put(c["e"],f"{pw('x0',p)} {float(al)!r} *"); H=value(x[:,None],e)*(1 if m==0 else np.abs(x)**m*(np.sign(x) if m%2==1 else 1)); 
                if m==0: b=np.polyfit(H,y,1); e=f"{e} {float(b[0])!r} * {float(b[1])!r} +"
                else: e=f"{e} {pw('x0',m)} * {float((H@y)/(H@H))!r} *"
                f,e=fit(x[:,None],y,e,60); v=nmse(value(q[:,None],e),A)
                if np.isfinite(v) and v<tol: out.append((v,e,c)); 
                if m==0 and abs(b[1])<1e-3*np.abs(y).max(): # perhaps nothing is added
                    e2=" ".join(e.split()[:-2]); f,e2=fit(x[:,None],y,e2,60); v2=nmse(value(q[:,None],e2),A)
                    if np.isfinite(v2) and v2<max(tol*1e-3,3*v): out.append((v2,e2,c))
        out.sort(key=lambda o:(len(o[1].split()),o[0])); keep=[]
        for o_ in out:
            if not any(o_[0]>.1*k[0] and len(k[1].split())<=len(o_[1].split()) for k in keep): keep.append(o_)
        return sorted(keep,key=lambda o:math.log10(o[0]+1e-25)*(1 if tol<1e-9 else .3)+.12*len(o[1].split()))[:top]
    # ------------------------------------------------------------ is the whole law one I know, under other names and in other units?
    def recall(s,e,X,Y,few,hi,exact,led=None):
        """e: the stretches seen. Laws with the same pattern lie in one drawer; there only the scales are open -> (miss, formula, entry)"""
        t=time.process_time(); key,P=pattern(e); d=X.shape[1]; best=None; vy=np.var(Y[hi])+1e-300
        for L in sorted([l for l in s.laws.get(key,[]) if l["on"]],key=lambda l:-l["held"])[:12]:
            for m in matches(np.array(L["pattern"]),P): # quantity i of the known law is quantity m[i] here
                f=L["free"]; Z=X[few]; g=[1.,.1,10.,.01,100.] if len(f)==1 else [1.,.1,10.] if len(f)==2 else [1.]; import itertools
                body=" ".join(f"x{m[int(t_[1:])]}" if t_[0]=="x" and t_[1:].isdigit() else t_ for t_ in L["e"].split()); S=np.array([np.median(np.abs(X[few][:,m[j]]))/L["size"][j] for j in range(d)])
                for a in itertools.product(g,repeat=len(f)):
                    b=body
                    for j,q in zip(f,a): b=" ".join(f"x{m[j]} {float(q/S[j])!r} *" if t_==f"x{m[j]}" else t_ for t_ in b.split())
                    v=value(Z,b); 
                    if not np.all(np.isfinite(v)) or not np.any(v): continue
                    c=(v@Y[few])/(v@v); r,b=fit(Z[:120],Y[few][:120],f"{b} {float(c)!r} *",40); w=value(X[hi],b); q=float(np.mean((w-Y[hi])**2)/vy) if np.all(np.isfinite(w)) else 9.
                    if best is None or q<best[0]: best=(q,b,L)
                    if q<exact: break
                if best and best[0]<exact: break
            if best and best[0]<exact: break
        if led is not None and key in s.laws: led.append(("law known" if best and best[0]<exact else "law not the same",time.process_time()-t,0.))
        return best if best and best[0]<exact else None
    def keep(s,e,node,X,frm,cost):
        key,P=pattern(node.lat); D=s.laws.setdefault(key,[]); L=dict(e=e,pattern=P.tolist(),free=[int(j) for j in node.rest],size=[float(v) for v in np.median(np.abs(X),0)],on=True,held=1,failed=0,seen=[frm],cost=float(cost)); D.append(L); return L
    # ------------------------------------------------------------ if not: look for it
    def seek(s,q,A,tol,sec=3.,seed=0,top=3):
        """a formula for one curve, built from plain operations and, first of all, from the curves that have proved most useful"""
        r=np.random.default_rng(seed); n=len(q); i=r.permutation(n)[:min(n,400)]; k=len(i)*2//3; sx=np.sqrt(np.mean(q**2))+1e-300; my,sy=0.,np.std(A)+1e-300; x,y=(q/sx)[:,None],A/sy; parts=[c["e"] for c in sorted(s.active(),key=lambda c:-c["held"])[:8]]
        F,m=search(x[i[:k]],y[i[:k]],x[i[k:]],y[i[k:]],OPS,sec,parts=parts,seed=seed,floor=1e-20 if tol<1e-9 else tol*1e-2); o=[]
        for z in F:
            e=put(z["e"],f"x0 {float(1/sx)!r} *"); f,e=fit(q[:,None],A,f"{e} {float(sy)!r} *",60); v=nmse(value(q[:,None],e),A)
            if v<tol: o.append((v,e,None))
        return sorted(o,key=lambda o:math.log10(o[0]+1e-25)*(1 if tol<1e-9 else .3)+.12*len(o[1].split()))[:top]
    def surface(s,U,A,tol,sec=4.,seed=0):
        """a law of two or more quantities that cannot be taken apart"""
        r=np.random.default_rng(seed); n,k=U.shape; i=r.permutation(n)[:500]; c=330; sx=np.sqrt(np.mean(U**2,0))+1e-300; sy=np.std(A)+1e-300; Z,y=U/sx,A/sy; top=[c_["e"] for c_ in sorted(s.active(),key=lambda c_:-c_["held"])[2:8]]; parts=[re.sub(r"x0",f"x{j}",e) for e in top for j in range(k)]; o=[]; one=np.all(U>0); seeds=[]
        F,m=search(Z[i[:c]],y[i[:c]],Z[i[c:]],y[i[c:]],OPS,sec,seeds=seeds,parts=parts,seed=seed,floor=1e-20,maxl=40)
        for z in F:
            e=" ".join(f"{t} {float(1/sx[int(t[1:])])!r} *" if t[0]=="x" and t[1:].isdigit() else t for t in z["e"].split()); f,e=fit(U[i],A[i],f"{e} {float(sy)!r} *",60); v=nmse(value(U,e),A)
            if v<tol: o.append((v,e,None))
        return sorted(o,key=lambda o:math.log10(o[0]+1e-25)+.12*len(o[1].split()))[:3]
    def read(s,q,A,tol,wide=True,sec=3.,led=None):
        t=time.process_time(); o=s.recognise(q,A,tol,wide); t1=time.process_time()-t; how="known"
        if not o and sec>0: o=s.seek(q,A,tol,sec); how="found"
        if led is not None: led.append((how if o else "unnamed",t1,time.process_time()-t-t1))
        return o,how
    def learn(s,e,lo,hi,frm,cost):
        """keep a curve that proved itself: the one it already is, or a new one"""
        x=np.geomspace(lo,hi,160) if lo>0 else np.linspace(lo,hi,160); y=value(x[:,None],e)
        if not np.all(np.isfinite(y)) or np.std(y)<1e-12*np.abs(y).max(): return None
        o=s.recognise(x,y,1e-13)
        if o: c=o[0][2]; c["held"]+=1; c["seen"]=(c["seen"]+[frm])[-40:]; return c
        from neumann2 import trim; e2=trim(x[:,None],y,e,1.03,1e-22*np.var(y),1.5); y2=value(x[:,None],e2); e=e2 if np.all(np.isfinite(y2)) and nmse(y2,y)<1e-18 else e
        c=dict(e=e,on=True,held=1,failed=0,born=len(s.log),seen=[frm],lo=float(lo),hi=float(hi),cost=float(cost)); s.curves.append(c); return c
