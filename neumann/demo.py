"""One NEUMANN, one life of a few minutes, starting with nothing: python3 demo.py   (networks need the Python in NETPY, see README)"""
import sys,os,time,warnings; warnings.filterwarnings("ignore"); H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+"/test"]
import numpy as np; from neumann import Neumann; from scipy.integrate import solve_ivp
n=Neumann(""); r=np.random.default_rng(1); T0=time.process_time(); quiet=lambda *a:None
def show(what,a,more=""): print(f"\n■ {what}\n  {a.text[:170]}\n  {a.unit.format(a.miss)}; {', '.join(a.how[:4]) or '-'}; {a.cpu:.2f} CPU s{more}",flush=True)
X=np.stack([r.uniform(a,b,600) for a,b in((70,140),(.05,.9),(2,500),(100,1000))],1); C,L,q,d=X.T
show("a plumber's table: smoothness, length (km), flow (l/s), bore (mm) -> loss (cm)",n.see(X,10.667*(L*1e3)*(q/1e3)**1.852/(C**1.852*(d/1e3)**4.871)*100,["smooth","length","flow","bore"],frm="a plumber's table"))
X=np.stack([r.uniform(a,b,600) for a,b in((5,50),(.1,4),(1,2),(3,5),(2,3))],1); p,o,a,b,s=X.T
show("a thick pipe: pressure in, out, radius in, out, where -> stress",n.see(X,(p*a*a-o*b*b)/(b*b-a*a)+a*a*b*b*(p-o)/(s*s*(b*b-a*a)),["p_in","p_out","r_in","r_out","r"],frm="thick pipe"))
f=lambda t,u:[.3*(8-u[0])-1.8*u[0]*u[1]/(1.5+u[0]),.9*u[0]*u[1]/(1.5+u[0])-.3*u[1]]; t=np.linspace(0,40,900); U=solve_ivp(f,(0,40),[6.,.3],t_eval=t,rtol=1e-12,atol=1e-13,method="DOP853").y.T; q=time.process_time(); A,e=n.record(t,U,["food","cells"],frm="a culture")
print("\n■ one record in time of a culture that is fed: what drives food and cells?"); [print(f"  d{k}/dt = {v.text[:150]}") for k,v in A.items()]; print(f"  put to work from the first moment it misses the record by {e:.0e}; {time.process_time()-q:.2f} CPU s",flush=True)
from scipy.integrate import quad; g=lambda x:np.array([quad(lambda s:np.exp(-s*s*(1+.4*np.sin(3*s))),0,v)[0] for v in x]) # a curve for which there is no formula
X=np.stack([r.uniform(.2,3,500),r.uniform(1,3,500),r.uniform(.5,5,500)],1); show("a table whose curve has no formula",n.see(X,X[:,2]*g(X[:,0]/X[:,1]),["x","width","height"],frm="first meeting"))
X=np.stack([r.uniform(1,9,500),r.uniform(3,9,500)],1); show("the same curve hidden in another law, under other names",n.see(X,np.log(1+g(X[:,0]/X[:,1])),["way","reach"],frm="second meeting"))
try:
    from cases import water,gas; from wholes import unseen
    for sd in(7,2):
        c=water(sd); a=n.whole(c,f"city {sd}",sd,log=quiet); u=unseen(c,"water",sd); show(f"a city's water seen from {len(c.s.at)} gauges, no pipe ever measured, and the map is wrong somewhere ({'met for the first time' if sd==7 else 'other gauges, other days'})",a,f"\n  states never seen, one pipe taken out: missed by {u[1]*1000:.0f} mm (nothing foreseen {u[3]*1000:.0f}, the textbook's law with every pipe adjusted {u[2]*1000 if len(u)>2 else float('nan'):.0f})")
except Exception as e: print("\n(networks left out:",repr(e)[:90],")")
q=time.process_time(); r=np.random.default_rng(3); X=np.stack([r.uniform(1,5,3000),r.uniform(1,5,3000),r.uniform(0,6.28,3000)],1); a=n.see(X,(lambda y:y+.03*np.std(y)*r.normal(size=3000))(np.sqrt(X[:,0]**2+X[:,1]**2-2*X[:,0]*X[:,1]*np.cos(X[:,2]))),["side","other","angle"],frm="triangles measured with 3 % scatter"); print("\n■ rows with 3 % scatter:",a)
from scipy.integrate import solve_ivp; t=np.linspace(0,25,900); U=solve_ivp(lambda t,u:[10*(u[1]-u[0]),u[0]*(28-u[2])-u[1],u[0]*u[1]-8/3*u[2]],(0,25),[1.,1.,1.],t_eval=t,rtol=1e-10,atol=1e-10).y.T; A,_=n.record(t,U+.02*U.std(0)*r.normal(size=U.shape),["x","y","z"],frm="rolls of air, 2 % scatter"); print("\n■ a record in time with 2 % scatter:"); [print(f"  d{k}/dt = {v.text}  {'a law' if v.law else 'not sure'}") for k,v in A.items()]
q=time.process_time(); r=np.random.default_rng(4); sys_=lambda t,u:[.8*u[0]*(1-u[0]/6)-1.1*u[0]**2/(1+u[0]**2)]; t=np.linspace(0,12,150) # insects on trees, eaten by birds: a laboratory that may be asked for records from any start
def lab(u0): U=solve_ivp(sys_,(0,12),np.asarray(u0,float),t_eval=t,rtol=1e-10,atol=1e-10).y.T; return t,U*(1+.01*r.normal(size=U.shape))
print("\n■ insects on trees, eaten by birds: a laboratory that may be asked for records from any start, 1 % scatter")
r=np.random.default_rng(4); q=time.process_time(); A,asked=n.explore(lab,[.4],["insects"],most=6,proof=True,keep=False); a=A["insects"]; print(f"  {len(asked)} records asked for, from {', '.join(f'{u[0]:.2g}' for u in asked)}; d insects/dt = {a.text[:170]} ({'a law' if a.law else 'not sure'}); {time.process_time()-q:.1f} CPU s")
from processes import trace,P,NEW
for nm,v,f,stop,start in (P[2],NEW[0]): g=np.random.default_rng(1); R=[trace(f,stop,start(g,60)) for _ in range(12 if nm==P[2][0] else 2)]; p=n.process(R,v.split(),nm); print(f"\n■ {nm}, from {len(R)} small runs: {p} ({p.how})")
print("  7 to the 1000 by it:",str(p.run([1,7,1000])[0])[:20]+"...","right" if p.run([1,7,1000])[0]==7**1000 else "wrong")
import bench; q=time.process_time(); D,b=n.rebuild(bench.P["ten"](),3.,1); print(f"\n■ a truss made cheaper: {D.price:.0f} -> {b.price:.0f}, thought through {b.tries} chains of acts, solved {len(b.hist)-1+b.false} drafts; {time.process_time()-q:.1f} CPU s")
q=time.process_time(); k,done=n.sleep(); print(f"\n■ asleep: what was learned is put into what is known, and what stayed open is looked at again; {time.process_time()-q:.1f} CPU s"); [print("  new:",z[:230]) for z in k]; [print(f"  understood now: {w}: {v.text[:120]}   hidden rows missed by {v.miss:.0e}") for w,v in done]; print("\n"+n.know()); print(f"\nall together {time.process_time()-T0:.0f} CPU s")
