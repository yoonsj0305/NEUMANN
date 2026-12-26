import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from prob import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end])
    for K in(5,7): T=time.process_time(); M,X,d=fhmm(ev,s0,K); r=real(h,ev,t0,X,M,s0,ev.Y.shape[1]); print(h,"FHMM",K,"cpu",round(time.process_time()-T,1),"fit",round(d["ll"],2),total(r),[(np.round(m.da).astype(int).tolist(),round(float(f),2),q) for m,(f,q,_,_) in zip(M,r)])
