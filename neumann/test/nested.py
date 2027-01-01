"""Formulas other people set for each other (Nguyen, Livermore, Keijzer, Korns, Vladislavleva, Jin, Neat, Constant, Poly ... as collected in github.com/dso-org/deep-symbolic-optimization, BSD-3): sums, products and words put into each other, without units or physics.
python3 test/nested.py A|B|AB out.json [scatter: share of the answers' spread] [knowledge folder] [seconds]
1,000 rows drawn evenly from each formula's own range (the sets themselves use fewer). A is looked at while NEUMANN is made, B stays shut until a version is frozen. right: a formula alone that gives fresh rows to 1e-9 of their variance without scatter, and to a tenth of the scatter's variance with it."""
import sys,os,csv,json,time,hashlib,signal,re,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; F=os.environ.get("NESTED","/home/claude/ext/deep-symbolic-optimization/dso/dso/task/regression/benchmarks.csv")
ENV={k:getattr(np,k) for k in("sin","cos","tan","exp","log","sqrt","tanh","abs")}|dict(pow=np.power,pi=np.pi,div=np.divide,arcsin=np.arcsin,n2=lambda x:x*x,sinh=np.sinh,cosh=np.cosh)
def problems(half):
    o=[]; seen=set()
    for r in csv.DictReader(open(F)):
        e=r["expression"]; k=re.sub(r"\s","",e)
        if k in seen or "harmonic" in k or r["name"].startswith("Livermore2") and int(hashlib.sha256(r["name"].encode()).hexdigest(),16)%4: continue # a quarter of the 150 random ones
        seen.add(k); o.append(dict(name=r["name"],e=e,d=int(r["variables"]),spec=json.loads(r["train_spec"]),half="AB"[int(hashlib.sha256(("nested "+k).encode()).hexdigest(),16)%2]))
    return [p for p in o if p["half"] in half]
def rows(p,n,g):
    X=[]
    for j in range(p["d"]): s=p["spec"].get("all") or p["spec"][f"x{j+1}"]; a,b=next(iter(s.values()))[:2]; X.append(g.uniform(a,b,3*n))
    X=np.stack(X,1); Y=eval(p["e"],ENV,{f"x{j+1}":X[:,j] for j in range(p["d"])})*np.ones(len(X)); k=np.flatnonzero(np.isfinite(Y)&(np.abs(Y)<1e12))[:n]; return X[k],Y[k]
class Late(Exception): pass
def late(*a): raise Late()
if __name__=="__main__":
    from neumann import Neumann; from store import value; a=sys.argv[1:]; sc=float(a[2]) if len(a)>2 else 0.; home=a[3] if len(a)>3 else ""; sec=float(a[4]) if len(a)>4 else 20.; O=[]; signal.signal(signal.SIGALRM,late); os.environ.get("KEEP") and os.makedirs(home,exist_ok=True); n=Neumann(home)
    KEEP=bool(os.environ.get("KEEP")) # it lives on them: what is understood is kept, in the folder
    for p in problems(a[0]):
        g=np.random.default_rng(int(hashlib.sha256(p["name"].encode()).hexdigest()[:8],16)); X,Y=rows(p,1000,g); XT,YT=rows(p,1000,g); v=np.var(YT); Z=Y+sc*Y.std()*g.normal(size=len(Y)); q=time.process_time(); signal.alarm(int(8*sec)); e=None; law=False
        try: r=n.see(X,Z,[f"{p['name']} {j+1}" if os.environ.get("NAMED") else f"q{j+1}" for j in range(p["d"])],sec=sec,frm=p["name"],keep=KEEP); law=bool(r.law); e=r.raw.get("e") if getattr(r,"raw",None) else None; text=r.text
        except Late: text="late"
        except Exception as x: text=repr(x)[:100]
        signal.alarm(0); f=9.
        if e: P=value(XT,e); f=float(np.mean((P-YT)**2)/v) if np.all(np.isfinite(P)) else 9.
        ok=f<(1e-9 if sc==0 else .1*sc*sc); O.append(dict(name=p["name"],true=p["e"],half=p["half"],right=bool(ok),law=law,miss=f,cpu=time.process_time()-q,e=e,text=text)); json.dump(O,open(a[1],"w"),indent=0)
        print(f"{p['name'][:15]:15s} {'right' if ok else '  -  '} {'sure' if law else '    '} {f:.0e} {O[-1]['cpu']:5.1f} s | {p['e'][:80]} || {text}"[:260] if p["half"]=="A" else p["name"],flush=True)
    if KEEP: n.save()
    print(f"{a[0]} scatter {sc}: right {sum(o['right'] for o in O)}/{len(O)}, sure and wrong {sum(o['law'] and not o['right'] for o in O)}, sure and right {sum(o['law'] and o['right'] for o in O)}, {sum(o['cpu'] for o in O):.0f} CPU s")
