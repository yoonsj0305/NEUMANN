"""the systems already found, run again with the corrected clock (a long pause between two rows is cut finer). nothing is fitted again; the first numbers stay in run/first_p3s"""
import json,glob,os,shutil; from compare import *; import system as SY
os.makedirs("run/first_p3s",exist_ok=True)
for f in sorted(glob.glob("run/cmp_p3s_*_60_*.json")):
    r=json.load(open(f)); d=data.T[r["table"]](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; dose=None if "Dose" not in d["desc"] else d["U"][:,d["desc"].index("Dose")]/d["U"][:,d["desc"].index("Dose")].mean()
    for part,h in(("random",hide(y,c,G,r["seed"])),("edge",edge(X,c,G))):
        a=~h; t=X[a,0]; ts=float(np.median([t[c[a]==k].max()-t[c[a]==k].min() for k in range(G)]))/4; ys=float(np.sqrt(np.mean(y[a]**2))); run_=lambda s:SY.run(SY.Rec(c,c,X[:,0]/ts,y,None,None,None if dose is None else dose[c]),s)[h,0]*ys
        old=r[part]["test"]; r[part]["test"]=nmse(run_(r[part]["s"]),y[h]); r[part]["mix"]=nmse(np.nanmedian(np.array([run_(r[part]["s"])]),0),y[h])
        if abs(old-r[part]["test"])>1e-6*old: print(r["table"],r["seed"],part,"%.4g -> %.4g"%(old,r[part]["test"]))
    shutil.copy(f,"run/first_p3s/"); json.dump(r,open(f,"w"))
