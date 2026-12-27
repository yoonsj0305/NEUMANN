import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from core import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); t=time.process_time(); ev=Events(Y,dt); print(h,"events",ev.n,"stretches",ev.seg.max()+1,"live h",ev.live*dt//3600,"cpu",round(time.process_time()-t,1)); end=int(np.searchsorted(ev.lt,.6*ev.live)); M,used,tries=discover(ev,end=end,say=None); nm,T=truth(h,dt,t0,Y.shape[1]); s0=int(ev.t[end]); print("machines",len(M),"events explained",round(used[:end].mean(),2),"cpu",round(time.process_time()-t,1))
    free=np.zeros(ev.n,np.uint8)
    for m in M:
        lab=lab_of(ev,np.zeros((ev.n,1),np.float32),free,m); free[lab>0]=1; x=trace(ev,m,lab,Y.shape[1])[s0:]; best=[]
        for a,b in zip(nm,T[:,s0:]):
            g=np.isfinite(b); u=b[g]>max(15,.4*m.da.sum()); w=x[g]; best.append((2*(u&w).sum()/max(u.sum()+w.sum(),1),a))
        print("  ",m.show(),"| real:",[(a,round(float(f),2)) for f,a in sorted(best,reverse=True)[:2]])
