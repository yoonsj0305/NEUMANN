import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from power import *
S={}
for h in sys.argv[3:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]
    for sh in sys.argv[2].split(","):
        W,V,A=both(ev,end,marks(ev,sh)); T=time.process_time(); cur,info=grow(W,by_pair(),float(sys.argv[1])); K0=len(cur[1].c); (g,C,_,_),out=stand(W,V,cur[1]); c=time.process_time()-T; M,X=traces(ev,A,C); r=real(h,ev,t0,X,M,s0,n); q=[float(v) for v in total(r)]; S.setdefault(sh,[]).append(q); print(h,sh,"events",W.n,"bits",round(cur[0]),"machines",K0,"->",len(M),"real/agree/nothing",q,"cpu",round(c,1),info["kept"],[(np.round(m.da).astype(int).tolist(),str(z[1]),float(round(z[0],2))) for m,z in zip(M,r) if z[0]>=.4],flush=True)
for k,v in S.items(): print(k,np.round(np.sum(v,0),2))
