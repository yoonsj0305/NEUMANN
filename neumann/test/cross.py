"""What one door taught, used behind another: python3 test/cross.py <out.json>
1. a table of single pipes -> water networks seen only from outside, against learning them anew
2. a frame seen only from outside -> a table of single bars under other names and in other units
python3 test/cross.py <out.json> among <store folder> 7,8,...
3. as 1, but the table has other names, other units and another order, and its law is one among all laws of tables that are known; no whole has ever been seen"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+"/..",os.path.dirname(os.path.abspath(__file__))]
from neumann import *; from cases import water,frame; from wholes import unseen
O=[]; quiet=lambda *a:None; r=np.random.default_rng(5); n=Neumann("")
if len(sys.argv)>2 and sys.argv[2]=="among":
    n=Neumann(sys.argv[3]); n.home=""; D=n.store.laws
    for k in list(D): D[k]=[l for l in D[k] if not any(w in z for w in("water","gas ","frame") for z in l["seen"])]
    X=np.stack([np.exp(r.uniform(np.log(a),np.log(b),800)) for a,b in((70,140),(.05,.9),(2,500),(100,1000))],1); C,L,q,d=X.T; a=n.see(X,10.667*(L*1e3)*(q/1e3)**1.852/(C**1.852*(d/1e3)**4.871)*100,["smoothness","length","flow","bore"],frm="a plumber's table"); print(sum(map(len,D.values())),"laws known, none of a whole;",a); O.append(dict(what="table",cpu=a.cpu,miss=a.miss,text=a.text,laws=sum(map(len,D.values())))) # km, l/s, mm -> cm
    for sd in map(int,sys.argv[4].split(",")):
        c=water(sd); a=n.whole(c,f"water {sd}",sd,log=quiet); o=dict(what=f"water {sd}",how=c.how,first=c.known["seen"][0] if c.how=="known" else "",cpu=a.cpu,miss=a.miss,settled=a.law,told=[str(t[0]) for t in a.told],asked=len(c.asked_more),unseen=unseen(c,"water",sd)); O.append(o); print(o,flush=True)
    json.dump(O,open(sys.argv[1],"w"),indent=0); sys.exit()
X=np.stack([np.exp(r.uniform(np.log(a),np.log(b),800)) for a,b in((.002,.5),(.1,1.),(50,900),(70,140))],1); Y=10.667*X[:,2]*X[:,0]**1.852/(X[:,3]**1.852*X[:,1]**4.871); a=n.see(X,Y,["f","D","L","C"],frm="single pipes"); print("table of single pipes:",a); O.append(dict(what="pipes",cpu=a.cpu,miss=a.miss,text=a.text))
for sd in [int(v) for v in (sys.argv[2] if len(sys.argv)>2 else "2,3,4,5").split(",") if v]:
    c=water(sd); a=n.whole(c,f"water {sd}",sd,log=quiet); o=dict(what=f"water {sd}",how=c.how,cpu=a.cpu,miss=a.miss,settled=a.law,told=[str(t[0]) for t in a.told],unseen=unseen(c,"water",sd)); O.append(o); print(o,flush=True)
n=Neumann(""); a=n.whole(frame(4),"frame 4",4,log=quiet); print("a frame from outside:",a); O.append(dict(what="frame 4",cpu=a.cpu,miss=a.miss,text=a.text)); m=Neumann("")
E=200e3; law=lambda P,s,l:1000*l*(P*1e3/s/E+2e-3*(P*1e3/s/400)**5) # kN, mm2, m -> mm
for rows,noise in((40,.02),(20,.02),(12,.02),(40,.1),(20,.1),(12,.1)):
    for who,M in(("knows the frame",n),("knows nothing",m)):
        e=[];t=[];h=[]
        for sd in range(6):
            r=np.random.default_rng(100*rows+sd); X=np.stack([r.uniform(a,b,rows) for a,b in((20,180),(300,900),(1,4))],1); Y=law(*X.T); Y=Y+noise*np.std(Y)*r.normal(size=rows); XT=np.stack([r.uniform(a,b,2000) for a,b in((20,180),(300,900),(1,4))],1); a=M.see(X,Y,["pull","section","length"],frm="bars",keep=False,sec=6.); p=a(XT); e.append(float(nmse(p,law(*XT.T))) if np.all(np.isfinite(p)) else 9.); t.append(a.cpu); h.append(a.how[:1])
        o=dict(what=f"{rows} bars, scatter {noise:.0%}",who=who,unseen=e,cpu=t,how=h); O.append(o); print(o["what"],who,"unseen miss median %.1e worst %.1e"%(np.median(e),max(e)),"cpu %.1f"%np.mean(t),h[0],flush=True)
json.dump(O,open(sys.argv[1],"w"),indent=0) if len(sys.argv)>1 else None
