"""Which parts of the program does a life actually use? Every function that is written is listed; those that nothing called while demo.py ran, and a few more doors were opened, are not alive. python3 test/used.py out.json"""
import sys,os,ast,json,io,contextlib,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); N=os.path.abspath(T_+"/.."); sys.path[:0]=[N,T_]
import numpy as np; hit={}
def prof(fr,ev,arg):
    if ev=="call":
        c=fr.f_code
        if c.co_filename.startswith(T_+"/..") or c.co_filename.startswith(N): k=(os.path.basename(c.co_filename),c.co_firstlineno); hit[k]=hit.get(k,0)+1
def written():
    o={}
    for f in sorted(os.listdir(N)):
        if not f.endswith(".py"): continue
        def go(b,pre):
            for n in b:
                if isinstance(n,ast.FunctionDef): o[f,min([n.lineno]+[d.lineno for d in n.decorator_list])]=pre+n.name
                if isinstance(n,ast.ClassDef): go(n.body,n.name+".")
        go(ast.parse(open(f"{N}/{f}").read()).body,"")
    return o
def more():
    from neumann import Neumann; from scipy.integrate import solve_ivp; import bench; n=Neumann(""); r=np.random.default_rng(0); print(n.rethink(bench.P["ten"](),1.)); print(n.know())
    x=np.repeat(np.linspace(1,9,12),4); g=np.tile(np.arange(4),12); n.see(x,(1+g)*x/(2+x)*(1+.01*r.normal(size=48)),["dose"],group=g); X=r.uniform(1,5,(40,3)); n.see(X,X[:,0]*X[:,1]/X[:,2]*(1+.02*r.normal(size=40)),["a","b","c"]); X=r.uniform(.5,3,(800,2)); n.see(X,np.sin(X[:,0]*X[:,1])+np.log(X[:,0]+X[:,1]**2)*np.sqrt(X[:,1]),["a","b"])
    t=np.linspace(0,20,600); f=lambda t,u:[u[1],-np.sin(u[0])-.1*u[1]]; U=solve_ivp(f,(0,20),[1.,0],t_eval=t,rtol=1e-11,atol=1e-12).y.T; n.record(t,U,["angle","speed"]); n.sleep(most=20.)
if __name__=="__main__":
    W=written(); out=io.StringIO(); sys.argv=["demo.py"]
    for what in (lambda:exec(compile(open(N+"/demo.py").read(),N+"/demo.py","exec"),{"__file__":N+"/demo.py","__name__":"demo"}),more):
        sys.setprofile(prof)
        try:
            with contextlib.redirect_stdout(out): what()
        except Exception as e: sys.setprofile(None); print("stopped:",repr(e)[:200])
        sys.setprofile(None)
    F={}; dead=[]
    for k,name in W.items(): F.setdefault(k[0],[0,0]); F[k[0]][0]+=1; F[k[0]][1]+=k in hit; dead+=[f"{k[0]}:{name}"] if k not in hit else []
    json.dump(dict(files=F,dead=dead),open(sys.argv[1] if len(sys.argv)>1 else "/tmp/used.json","w"),indent=0); print({f:f"{b}/{a}" for f,(a,b) in F.items()}); print(len(W),"written,",len(W)-len(dead),"used"); print(dead)
