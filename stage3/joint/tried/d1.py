import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from power import *
for h in sys.argv[2:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]
    for sh in(None,"pca"):
        W,A=worlds(ev,end,marks(ev,sh)); T=time.process_time(); cur,info=grow(W,by_pair(),float(sys.argv[1])); M,X=traces(ev,A,cur[1]); r=real(h,ev,t0,X,M,s0,n); print(h,sh,"events",W.n,"bits",round(cur[0]),"machines",len(M),"real/agree/nothing",[float(v) for v in total(r)],"calls",W.calls,info["tried"],info["kept"],[(np.round(m.da).astype(int).tolist(),str(z[1]),float(round(z[0],2))) for m,z in zip(M,r)],flush=True)
