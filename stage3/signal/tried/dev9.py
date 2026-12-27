import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from score import *; from kin import *
S={}
for h in("r1","r3"):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); s0=int(ev.t[end]); n=Y.shape[1]; Z=np.zeros((ev.n,1),np.float32); T=time.process_time(); M=discover(ev,end=end)[0]; print(h,"days",round(ev.live*dt/86400,1),len(M),"machines",round(time.process_time()-T,1)); X=run(ev,Z,M); S[h]=(ev,t0,end,s0,M,X)
    r0=real(h,ev,t0,X,M,s0,n); print("  plain",total(r0),[(z[1],z[0]) for z in r0]); used=(sum((x[0]>0).astype(int) for x in X)>0).astype(np.uint8)
    for fill in(False,True): Q_=[mend(ev,m,x[0],used,n,fill=fill) for m,x in zip(M,X)]; r=real(h,ev,t0,[(x[0],q[0]) for x,q in zip(X,Q_)],M,s0,n); print("  mend",fill,total(r),[(z[0],q[1]) for z,q in zip(r,Q_)])
    T=time.process_time(); R=ties(ev,X,s0); print("  ties",len(R),round(time.process_time()-T,1),"s")
    for i,j,g,v,ra,mod in R: u,_,c,e=tie(ev,X[i],X[j],s0,n,0,mod); print(f"     starts of m{i}({r0[i][1]}) by m{j}({r0[j][1]}): otherwise/while on/just after x{ra} gain {g} rest {v} unseen {u:.1f}")
    for sh in(1,2,3): R0=ties(ev,X,s0,sh); print("  shifted",sh,len(R0),"unseen ok",sum(tie(ev,X[i],X[j],s0,n,sh,mod)[0]>0 for i,j,_,_,_,mod in R0))
for a,b in(("r1","r3"),("r3","r1")):
    lib=Library().add(S[a][4],2,a); ev,t0,end,s0,_,_=S[b]; n=ev.Y.shape[1]; Z=np.zeros((ev.n,1),np.float32)
    for d in(1,2,4,8):
        st=int(np.searchsorted(ev.lt,ev.lt[end-1]-d*86400/ev.dt)); o=[]
        for l in(None,lib): T=time.process_time(); M=discover(ev,end=end,start=st,lib=l)[0]; c=time.process_time()-T; X=run(ev,Z,M); o.append((len(M),)+total(real(b,ev,t0,X,M,s0,n))+(round(c,2),))
        print(b,"days",d,"alone",o[0],"with",a,o[1])
