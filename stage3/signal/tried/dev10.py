import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from kin import *; from rules import *; from prob import *
D={}
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); D[h]=(ev,t0,end,s0)
    M,X,d=fhmm(ev,s0,7); b=times(ev,s0,Y.shape[1]); yb=change(ev,b); q=np.quantile(fahead(ev,d,b),Q,axis=2).transpose(1,2,0); print(h,"FHMM ahead",np.round(pin(q,yb).mean(0),1),round(float(pin(q,yb).mean()),2),flush=True)
def data(h,days): ev,t0,end,s0=D[h]; st=0 if days is None else int(ev.t[np.searchsorted(ev.lt,ev.lt[end-1]-days*86400/ev.dt)]); a=times(ev,st,s0,20); return ev,st,a,past(ev,a),change(ev,a)
for h,o in(("r3","r1"),("r1","r3")):
    _,_,_,Pp,yp=data(o,None); ev,t0,end,s0=D[h]; b=times(ev,s0,ev.Y.shape[1]); yb=change(ev,b); Pb=past(ev,b); q0,net=learner(Pp,yp,Pb,"N",steps=4500,give=True); sc=lambda q:round(float(pin(q,yb).mean()),1); print(h,"net of the other home as it is",sc(q0))
    for days in(1,2,4,8,None):
        ev,st,a,Pa,ya=data(h,days); e0=int(np.searchsorted(ev.t,st)); M=discover(ev,end=end,start=e0)[0]
        for m in M: m.end=s0
        X=run(ev,np.zeros((ev.n,1),np.float32),M); W,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b); n=int(.85*len(a)); R=Rules(W[:n],squash(ya[:n]),ya[:n],least=100).choose(W[n:],ya[n:])
        print("  days",days,len(a),"same",sc(np.repeat(np.quantile(ya,Q,axis=0).T[None],len(b),0)),"E",sc(np.quantile(ahead(ev,M,X,b),Q,axis=2).transpose(1,2,0)),"R",sc(R(Wb)),R.keep,"L",sc(learner(Pa,ya,Pb,"L")),"N",sc(learner(Pa,ya,Pb,"N")),"N brought",sc(learner(Pa,ya,Pb,"N",start=net,rate=1e-3)),flush=True)
