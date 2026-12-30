"""SRSD-Feynman (Matsubara et al., github.com/omron-sinicx/srsd-benchmark): rows made by its own generator from its own equations and ranges.
python3 test/feynman.py A|B|AB out.json [knowledge folder] [seconds] [scatter] [dummy]
A is looked at while NEUMANN is made; B stays shut until a version is frozen (the halves are drawn by the names' hash, level by level).
Accurate: R2 > 0.999 on its 1,000 test rows. With scatter (a share of the answers' root mean square, added to them) the numbers need only be right to that share. Law: a formula alone, that is right to 1e-9 of each answer on fresh rows of the same ranges and of ranges three times as wide (up to one scale or one shift, as the benchmark's own rule allows).
Whole: and it stays right when each quantity is made up to 10^32 times larger or smaller, so that a term too small to matter in these ranges may not be missing. This is what is counted as "the equation"."""
import sys,os,json,re,time,types,hashlib,zlib
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); REPO=os.environ.get("SRSD","/home/claude/feyn/srsd-benchmark")
import numpy as np
def problems(half):
    for m in("graphviz","torchdistill","torchdistill.common"): sys.modules.setdefault(m,types.ModuleType(m))
    for m,f in(("file_util","make_parent_dirs"),("yaml_util","load_yaml_file")): q=types.ModuleType("torchdistill.common."+m); setattr(q,f,None); sys.modules["torchdistill.common."+m]=q
    sys.path.append(REPO); from datasets.registry import get_eq_obj; import datasets.feynman; O=[]
    for lv in("easy","medium","hard"):
        K=re.findall(r"^(\w+):\s*$",open(f"{REPO}/configs/datasets/feynman/{lv}_set.yaml").read(),re.M); K.sort(key=lambda k:hashlib.md5(k.encode()).hexdigest()); h=(len(K)+1)//2
        O+=[(lv,k,get_eq_obj(k)) for k in sorted((K[:h] if "A" in half else [])+(K[h:] if "B" in half else []))]
    return O
def wide(q,w=3.):
    for s in q.sampling_objs:
        if type(s).__name__=="IntegerSampling": s.max_value=int(s.max_value*w)
        else: s.max_value*=w; s.min_value/=w
def same(P,D,rough=0.):
    with np.errstate(all="ignore"): p=np.asarray(P(D[:,:-1]),float); y=D[:,-1]
    if p.shape!=y.shape or not np.isfinite(p).all(): return 9e9
    if rough: return float(np.quantile(np.abs(p-y)/(rough+3*np.abs(y)),.98)) # with scatter: as a share of what the scatter was measured by
    off=lambda p:float(np.quantile(np.abs(p-y)/(np.abs(y)+1e-300),.99)); r=np.median(p/y); d=np.median(y-p); return min(off(p),off(p/r) if r else 9e9,off(p+d))
def plainly(e,X):
    """the found formula worked out without NEUMANN's own engine, whose sizes end at e^60"""
    st=[]; one=dict(sq=lambda a:a*a,cube=lambda a:a**3,sqrt=lambda a:np.sqrt(np.abs(a)),exp=np.exp,log=lambda a:np.log(np.abs(a)),sin=np.sin,cos=np.cos,tanh=np.tanh,abs=np.abs,inv=lambda a:1/a)
    for t in e.split():
        if t[0]=="x" and t[1:].isdigit(): st.append(X[:,int(t[1:])])
        elif t in one: st[-1]=one[t](st[-1])
        elif t in("+","*","^","-","/"): b=st.pop(); a=st.pop(); st.append(a+b if t=="+" else a*b if t=="*" else a-b if t=="-" else a/b if t=="/" else np.abs(a)**b)
        else: st.append(np.full(len(X),float(t)))
    return st[0]
def back(Z,F,at): R=F[:len(Z),:-1].copy(); R[:,at]=Z; return R
def whole(P,q,F,tol=1e-2):
    """the first place, far outside, where the answer leaves the equation; None if it never does (places where the equation itself cannot be computed are passed over)"""
    f=lambda Z:np.asarray(q.eq_func([Z[:,j] for j in range(Z.shape[1])]),float); X=F[:200,:-1]
    with np.errstate(all="ignore"):
        y=F[:200,-1]; p=np.asarray(P(X),float); r=np.median(p/y); r=1. if abs(r-1)<1e-5 or not np.isfinite(r) else r; d=0. if r!=1 or np.median(np.abs(p-y)/np.abs(y))<1e-5 else float(np.median(p-y))
        for j in range(X.shape[1]):
            for k in (1,2,4,8,16,32):
                for g in (k,-k) if k<16 else (k,):
                    Z=X.copy(); Z[:,j]*=10.**g; t=f(Z); u=f(Z*(1+1e-9*np.sin(np.arange(Z.size).reshape(Z.shape)))); ok=np.isfinite(t)&np.isfinite(u)&(np.abs(t)>1e-250)&(np.abs(t)<1e250)&(np.abs(u/t-1)<1e-4)
                    if ok.sum()<20: continue
                    p=np.asarray(P(Z),float)[ok]; e=np.abs((p-d)/r/t[ok]-1); e=np.where(np.isfinite(e),e,9.)
                    if np.median(e)>tol: return f"x{j} times 1e{g}"
    return None
