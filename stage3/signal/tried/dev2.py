import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from core import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); M,used,_=discover(ev,end=end); nm,T=truth(h,dt,t0,Y.shape[1]); s0=int(ev.t[end]); free=np.zeros(ev.n,np.uint8); g=np.isfinite(Y).all(0)
    for m in M:
        lab=lab_of(ev,np.zeros((ev.n,1),np.float32),free,m); free[lab>0]=1; x=trace(ev,m,lab,Y.shape[1]); best=[]
        for a,b in zip(nm,T):
            for part,(p,q) in dict(unseen=(s0,len(b)),formed=(0,s0)).items():
                k=g[p:q]&np.isfinite(b[p:q]); u=b[p:q][k]>max(15,.4*m.da.max()); w=x[p:q][k]; best.append((part,round(2*(u&w).sum()/max(u.sum()+w.sum(),1),2),a,"prec",round((u&w).sum()/max(w.sum(),1),2),"rec",round((u&w).sum()/max(u.sum(),1),2)))
        print("  ",np.round(m.da).tolist(),[max([z for z in best if z[0]==k],key=lambda z:z[1])[1:] for k in("formed","unseen")],"on now",round(x[s0:].mean(),4))
