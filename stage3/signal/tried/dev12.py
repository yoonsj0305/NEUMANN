import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from kin import *; from prob import *
for h in("r1","r3","p1","p3"):
    dt,t0,Y=mains(h); n=Y.shape[1]
    for w in((5,) if dt==2 else(3,5)):
        T=time.process_time(); ev=Events(Y,dt,w=w); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); M=discover(ev,end=end)[0]; X=run(ev,np.zeros((ev.n,1),np.float32),M); c=time.process_time()-T; used=(sum((x[0]>0).astype(int) for x in X)>0).astype(np.uint8); X2=[(x[0],mend(ev,m,x[0],used,n)[0]) for m,x in zip(M,X)]
        for nm,XX in(("S",X),("S mend",X2)): r=real(h,ev,t0,XX,M,s0,n); print(h,"w",w,nm,ev.n,len(M),total(r),round(c,1),[(str(q),float(f)) for f,q,_,_ in r if f>=.5],flush=True)
    M,X,d=fhmm(ev,s0,7); r=real(h,ev,t0,X,M,s0,n); print(h,"FHMM",total(r),[(str(q),float(f)) for f,q,_,_ in r if f>=.5],flush=True)
