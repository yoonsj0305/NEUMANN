from core import *; from field import *; from laws import LAWS,draw
for i in map(int,sys.argv[1].split(",")):
    X,Y=draw(i,3,2000); sx=np.sqrt(np.mean(X**2,0)); sy=Y.std(); t=time.process_time(); F=Field(X[:1700]/sx,Y[:1700]/sy,X[1700:]/sx,Y[1700:]/sy); t=time.process_time()-t
    print(LAWS[i][0],"| field hidden %.1e  %.0fs"%(F.v,t),"| scales",[(k,np.round(s,3).tolist()) for k,s,v in(scales(F,X[:600]/sx) or [])]); 
    for z in rescaled(F,X[:600]/sx,.03)[-2:]: print("     factor",z["pre"].tolist(),"invariants",[b.tolist() for b in z["inv"]],"bad %.3f"%z["bad"])
    for z in pairs(F,X[:600]/sx,.08): print("     pair",LAWS[i][1].split()[z["i"]],LAWS[i][1].split()[z["j"]],"powers",z["p"],z["q"],"ratio %.3f"%(z["r"]*sx[z["j"]]**(z["q"]-1)/sx[z["i"]]**(z["p"]-1)),"bad %.3f"%z["bad"],flush=True)
