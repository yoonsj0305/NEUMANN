"""Measured tables in which one phenomenon was seen under several conditions: python3 test/measured.py <old|new|fresh> <ours|gp|p4> <seeds> <out.json> [store folder]      then: python3 test/measured.py sum <ours.json> <gp.json or gp@p4run> <p4.json or p4@p4run>
old: the 16 prototype 4 was made with (a sense for the beyond was practised on them). new: its 12 unseen ones. fresh: 16 chosen for this version by their column names alone, before anything was run on them.
Hidden: a quarter of the rows of every condition (between), and the last fifth of every condition (beyond). gp: hierarchical Gaussian process, the usual strong way. p4: prototype 4, 40 s of search for each table"""
import sys,os,json,math,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); P4=T_+"/../../prototype4"; who=sys.argv[2] if len(sys.argv)>4 and sys.argv[1]!="sum" else ""
sys.path[:0]=[P4] if who in("gp","p4") else [T_+"/..",T_]; sys.path.append(P4)
import numpy as np
def fresh():
    from data import many as m
    return {"apples":lambda:m("agridat/byers.apple",["time"],"diameter",["appleid"]),"elephants":lambda:m("Stat2Data/ElephantsMF",["Age"],"Height",["Sex"]),"crickets":lambda:m("modeldata/crickets",["temp"],"rate",["species"]),"swimming records":lambda:m("mosaicData/SwimRecords",["year"],"time",["sex"]),"gases in the air":lambda:m("dslabs/greenhouse_gases",["year"],"concentration",["gas"]),"running records":lambda:m("tsibbledata/olympic_running",["Year"],"Time",["Length","Sex"]),"gasoline":lambda:m("betareg/GasolineYield",["temp"],"yield",["batch"]),"cakes":lambda:m("lme4/cake",["temperature"],"angle",["replicate","recipe"]),"cattle":lambda:m("agridat/kenward.cattle",["day"],"weight",["animal"]),"cows":lambda:m("agridat/diggle.cow",["day"],"weight",["animal"]),"lettuce":lambda:m("agridat/pederson.lettuce.repeated",["day"],"weight",["plant"]),"jaws":lambda:m("nlme/Orthodont",["age"],"distance",["Subject"]),"lymph nodes":lambda:m("nlme/Pixel",["day"],"pixel",["Dog","Side"]),"growth factor":lambda:m("nlme/IGF",["age"],"conc",["Lot"]),"exercise":lambda:m("carData/Blackmore",["age"],"exercise",["subject"]),"chance of death":lambda:m("dslabs/death_prob",["age"],"prob",["sex"])}
if __name__=="__main__" and sys.argv[1]!="sum":
    if who=="ours": from neumann import Neumann; n=Neumann(sys.argv[5] if len(sys.argv)>5 else "")
    import data; from compare import hide,edge,gp; from shared import nmse; which,_,seeds,out=sys.argv[1:5]; D=dict(old=data.T,new=data.NEW).get(which) or fresh(); O=[]
    if who=="p4": from principle import *; from compare import *
    for nm in D:
        d=D[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]
        for sd in map(int,seeds.split(",")):
            o=dict(table=nm,seed=sd,rows=len(y),conditions=G)
            for part in("between","beyond"):
                if part=="beyond" and sd!=int(seeds.split(",")[0]): continue # the ends are the same whatever the seed
                h=hide(y,c,G,sd) if part=="between" else edge(X,c,G); a=~h; t=time.process_time()
                if who=="ours": r=n.see(X[a],y[a],["x"],group=c[a],keep=False,seed=sd); p=r(X[h,0],np.searchsorted(np.unique(c[a]),c[h])); text=r.text
                elif who=="gp": p=gp(X[a],y[a],c[a],G,X[h],c[h],sd)[0]; text=""
                else: l=understand(dict(d,X=X[a],y=y[a],c=c[a]),40.,seed=sd,log=lambda s:None,known=None,explain=False); p=foresee(l,X[h],c[h])[0]; text=l.text
                o[part]=dict(miss=float(nmse(p,y[h])),cpu=time.process_time()-t,text=text[:200])
            O.append(o); json.dump(O,open(out,"w"),indent=0); print(f"{who:5s}{nm:22s} {sd} rows {len(y):4d} conditions {G:3d} "+"  ".join(f"{q} {o[q]['miss']:.4f} ({o[q]['cpu']:.1f} s)" for q in("between","beyond") if q in o)+"  "+o["between"]["text"][:60],flush=True)
if __name__=="__main__" and sys.argv[1]=="sum":
    import glob
    def stored(M): # what prototype 4 wrote down: gp@p4run or p4@p4run
        o=[json.load(open(f)) for f in glob.glob(f"{P4}/run/cmp_{M}_*_[0-9]*.json")]; return [dict(table=z["table"],seed=z["seed"],**{q:dict(miss=z[p]["said"],cpu=z[p]["cpu"]) for p,q in(("random","between"),("edge","beyond")) if p in z}) for z in o]
    A=[{(o["table"],o["seed"]):o for o in (stored(f[:-6]) if f.endswith("@p4run") else json.load(open(f)))} for f in sys.argv[2:]]; names=[os.path.basename(f) for f in sys.argv[2:]]
    for q in("between","beyond"):
        K=[k for k in A[0] if all(k in a and q in a[k] for a in A)]; T=sorted({k[0] for k in K}); v=lambda a,t:float(np.mean([math.log(a[k][q]["miss"]+1e-6) for k in K if k[0]==t]))
        print(q,len(T),"tables; median miss",[f"{n}: {np.median([math.exp(v(a,t)) for t in T]):.4f}" for n,a in zip(names,A)],"CPU s a table",[round(float(np.mean([a[k][q]["cpu"] for k in K])),1) for a in A])
        for n,a in zip(names[1:],A[1:]): d=[v(A[0],t)-v(a,t) for t in T]; print(f"   {names[0]} against {n}: closer on {sum(x<0 for x in d)} of {len(T)}, error ratio {math.exp(np.mean(d)):.2f}")
