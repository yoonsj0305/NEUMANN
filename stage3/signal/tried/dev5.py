import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from rules import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); M=discover(ev,end=end)[0]; Z=np.zeros((ev.n,1),np.float32)
    for m in M: m.end=s0
    X=run(ev,Z,M); a,b=times(ev,0,s0,60),times(ev,s0,Y.shape[1]); ya,yb=change(ev,a),change(ev,b); res={}; Sa,Sb=ahead(ev,M,X,a),ahead(ev,M,X,b); r=np.random.default_rng(0); bg=np.stack([(ya[:,k]-np.median(Sa[:,k],1)) for k in range(len(HZ))],1)
    def quant(S): n=S.shape[2]; z=np.stack([bg[r.integers(0,len(bg),(len(S),n)),k] for k in range(len(HZ))],1); return np.quantile(S+z,Q,axis=2).transpose(1,2,0)
    qa,qb=quant(Sa),quant(Sb); res["E"]=pin(qb,yb); n=int(.85*len(a)); yv=ya[n:]; Wa,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b); a2=times(ev,0,int(a[n]),14); W2,_=words(ev,M,X,a2); Pa,Pb,P2=past(ev,a),past(ev,b),past(ev,a2); print(h,len(a),"asked at",len(a2))
    def add(nmx,pv,pt): res[nmx]=pin(pt,yb); q,W=together(qa[n:],pv,yv,qb,pt); res["E+"+nmx+str(W)]=pin(q,yb)
    T=time.process_time(); R=Rules(Wa[:n],squash(ya[:n]),ya[:n]).choose(Wa[n:],yv); add("R",R(Wa[n:]),R(Wb)); print("  data",R.keep,R.show(nm),round(time.process_time()-T,1))
    for k in("L","N"):
        T=time.process_time(); p=learner(Pa,ya,np.r_[Pa[n:],Pb,P2],k); v=len(yv); add(k,p[:v],p[v:v+len(yb)]); t2=p[v+len(yb):]; tq=squash(np.moveaxis(t2,2,1)).reshape(len(t2),-1); R=Rules(W2,tq,None)
        for z in R.nodes: z["q"]=t2[z["i"]].mean(0)
        R.choose(Wa[n:],yv); add("R from "+k,R(Wa[n:]),R(Wb)); print("  taught by",k,R.keep,R.show(nm),round(time.process_time()-T,1))
    for k,v in res.items(): print("  ",k,np.round(v.mean(0),2),round(float(v.mean()),2))
