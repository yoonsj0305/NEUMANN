import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from kin import *; from rules import *; from prob import *
D={}
for h in("r1","r3"): dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); D[h]=(ev,t0,end,int(ev.t[end]))
def data(h,days): ev,t0,end,s0=D[h]; st=0 if days is None else int(ev.t[np.searchsorted(ev.lt,ev.lt[end-1]-days*86400/ev.dt)]); a=times(ev,st,s0,20); return ev,st,a,past(ev,a),change(ev,a)
for h,o in(("r3","r1"),("r1","r3")):
    _,_,_,Pp,yp=data(o,None); ev,t0,end,s0=D[h]; b=times(ev,s0,ev.Y.shape[1]); yb=change(ev,b); Pb=past(ev,b); q0,net=learner(Pp,yp,Pb,"N",steps=4500,give=True); _,lin=learner(Pp,yp,Pb,"L",steps=4500,give=True); WP,_=words(D[o][0],[],[],times(D[o][0],0,D[o][3],20)); np_=int(.85*len(WP)); RP=Rules(WP[:np_],squash(yp[:np_]),yp[:np_],least=100).choose(WP[np_:],yp[np_:]); WN,_=words(ev,[],[],b); qr=RP(WN); sc=lambda q:round(float(pin(q,yb).mean()),1); print(h,"net of the other home as it is",sc(q0),"line",sc(lin and learner(Pp[:300],yp[:300],Pb,"L",start=lin,rate=1e-9)),"rules",sc(qr))
    for days in(1,2,4,8,None):
        ev,st,a,Pa,ya=data(h,days); e0=int(np.searchsorted(ev.t,st)); M=discover(ev,end=end,start=e0)[0]
        for m in M: m.end=s0
        X=run(ev,np.zeros((ev.n,1),np.float32),M); W,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b); n=int(.85*len(a)); R=Rules(W[:n],squash(ya[:n]),ya[:n],least=100).choose(W[n:],ya[n:])
        nb=learner(Pa,ya,np.r_[Pa,Pb],"N",start=net,rate=1e-3); na_,nb=nb[:len(a)],nb[len(a):]; qe=np.quantile(ahead(ev,M,X,b),Q,axis=2).transpose(1,2,0); y3=na_[:,:,[1,4,7]].reshape(len(a),-1)
        RT=Rules(W,squash(na_[:,:,[1,4,7]].transpose(0,2,1)).reshape(len(a),-1),ya,least=60); L_=RT.leaf(W); 
        for k in np.unique(L_): RT.nodes[k]["q"]=na_[L_==k].mean(0)
        for z in RT.nodes: z["q"]=z["q"] if z["q"].shape==(4,9) else 0
        qt=RT(Wb); WR,_=words(ev,[],[],a); PR=np.r_[WP,WR]; YR=np.r_[yp,ya]; RB=Rules(PR,squash(YR),YR,least=100); RB.keep=min(RB.keep,30)
        print("  days",days,"E",sc(qe),"R",sc(R(Wb)),"L brought",sc(learner(Pa,ya,Pb,"L",start=lin,rate=1e-3)),"R pooled",sc(RB(WN)),"N brought",sc(nb),"R taught by it",sc(qt),"E+N",sc((qe+nb)/2),"R+N",sc((R(Wb)+nb)/2),"E+R+N",sc((qe+nb+R(Wb))/3),flush=True)
