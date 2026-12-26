import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from world import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); T=time.process_time(); M=discover(ev,end=end)[0]; Z=np.zeros((ev.n,1),np.float32)
    for m in M: m.end=s0
    X=run(ev,Z,M); a,b=times(ev,0,s0,60),times(ev,s0,Y.shape[1]); ya,yb=change(ev,a),change(ev,b); print(h,"moments",len(a),len(b),"cpu machines",round(time.process_time()-T,1)); res={}
    q0=np.quantile(ya,Q,axis=0).T[None]; res["same"]=pin(q0,yb)
    T=time.process_time(); Sa,Sb=ahead(ev,M,X,a),ahead(ev,M,X,b); ra=ya[:,:,None]-Sa[:,:,:]; r=np.random.default_rng(0); bg=np.stack([(ya[:,k]-np.median(Sa[:,k],1)) for k in range(len(HZ))],1)
    def quant(S): n=S.shape[2]; z=np.stack([bg[r.integers(0,len(bg),(len(S),n)),k] for k in range(len(HZ))],1); return np.quantile(S+z,Q,axis=2).transpose(1,2,0)
    # what the machines leave open is only the change that happened while they expected none
    qa,qb=quant(Sa),quant(Sb); res["E"]=pin(qb,yb); fe=lambda S:np.concatenate([np.sign(z)*np.log1p(np.abs(z)/30) for z in(S.mean(2),np.quantile(S,.1,2),np.quantile(S,.9,2),S.std(2))],1).astype(np.float32); print("   run forward",round(time.process_time()-T,1)); Pa,Pb=past(ev,a),past(ev,b)
    n=int(.85*len(a)); yv=ya[n:]
    for nm,xa,xb in(("L",Pa,Pb),("N",Pa,Pb),("LE",np.c_[Pa,fe(Sa)],np.c_[Pb,fe(Sb)]),("NE",np.c_[Pa,fe(Sa)],np.c_[Pb,fe(Sb)])):
        p=learner(xa,ya,np.r_[xa[n:],xb],nm[0]); res[nm]=pin(p[len(yv):],yb); q,W=together(qa[n:],p[:len(yv)],yv,qb,p[len(yv):]); res["E+"+nm+str(W)]=pin(q,yb)
    for k,v in res.items(): print("  ",k,np.round(v.mean(0),2) if not np.isscalar(v) else v)
