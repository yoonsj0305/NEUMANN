import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from see import *; from score import *
E={}
for h in("r1","r3"): dt,t0,Y=mains(h); ev=Events(Y,dt); E[h]=(ev,t0,int(np.searchsorted(ev.lt,.6*ev.live)))
def report(nm,Zs,Ms):
    for h in E: ev,t0,end=E[h]; X=run(ev,Zs[h],Ms[h]); r=real(h,ev,t0,X,Ms[h],int(ev.t[end]),ev.Y.shape[1]); print(nm,h,"machines",len(Ms[h]),"real, agreement, nothing",total(r),[(np.round(m.da).astype(int).tolist(),m.rho,round(f,2),q) for m,(f,q,_,_) in zip(Ms[h],r)],flush=True)
t=time.process_time(); Z0={h:np.zeros((E[h][0].n,1),np.float32) for h in E}; M0={h:discover(E[h][0],end=E[h][2])[0] for h in E}; report("S",Z0,M0); print(round(time.process_time()-t,1)); t=time.process_time()
ZH={h:hand(E[h][0]) for h in E}; MH={h:discover(E[h][0],ZH[h],RHO,end=E[h][2])[0] for h in E}; report("H",ZH,MH); print(round(time.process_time()-t,1))
for kind in("L","N"):
    t=time.process_time(); v=View(kind); M=M0
    for rnd in range(2):
        l=v.teach([(v.x(E[h][0]),)+lessons(E[h][0],M[h]) for h in E]); Z={h:v(E[h][0]) for h in E}; M={h:discover(E[h][0],Z[h],RHO,end=E[h][2])[0] for h in E}; report(f"{kind}{rnd} loss {l:.2f}",Z,M)
    print(round(time.process_time()-t,1))
