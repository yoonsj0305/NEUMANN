import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from rules import *
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); M=discover(ev,end=end)[0]; Z=np.zeros((ev.n,1),np.float32)
    for m in M: m.end=s0
    X=run(ev,Z,M); a,b=times(ev,0,s0,60),times(ev,s0,Y.shape[1]); ya,yb=change(ev,a),change(ev,b); res={}; Sa,Sb=ahead(ev,M,X,a),ahead(ev,M,X,b); r=np.random.default_rng(0); bg=np.stack([(ya[:,k]-np.median(Sa[:,k],1)) for k in range(len(HZ))],1)
    def quant(S): n=S.shape[2]; z=np.stack([bg[r.integers(0,len(bg),(len(S),n)),k] for k in range(len(HZ))],1); return np.quantile(S+z,Q,axis=2).transpose(1,2,0)
    qa,qb=quant(Sa),quant(Sb); res["E"]=pin(qb,yb); n=int(.85*len(a)); yv=ya[n:]; Wa,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b); a2=times(ev,0,int(a[n]),14); W2,_=words(ev,M,X,a2); Pa,Pb,P2=past(ev,a),past(ev,b),past(ev,a2); print(h,len(a),"asked at",len(a2))
    def add(nmx,pv,pt): res[nmx]=pin(pt,yb); q,W=together(qa[n:],pv,yv,qb,pt); res["E+"+nmx+str(W)]=pin(q,yb)
    T=time.process_time(); R=Rules(Wa[:n],squash(ya[:n]),ya[:n]).choose(Wa[n:],yv); add("R",R(Wa[n:]),R(Wb)); print("  data",R.keep,R.show(nm),round(time.process_time()-T,1))
    raw_=[q for q,z in enumerate(nm) if z[0]!="m"]; R=Rules(Wa[:n][:,raw_],squash(ya[:n]),ya[:n]).choose(Wa[n:][:,raw_],yv); add("R without machines",R(Wa[n:][:,raw_]),R(Wb[:,raw_]))
    for k in("L","N"):
        for tag,xa,xb in(("",Pa,Pb),("+words",np.c_[Pa,Wa],np.c_[Pb,Wb])):
            T=time.process_time(); v=len(yv); p=np.mean([learner(xa,ya,np.r_[xa[n:],xb],k,seed=q) for q in range(3 if k=="N" else 1)],0); add(k+tag,p[:v],p[v:]); print("   ",k+tag,round(time.process_time()-T,1),"s")
    for k,v in res.items(): print("  ",k,np.round(v.mean(0),2),round(float(v.mean()),2))
