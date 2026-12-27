import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from origin import *; from d3 import oracle; from prob import fhmm
tot={}
for h in sys.argv[2:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]; W,V,A=both(ev,end,marks(ev,None)); nm,o=origin(h,ev,t0); O=oracle(h,ev,t0,end,V); cur,_=grow(V,by_pair(),float(sys.argv[1]))
    who_g,Mg,_=greedy(ev,end); print(h,"events unseen",ev.n-end,"with a known source",round(float((o[end:]>=0).mean()),2))
    _,wo,_=deal(A,O); _,wf,_=deal(A,cur[1]); _,wz,_=deal(A,settle(V,O,4)[1]); M,X,d=fhmm(ev,s0,7); wh=np.full(ev.n,-1); D=np.array([m.da for m in M])
    for i in range(ev.n):                                                                                               # the switch of the seven that turned at the event
        a,b=max(0,ev.t[i]-12),min(n-1,ev.t[i]+12); z=[k for k in range(7) if X[k][1][b]!=X[k][1][a]]
        if z: wh[i]=min(z,key=lambda k:np.abs(np.abs(ev.D[i])-np.abs(D[k])).sum())
    for k,w in dict(circuits=wo,settled=wz,found=wf,greedy=who_g,fhmm=wh,size=None).items():
        if w is None: g=np.round(np.log2(np.maximum(np.abs(ev.D),12)/12)*3).astype(int); w=g@np.array([100]+[1]*(ev.c-1)) if ev.c>1 else g[:,0]; _,w=np.unique(w,return_inverse=True)
        p=purity(w,o,end,ev.n); tot.setdefault(k,[]).append(p); print("  ",k,p,flush=True)
for k,v in tot.items(): print(k,{q:round(float(np.mean([x[q] for x in v])),3) for q in v[0]})
