"""A real power converter (measured): what goes in is the switch command, what is seen is the output voltage. The current in the coil was not measured. python3 buck.py <seconds> <seed>"""
import os,sys; from system import *
B=os.environ.get("BUCK","/home/claude/wilsonrljr/sysidentpy-data/datasets/buck")
def load():
    o=[]
    for f in("id","valid"): a=np.genfromtxt(f"{B}/buck_{f}.csv",delimiter=",",names=True); n=a.dtype.names; a=np.stack([a[k] for k in n],1); a=a[np.isfinite(a).all(1)]; o.append((a[:,0]-a[0,0],a[:,1],a[:,2]))
    return o
if __name__=="__main__":
    (t,u,y),(tv,uv,yv)=load(); u0,u1=2.19,2.52; n=lambda u:(u-u0)/(u1-u0); z=np.zeros(len(t),int); y0=y.mean(); dy=y.std(); sec,seed=float(sys.argv[1]),int(sys.argv[2])
    # the scale of the voltage is kept (it cannot be negative); its mean is what the links hold up
    M=discover(z,z,t*1e5,y,u=n(u),sec=sec,seed=seed,act=3,laws=("const","lin","diff","input","off"),maxn=2,maxl=6,coarse=5,frames=(10.,10.),block=40,rounds=4,log=lambda s:print(s,flush=True)); zv=np.zeros(len(tv),int)
    best=None
    for s in [M.s]+M.alt: # the second record begins in a state of its own: only that is settled, from its first 40 rows
        w=(np.arange(len(tv))<40)*1.; d=Rec(zv,zv,tv*1e5/M.ts,yv/M.ys,w,n(uv)); P=s.split(" | "); e=newcond(d,s,[],[]) if False else None
        import re as _r
        hd=_r.sub(r"=(-?[\d.e-]+)",r"=?\1",P[0]).replace(" 0"," =?-1"); f_,e=fit(d," | ".join([hd]+P[1:]),0); mu=[float(q) for q in _r.findall(r"=\{([^}]*)\}",e)]
        # numbers of the links stay as they are: they are held by a belief nothing can move
        nums=[]; body=[]
        for l in P[1:]: a=l.split(); nums+=[float(v) for v in a[4:]]; body.append(" ".join(a[:4]+["?"+v for v in a[4:]]))
        q,e=fit(d," | ".join([hd]+body),60,mu+nums,[1e-3]*len(mu)+[1e8]*len(nums)); v=run(d,e)[:,0]*M.ys; k=np.arange(len(tv))>=40; r=float(np.sqrt(np.mean((v[k]-yv[k])**2))); r1=np.sqrt(np.sum((v[k]-yv[k])**2)/np.sum((yv[k]-yv[k].mean())**2))
        print(f"   second record, run freely from its first 40 rows: rmse {r:.3f} V, relative {r1:.3f}   {shape(s)}",flush=True)
    print(M.text)
