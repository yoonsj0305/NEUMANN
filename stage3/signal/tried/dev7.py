import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from rules import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); M=discover(ev,end=end)[0]; Z=np.zeros((ev.n,1),np.float32)
    for m in M: m.end=s0
    X=run(ev,Z,M); a,b=times(ev,0,s0,60),times(ev,s0,Y.shape[1]); ya,yb=change(ev,a),change(ev,b); Wa,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b); Pa,Pb=past(ev,a),past(ev,b)
    a2=times(ev,0,s0,20); y2=change(ev,a2); P2=past(ev,a2); W2,_=words(ev,M,X,a2); print(h,len(a),len(a2))
    for tag,xa,y,xb in(("60 s apart",Pa,ya,Pb),("20 s apart",P2,y2,Pb),("20 s, words",np.c_[P2,W2],y2,np.c_[Pb,Wb])):
        for st,hid in((1500,96),(6000,128)): T=time.process_time(); print("   N",tag,st,hid,np.round(pin(learner(xa,y,xb,"N",steps=st,hid=hid),yb).mean(0),1),round(time.process_time()-T,1),"s",flush=True)
    raw_=[q for q,z in enumerate(nm) if z[0]!="m"]; n=int(.85*len(a2))
    for tag,c in(("R",slice(None)),("R without machines",raw_)): T=time.process_time(); R=Rules(W2[:n][:,c],squash(y2[:n]),y2[:n],leaves=80,least=100).choose(W2[n:][:,c],y2[n:]); print("  ",tag,"20 s",R.keep,np.round(pin(R(Wb[:,c]),yb).mean(0),1),round(time.process_time()-T,1),"s")
