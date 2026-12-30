"""The experience NEUMANN grew up with, made again from nothing: python3 test/grow.py <folder>
the law of changes from small wholes; the 56 development laws; a sense for the beyond from 16 measured tables; one water network, one gas network and one frame seen from outside; six curves that no formula says; ten processes in whole numbers; then sleep. What each step cost is written down."""
import sys,os,json,time,shutil,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
home=sys.argv[1]; os.environ["KNOWLEDGE"]=home; os.makedirs(home,exist_ok=True); P5=T_+"/../../prototype5/run"
for k in("frame","net"): os.path.exists(f"{home}/habit_{k}.npz") or shutil.copy(f"{P5}/taste_{k}_1.npz",f"{home}/habit_{k}.npz")
from neumann import *; quiet=lambda *a:None; C={}; t0=time.process_time(); n=Neumann(home); C["dreams"]=time.process_time()-t0
def step(name,f): t=time.process_time(); r=f(); C[name]=time.process_time()-t; n.save(); print(f"{name}: {r}   ({C[name]:.1f} CPU s)",flush=True)
step("law of changes",lambda:(n.changes("frame",quiet),n.changes("net",quiet))[0].text)
from published import tables,rows
step("56 laws",lambda:sum(n.see(*rows(R,f,3000+q),v.split(),frm=nm).law for q,(k,nm,v,R,f) in enumerate(tables("dev"))))
def sense():
    sys.path.append(T_+"/../../prototype4"); import data; from compare import edge; from several import practise; D=data.T
    for nm in D: d=D[nm](); X,y,c,G=d["X"][:,0],d["y"],d["c"],d["G"]; practise(X,y,c,G,n.store); a=~edge(d["X"],c,G); practise(X[a],y[a],c[a],G,n.store)
    return f"{len(D)} tables"
step("sense for the beyond",sense)
from cases import water,gas,frame
for k,f,sd in(("gas",gas,1),("frame",frame,4),("water",water,1)): step(f"{k} {sd} from outside",lambda:n.whole(f(sd),f"{k} {sd}",sd,log=quiet).text[:110])
import idle,processes
step("words without a formula",lambda:sum(z["law"] for z in idle.look(n,idle.MET,10)))
step("processes",lambda:sum(n.process([processes.trace(f,stop,start(r,60)) for _ in range(12)],v.split(),nm) is not None for i,(nm,v,f,stop,start) in enumerate(processes.P) for r in [np.random.default_rng(i)]))
step("sleep",lambda:(lambda k,d:f"{chr(10).join(k)}; understood now: {[q for q,_ in d]}")(*n.sleep())); n.store.facts["grown"]=C; n.save(); print(n.know()); print("CPU",round(sum(C.values()),1),"s")