if __name__=="__main__":
    half,out=sys.argv[1:3]; home=sys.argv[3] if len(sys.argv)>3 else ""; sec=float(sys.argv[4]) if len(sys.argv)>4 else 20.; scatter=float(sys.argv[5]) if len(sys.argv)>5 else 0.; dummy=len(sys.argv)>6; O=[]
    from neumann import Neumann; n=Neumann(home)
    for lv,k,q in problems(half)[int(os.environ.get("PART",0))::2 if "PART" in os.environ else 1]:
        np.random.seed(zlib.crc32(k.encode())%2**31); D=q.create_dataset(10000); F=q.create_dataset(1000); eq=str(q.sympy_eq.evalf(4))
        try: wide(q); W=q.create_dataset(1000)
        except Exception: W=F
        r=np.random.default_rng(5); extra=[]
        if dummy:
            for _ in range(int(r.integers(1,4))): # one to three columns that have nothing to do with it, as the benchmark mixes them in
                e=int(r.integers(-32,33)); g=r.random()<.5; mk=lambda m:10**r.uniform(e-1,e+1,m)*(np.where(r.random(m)<.5,-1,1) if g else 1); at=int(r.integers(0,D.shape[1])); D,F,W=(np.insert(A,at,mk(len(A)),axis=1) for A in(D,F,W)); extra=[i+(i>=at) for i in extra]+[at]
        T,E=D[:8000],D[9000:]; Y=T[:,-1].copy(); Y=Y+scatter*np.sqrt(np.mean(Y**2))*r.normal(size=len(Y)); t=time.process_time()
        try: a=n.see(T[:,:-1],Y,[f"x{i}" for i in range(D.shape[1]-1)],frm=k,sec=sec); cpu=time.process_time()-t; P=a; text=a.text; law=bool(a.law); how=list(a.how)
        except Exception as e: cpu=time.process_time()-t; P=lambda X:np.full(len(X),np.nan); text=repr(e)[:200]; law=False; how=["failed"]
        with np.errstate(all="ignore"): p=np.asarray(P(E[:,:-1]),float); r2=float(1-np.mean((p-E[:,-1])**2)/np.var(E[:,-1])) if np.isfinite(p).all() else -9.
        m_=float(np.sqrt(np.mean(T[:,-1]**2))) if scatter else 0.; s,w=same(P,F,m_),same(P,W,m_); tol=max(1e-9,scatter); clean=not re.search(r"F\d+\(|look",text); o=dict(level=lv,key=k,eq=eq,r2=r2,off=s,off_wide=w,law=law,fits=bool(clean and s<tol and w<10*tol),leaves=None,rough=scatter>0,found=False,cpu=cpu,text=text[:300],how=[str(h)[:100] for h in how][:6])
        if o["fits"]: at=[i for i in range(F.shape[1]-1) if i not in extra]; o["leaves"]=whole(lambda Z:(plainly(P.raw['e'],back(Z,F,at))),q,F[:,at+[F.shape[1]-1]],max(1e-2,30*scatter)); o["found"]=o["leaves"] is None
        O.append(o); json.dump(O,open(out,"w"),indent=0)
        print(f"{lv:6s} {k[7:]:16s} {'LAW ' if o['found'] else 'here' if o['fits'] else 'said' if law else '    '} R2 {r2:9.6f} off {s:.0e} wide {w:.0e} {cpu:5.1f} s {o['leaves'] or ''} | {eq[:70]} | {text[:110]}",flush=True)
    for lv in("easy","medium","hard",""):
        L=[o for o in O if lv in o["level"]]
        if L: print(f"{lv or 'all':6s} {len(L)}: R2>0.999 {sum(o['r2']>.999 for o in L)}, right in and around its ranges {sum(o['fits'] for o in L)}, the equation {sum(o['found'] for o in L)}, called a law but wrong {sum(o['law'] and not o['fits'] for o in L)}, CPU {sum(o['cpu'] for o in L):.0f} s")
