"""python3 operon.py <problem> <seconds> <seed>     a strong existing method (Operon, genetic programming in C++ with fitted numbers) on the same training tables, the same time, one thread"""
from core import *; from pyoperon.sklearn import SymbolicRegressor as S
sets=["add,sub,mul,div,sin,cos,exp,log,square,sqrt,tanh,abs,constant,variable","add,sub,mul,div,sin,cos,exp,log,square,constant,variable"]
def run(X,Y,sec,seed):
    t0=time.process_time(); best=None; k=0; r=np.random.default_rng(seed); q=r.permutation(len(Y)); m=min(1000,len(Y)//4); va=q[:m]; tr=q[m:]
    while (left:=sec-(time.process_time()-t0))>3:
        n=1000 if k%2==0 else len(tr); i=tr[:n]; part=min(left,sec/3)
        m=S(allowed_symbols=sets[k%2],offspring_generator="basic",optimizer_iterations=5,population_size=1000,pool_size=1000,generations=1000000,max_evaluations=10**12,max_length=50,max_depth=10,max_time=int(part),n_threads=1,random_state=seed*100+k,objectives=["mse","length"] if k%3 else ["mse"]); m.fit(X[i],Y[i]); k+=1
        P=[z["tree"] for z in m.pareto_front_] if hasattr(m,"pareto_front_") and m.pareto_front_ else []
        for t in P or [None]:
            f=(lambda A,t=t,m=m:m.evaluate_model(t,A)) if t is not None else m.predict
            try: v=nmse(np.asarray(f(X[va])),Y[va])
            except Exception as e: continue
            if np.isfinite(v) and (best is None or v<best[0]): best=(v,f,m.get_model_string(t,4) if t is not None else m.get_model_string(m.model_,4))
    run.best,run.k=best[0],k; return (lambda A:np.asarray(best[1](A))),best[2],time.process_time()-t0
if __name__=="__main__":
    d,sec,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); o,N,y=official(d); P,tx,cp=run(*o["train"],sec,seed); a,b=[nmse(P(o[t][0]),o[t][1]) for t in("test_id","test_ood")]
    json.dump(dict(problem=d,sec=sec,seed=seed,id=a,ood=b,unseen=run.best,text=tx,cpu=cp,runs=run.k),open(f"run/operon_{d}_{int(sec)}_{seed}.json","w")); print(f"operon {d} seed {seed}: ID {a:.2e} OOD {b:.2e} cpu {cp:.0f} runs {run.k}\n   {tx[:300]}")
