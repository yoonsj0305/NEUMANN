"""ODEBench (d'Ascoli et al., github.com/sdascoli/odeformer, MIT): 63 systems other people chose, each seen once: 150 numbers in time from its first start.
python3 test/odebench.py A|B|AB out.json [scatter: a share of each number, as they do it] [share of the rows taken away] [knowledge folder] [seconds]
A is looked at while NEUMANN is made; B stays shut until a version is frozen (drawn by a hash of its number, dimension by dimension).
retold, foretold: their own measure, R2 > 0.9 against the record without scatter, from the same start and from the second start, which was never seen. right: what drives each quantity is right on both paths, to 1e-3 of its spread without scatter and to 3e-2 with it."""
import sys,os,json,time,hashlib,signal,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; from scipy.integrate import solve_ivp
F=os.environ.get("ODEBENCH","/home/claude/ext/odeformer/odeformer/odebench/strogatz_extended.json")
def problems(half):
    P=json.load(open(F)); o=[]
    for d in(1,2,3,4):
        Q=sorted([p for p in P if p["dim"]==d],key=lambda p:hashlib.sha256(f"ode {p['id']}".encode()).hexdigest()); h=(len(Q)+(d%2))//2; o+=[dict(p,half="A") for p in Q[:h]]+[dict(p,half="B") for p in Q[h:]]
    return [p for p in o if p["half"] in half]
def field(p):
    env={k:getattr(np,k) for k in("sin","cos","tan","exp","log","sqrt","abs","tanh","sign")}; env.update(cot=lambda x:1/np.tan(x),Abs=np.abs,pi=np.pi,E=np.e); c=[compile(e.replace("^","**"),"e","eval") for e in p["substituted"][0]]
    return lambda t,u:np.array([eval(q,env,{f"x_{i}":u[i] for i in range(len(u))})*np.ones_like(u[0]) for q in c],float)
def run(f,u0,t):
    n=[0]
    def g(t_,u):
        n[0]+=1
        if n[0]>60000: raise OverflowError
        return f(t_,u)
    try: r=solve_ivp(g,(t[0],t[-1]),u0,t_eval=t,rtol=1e-9,atol=1e-10); return r.y.T if r.y.shape[1]==len(t) else None
    except Exception: return None
def r2(p,y): # as they weigh it: every quantity by its spread
    return -9. if p is None or not np.all(np.isfinite(p)) else 1-float(((p-y)**2).sum()/(((y-y.mean(0))**2).sum()+1e-300))
class Late(Exception): pass
def late(*a): raise Late()
def main(half,out,scatter=0.,gone=0.,home="",sec=20.):
    from neumann import Neumann; n=Neumann(home); O=[]; signal.signal(signal.SIGALRM,late)
    for p in problems(half):
        f=field(p); t=np.linspace(0,10,150); U=[run(f,np.array(u,float),t) for u in p["init"]]; g=np.random.default_rng(p["id"]); Z=U[0]*(1+scatter*g.normal(size=U[0].shape)); k=np.sort(g.permutation(150)[:int(150*(1-gone))]); q=time.process_time(); signal.alarm(int(12*sec)); d=p["dim"]; A=None
        try: A,e=n.record(t[k],Z[k],[f"u{i+1}" for i in range(d)],sec=sec,frm=f"system {p['id']}",keep="KEEP" in os.environ)
        except Late: e=9.
        except Exception as x: e=9.; print("  broke:",repr(x)[:200])
        signal.alarm(0); cpu=time.process_time()-q; o=dict(id=p["id"],dim=d,half=p["half"],what=p["eq_description"],true=p["eq"],cpu=cpu,law=False,retold=-9.,foretold=-9.,off=9.,text=[])
        if A:
            def h(t_,u): return np.array([float(a(u[None])[0]) for a in A.values()])
            signal.alarm(120)
            try: P=[run(h,u[0],t) for u in U]
            except Late: P=[None,None]
            signal.alarm(0); V=np.concatenate(U); D=f(0,V.T).T; W=np.stack([a(V) for a in A.values()],1); off=float(np.sqrt(np.max(np.mean((W-D)**2,0)/(np.var(D,0)+1e-300)))) if np.all(np.isfinite(W)) else 9.; o.update(law=all(a.law for a in A.values()),retold=r2(P[0],U[0]),foretold=r2(P[1],U[1]),off=off,text=[a.text[:200] for a in A.values()])
        o["right"]=o["off"]<(3e-2 if scatter else 1e-3); O.append(o); json.dump(O,open(out,"w"),indent=0); print(f"{p['id']:3d} d{d} {p['eq_description'][:34]:34s} {'right' if o['right'] else '  -  '} {'sure' if o['law'] else '    '} retold {o['retold']:6.3f} foretold {o['foretold']:6.3f} off {o['off']:.0e} {cpu:5.1f} s | {p['eq'][:70]} || {o['text']}"[:420] if p["half"]=="A" else f"{p['id']}",flush=True)
    N=len(O); print(f"{half} scatter {scatter} gone {gone}: right {sum(o['right'] for o in O)}/{N}, sure and wrong {sum(o['law'] and not o['right'] for o in O)}, sure and right {sum(o['law'] and o['right'] for o in O)}, retold {sum(o['retold']>.9 for o in O)}, foretold {sum(o['foretold']>.9 for o in O)}, both {sum(o['foretold']>.9 and o['retold']>.9 for o in O)}, {sum(o['cpu'] for o in O):.0f} CPU s")
if __name__=="__main__": a=sys.argv[1:]; main(a[0],a[1],float(a[2]) if len(a)>2 else 0.,float(a[3]) if len(a)>3 else 0.,a[4] if len(a)>4 else "",float(a[5]) if len(a)>5 else 20.)
