"""Is what all readings agree on true? The nine systems of prototype 3 whose equations are known. python3 behavetest.py <seconds> <seed> [systems]"""
import sys,json; from designtest import *; import behaviour as B
def truth(nm,x,u): 
    f=TRUE[nm][0]; n=len(x); J=np.zeros((n,n))
    for j in range(n): h=1e-5; a=x.copy();b=x.copy();a[j]+=h;b[j]-=h; J[:,j]=(f(a,u)-f(b,u))/(2*h)
    l=np.linalg.eigvals(J); return l
if __name__=="__main__":
    sec,seed=float(sys.argv[1]),int(sys.argv[2]); T=sys.argv[3].replace("_"," ").split(",") if len(sys.argv)>3 else list(TRUE)
    for nm in T:
        t,u,y,clean=record(nm,seed); z=np.zeros(len(t),int); ys=float(np.sqrt((y**2).mean())); M=discover(z,z,t,y,u=u,sec=sec,seed=seed,act=1,laws=LW,maxn=3,maxl=6,log=lambda s:None,frames=(1.,ys)); held,op=B.of(M,0,u); W=DS.World(T=len(t)*.08); W.u=u
        P=true_plant(nm); from scipy.integrate import solve_ivp; f=TRUE[nm][0]; r=solve_ivp(lambda s,x:f(x,np.interp(s,t,u)),(0,t[-1]),TRUE[nm][1],t_eval=t,max_step=.05); xm=r.y.mean(1); l=truth(nm,xm,float(np.quantile(u,.5))); us=np.unique(np.quantile(u,[.1,.5,.9])); end=[solve_ivp(lambda s,x:f(x,v),(0,400),TRUE[nm][1],method="LSODA").y[0,-1] for v in(us.min(),us.max())]
        tc=sorted([-1/a.real for a in l if a.imag>=-1e-9],reverse=True); sw=max([2*np.pi/a.imag for a in l if a.imag>1e-9],default=0.); tr={"settles in":tc[0],"fast part":tc[-1] if len(tc)>1 else None,"swings":"no" if sw==0 else "yes","swings every":sw,"number of holders":len(xm)}; ks=[k for k in held if k.startswith("ends")]+[k for k in op if k.startswith("ends")]; tr.update({f"ends at (input {v:.2g})":e for v,e in zip((us.min(),us.max()),end)})
        o=dict(system=nm,seed=seed,held={k:v for k,v in held.items()},open=op,truth=tr,text=M.text,readings=1+len(M.alt)); json.dump(o,open(f"run/behave_{nm.replace(' ','-')}_{seed}.json","w"),default=float)
        def right(k,v): 
            a=tr.get(k); return None if a is None else (v==a if isinstance(a,(str,int)) else abs(v-a)<=.2*abs(a)+.02)
        print(f"{nm:28s} {1+len(M.alt)} readings, {held['different builds that explain it'][0]} builds | "+"; ".join(f"{k}: {v[0] if isinstance(v[0],(str,int)) else round(v[0],3)} (true {tr.get(k) if isinstance(tr.get(k),(str,int,type(None))) else round(tr[k],3)}{' OK' if right(k,v[0]) else ' WRONG' if right(k,v[0]) is False else ''})" for k,v in held.items() if k!="different builds that explain it")+" | open: "+"; ".join(f"{k} {v if isinstance(v,str) else '%.2g..%.2g'%v}" for k,v in op.items()),flush=True)
