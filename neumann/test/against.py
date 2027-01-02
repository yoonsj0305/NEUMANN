"""Strong methods from outside on the same rows and records: python3 test/against.py tables <rates|physics> <part> <out.json> [CPU seconds each] | records <part> <out.json> [first n]
tables: Operon (genetic programming with least-squares numbers; github.com/heal-research/operon) through its scikit-learn interface, its own operators widened by what these laws may hold; its own choice by description length; it is told how large the scatter is, which NEUMANN is not
records: SINDy (pysindy; E-SINDy of Fasel et al. 2022 where noted) on the same four records NEUMANN's loop asks for at most: here the starts the system comes with and three more drawn around them; every threshold of a wide range tried, the one that foretells the changes in a record kept aside, for its length, is its answer"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np
def operon(X,Y,sec,seed=1,sg=None):
    from pyoperon.sklearn import SymbolicRegressor; t=time.process_time()
    r=SymbolicRegressor(allowed_symbols="add,sub,mul,div,constant,variable,exp,log,sqrt,square,sin,cos",population_size=1000,pool_size=1000,generations=1000000,max_evaluations=int(1e9),max_length=40,max_depth=10,optimizer_iterations=10,objectives=["r2","length"],max_time=max(1,int(round(sec))),n_threads=1,random_state=seed,epsilon=1e-5,uncertainty=[sg] if sg else None); r.fit(X,Y)
    return r.predict,r.get_model_string(r.model_,4),time.process_time()-t
def sindy(p,sc,d):
    import pysindy as ps; from life import lab_; lab=lab_(p,sc); g=np.random.default_rng(0); u=np.asarray(p["U"][0],float); U=[u]
    while len(U)<4: U.append(u*np.exp(g.normal(size=d)*.7))
    t0=time.process_time(); R=[]
    for u in U:
        t,Z=lab(u); R.append((t,Z))
    best=None; libs=[ps.PolynomialLibrary(degree=k) for k in(2,3)]
    f=[lambda x:1/(1+x),lambda x:x/(1+x),lambda x:np.exp(-x),lambda x:np.sin(x),lambda x:np.cos(x)]; libs.append(ps.PolynomialLibrary(degree=2)+ps.CustomLibrary(library_functions=f,function_names=[lambda x:f"1/(1+{x})",lambda x:f"{x}/(1+{x})",lambda x:f"exp(-{x})",lambda x:f"sin({x})",lambda x:f"cos({x})"]))
    for lib in libs:
        for th in np.geomspace(1e-3,1,10):
            for df in (ps.SmoothedFiniteDifference(smoother_kws=dict(window_length=11)),):
                try:
                    m=ps.SINDy(optimizer=ps.STLSQ(threshold=th,normalize_columns=False),feature_library=lib,differentiation_method=df); m.fit([z for _,z in R[:3]],t=[t for t,_ in R[:3]]); k=int(np.count_nonzero(m.coefficients())); t,Z=R[3]; D=np.asarray(m.differentiation_method(Z,t)); v=float(np.mean((m.predict(Z)-D)**2/(np.var(D,0)+1e-300)))
                except Exception: continue
                s=len(t)*d/2*np.log(v+1e-12)+.75*np.log(len(t))*k
                if best is None or s<best[0]: best=(s,m,v)
    return best and best[1],time.process_time()-t0
def rights(p,f):
    o=np.zeros(p["d"])
    for X,D in((p["U"],p["DU"]),(p["V"],p["DV"])):
        v=np.asarray(f(X)); w=np.sqrt(np.mean((v-D)**2,0)/(np.var(D,0)+1e-6*np.mean(D**2,0)+1e-300)); o=np.maximum(o,np.where(np.isfinite(w),w,9.))
    return o
if __name__=="__main__":
    w=sys.argv[1]; O=[]
    if w=="tables":
        m=__import__(sys.argv[2]); sec=float(sys.argv[5]) if len(sys.argv)>5 else 10.
        for p in m.load(sys.argv[3]):
            X,Z,Y_=m.rows(p,int(os.environ.get("ROWS",400))); XT,_,YT=m.rows(p,1000,0.,1)
            try: P,e,cpu=operon(X,Z,sec,1,.01*float(np.std(Y_))); q=P(XT); f=float(np.mean((q-YT)**2)/np.var(YT)) if np.all(np.isfinite(q)) else 9e9
            except Exception as x: f,e,cpu=9e9,repr(x),0.
            O.append(dict(id=p["id"],ok=f<1e-5,near=f<1e-4,law=True,off=f,cpu=cpu,e=e)); json.dump(dict(R=O),open(sys.argv[4],"w"))
        print("operon",*sys.argv[2:4],len(O),"right",sum(o["ok"] for o in O),"near",sum(o["near"] for o in O),"cpu",round(sum(o["cpu"] for o in O)))
    if w=="records":
        import others; from neumann import spoken; Q=others.load("sealed10")[150:] if sys.argv[2]=="last71" else others.load(sys.argv[2]); Q=Q[:int(sys.argv[4])] if len(sys.argv)>4 else Q; sc=.002 if sys.argv[2].endswith("10") or sys.argv[2]=="last71" else .01
        for p in Q:
            try: f,cpu=sindy(p,sc,p["d"]); off=rights(p,f.predict) if f is not None else [9.]
            except Exception as x: off,cpu=[9.],0.; print(repr(x)[:100])
            O.append(dict(id=p["id"],ok=bool(max(off)<.03),near=bool(max(off)<.1),law=True,off=float(max(off)),cpu=cpu)); json.dump(dict(R=O),open(sys.argv[3],"w"),default=float)
        print("sindy",sys.argv[2],len(O),"right",sum(o["ok"] for o in O),"within a tenth",sum(o["near"] for o in O),"cpu",round(sum(o["cpu"] for o in O)))
