import sys,os; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import others,life,zlib,pickle,numpy as np,warnings; warnings.filterwarnings("ignore"); from neumann import *; import moving as mv; from core import value
from terms import bare
def one(p):
    h=HOME_; n=Neumann(h if os.path.exists(h+"/store.json") else ""); lab=life.lab_(p,.01); g=np.random.default_rng(zlib.crc32(p["id"].encode())+99); X=np.r_[p["U"],p["V"]]; lo,hi=X.min(0),X.max(0); R=[others.seen(p,.01,0),others.seen(p,.01,1)]
    for _ in range(12):
        q=lab(lo+(hi-lo)*g.random(p["d"])); R+=[q] if q else []
        if len(R)==4: break
    try:
        r=mv.moving(R[:3],n.store,sec=20.); E=mv.formulas(r); o=[]
        t,Z=R[3]; f=[mv.looked(t,Z[:,j]) for j in range(p["d"])]; lk=lambda x:np.stack([a(x) for a,_ in f],1); sg=np.stack([a for _,a in f],1); w=mv.sure(r)
        for j,e in enumerate(E):
            off=0.
            for X,D in((p["U"],p["DU"]),(p["V"],p["DV"])): v=np.broadcast_to(value(X,e),(len(X),)); off=max(off,float(np.sqrt(np.mean((v-D[:,j])**2)/(np.var(D[:,j])+1e-6*np.mean(D[:,j]**2)+1e-300))))
            S=mv.Stretches([R[3]],[lk],[sg],max(1,len(r["G"].Z)//3),r["G"].sub,alone=j); c=r["c"][j]; q=float(np.inf)
            try: ee,th=mv.told(c,p["d"]); fz=S.settle([ee],np.array(th),its=6,tie=(np.zeros((len(th),0)),np.array(th))); q=float(fz[0]/max(1,S.Z.size-len(S.Z)))
            except Exception as x: q=repr(x)
            l=[(z[1],str(sorted(bare(t) for t,_ in z[0]))) for z in r["F"][j] if isinstance(z,tuple)]; me=str(sorted(bare(t) for t,_ in c)); gap=min([a for a,b in l if b!=me],default=99)-min([a for a,b in l if b==me],default=np.nan)
            o.append(dict(id=p["id"],j=j,off=off,new=q,gap=float(gap),chi=r["chi"],sure=w,terms=len(c)))
        return o
    except Exception as x: return [dict(id=p["id"],broke=repr(x)[:200])]
if __name__=="__main__":
    HOME_=sys.argv[1]; o=[]
    for p in others.load("life")[int(sys.argv[2]):int(sys.argv[3])]: o+=one(p); print(p["id"],[(round(z["off"],3),z["new"] if isinstance(z["new"],str) else round(z["new"],2),round(z["gap"],1),z["terms"]) if "off" in z else z for z in o if z["id"]==p["id"]],flush=True)
    pickle.dump(o,open(sys.argv[4],"wb"))
