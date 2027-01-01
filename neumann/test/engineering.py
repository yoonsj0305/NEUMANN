"""Formulas that engineers use: friction, drag, valves, pumps, heat transfer, packed beds, two-phase flow: the functions of the libraries fluids and ht (Caleb Bell and others, MIT licence), which nobody wrote for a test like this and which have nothing to do with the chemistry of cells.
Each is asked around the example that its own documentation gives: every number of the example that is no count is varied from 0.4 to 2.5 times itself (five at most). Left out: whatever takes another way through its own code from row to row, or looks up a table, or solves something by trial; and what does not depend on all that is asked.
python3 test/engineering.py make     writes a cache. By the hash of the name: dev (looked at while 0.12 is made), life (may be lived), sealed (not looked at before the version is frozen)."""
import sys,os,re,ast,inspect,pkgutil,importlib,pickle,hashlib,math,signal,warnings; warnings.filterwarnings("ignore"); import numpy as np
CACHE=os.environ.get("ENGINEERING","/home/claude/ext/w12/engineering.pkl"); H=lambda s:int(hashlib.sha256(s.encode()).hexdigest(),16); NO=("interp","splev","Spline","tck","quad(","fsolve","brenth","newton","secant","ridder","bisect","fixed_quad","minimize","horner_domain","chebval","ellip","_data","lambertw")
def functions():
    import fluids,ht
    for pk in(fluids,ht):
        for m in pkgutil.iter_modules(pk.__path__):
            if m.name in("numba","vectorized","units","constants","numerics","optional"): continue
            try: M=importlib.import_module(pk.__name__+"."+m.name)
            except Exception: continue
            for k,f in inspect.getmembers(M,inspect.isfunction):
                if f.__module__==M.__name__ and k[0]!="_" and ">>>" in (f.__doc__ or ""): yield pk.__name__+"."+m.name,k,f
def example(k,f):
    for l in re.findall(r">>> (.+)",f.__doc__):
        try: c=ast.parse(l.strip(),mode="eval").body
        except Exception: continue
        if isinstance(c,ast.Call) and getattr(c.func,"id",None)==k:
            try: b=inspect.signature(f).bind(*[ast.literal_eval(a) for a in c.args],**{a.arg:ast.literal_eval(a.value) for a in c.keywords}); return dict(b.arguments)
            except Exception: continue
def table(mod,k,f):
    src=inspect.getsource(f).split('"""')[-1]
    if any(z in src for z in NO): return None
    a=example(k,f)
    if not a: return None
    Q=[q for q,v in a.items() if isinstance(v,float) and not isinstance(v,Still) and v>0][:5]; Q+= [q for q,v in a.items() if isinstance(v,int) and not isinstance(v,bool) and v>20][:5-len(Q)]
    if not Q: return None
    ways=set(); here=[f.__code__]
    def call(x):
        got=[]
        def tr(fr,ev,arg):
            if ev=="call": got.append(("c",fr.f_code.co_name)); return tr
            if ev=="line": got.append((fr.f_code.co_name,fr.f_lineno)); return tr
        sys.settrace(tr)
        try: y=f(**{**a,**dict(zip(Q,map(float,x)))})
        finally: sys.settrace(None)
        ways.add(tuple(dict.fromkeys(got))); 
        if any(any(z.lower() in str(n).lower() for z in("interp","newton","secant","brent","quad","solve","bisect")) for n,_ in got): raise ValueError
        return float(y)
    g=np.random.default_rng(H(k)%2**32); m=np.array([float(a[q]) for q in Q]); X=m*g.uniform(.4,2.5,(60,len(Q)))
    y=np.array([call(x) for x in X])
    if len(ways)>1 or not np.all(np.isfinite(y)) or np.std(y)<1e-3*np.abs(y).max() or np.abs(y).max()>1e4*np.median(np.abs(y)): return None
    for i in range(len(Q)):
        Z=X.copy(); Z[:,i]=g.permutation(Z[:,i]); z=np.array([call(x) for x in Z])
        if np.std(z-y)<.02*np.std(y): Q_=[q for q in Q if q!=Q[i]]; return None if not Q_ else ("less",Q[i])
    return dict(id=f"eng {mod}.{k}",mod=mod,f=k,a={q:(float(v) if isinstance(v,Still) else v) for q,v in a.items()},Q=Q,d=len(Q),e=f"{mod}.{k}({', '.join(Q)})",sig=tuple(np.round(y/np.median(np.abs(y)),9)))
def make():
    def late(*_): raise TimeoutError
    signal.signal(signal.SIGALRM,late); O=[]; n=0
    for mod,k,f in functions():
        n+=1; signal.alarm(20)
        try:
            p=table(mod,k,f)
            if isinstance(p,tuple): # what does not matter is held still
                ex=example(k,f); no={p[1]}; 
                for _ in range(4):
                    g=lambda *a,**kw:f(*a,**kw); ex2={q:(v if q not in no else (int(v) if 0 else v)) for q,v in ex.items()}; p=again(mod,k,f,ex2,no)
                    if not isinstance(p,tuple): break
                    no.add(p[1])
                else: p=None
        except Exception: p=None
        signal.alarm(0)
        if p and not any(q["d"]==p["d"] and np.allclose(q["sig"],p["sig"],rtol=1e-6) for q in O if len(q["sig"])==len(p["sig"])): O.append(p)
    for p in O: h=H("eng "+p["id"])%10; p["part"]="dev" if h<2 else "life" if h<4 else "sealed"; p.pop("sig")
    os.makedirs(os.path.dirname(CACHE),exist_ok=True); pickle.dump(O,open(CACHE,"wb")); print(n,"functions ->",len(O),{w:sum(p["part"]==w for p in O) for w in("dev","life","sealed")})
def again(mod,k,f,ex,no):
    global example; old=example
    try: example=lambda k_,f_:{q:(v if q not in no else Still(v)) for q,v in ex.items()}; return table(mod,k,f)
    finally: example=old
class Still(float): pass # a number that is there but is not asked about
def load(part): return [p for p in pickle.load(open(CACHE,"rb")) if p["part"]==part]
def rows(p,n=400,sc=.01,again=0):
    f=getattr(importlib.import_module(p["mod"]),p["f"]); g=np.random.default_rng((H(p["id"])+again)%2**32); m=np.array([float(p["a"][q]) for q in p["Q"]]); X=m*g.uniform(.4,2.5,(n,len(m))); y=np.array([float(f(**{**p["a"],**dict(zip(p["Q"],map(float,x)))})) for x in X]); return X,y+sc*np.std(y)*g.normal(size=n),y
if __name__=="__main__": make()
