import sys,time; sys.path.insert(0,"/home/claude/neumann/stage3/whole"); from law import *
T=time.process_time(); A=Tongue(sys.argv[1]); print("loaded",round(time.process_time()-T,1),"operations",len(A.Sp.MADE)); T=time.process_time(); A.look([(0,0,1,1)]); print("programs",A.n,"max cost",A.costs.max(),round(time.process_time()-T,1),"s")
r=np.random.default_rng(0); h=[0,1]
for i in range(300): h.append((h[-1]+h[-2])%4 if r.random()<.9 else int(r.integers(4)))                      # a law nobody told: next = sum of the last two
A.look(common([h])); N=np.zeros((1,128,4),int); [N.__setitem__((0,A.where(h[:i]),h[i]),N[0,A.where(h[:i]),h[i]]+1) for i in range(5,len(h))]; T=time.process_time(); b,k=A.bits(N); z=b-5*A.costs; o=np.argsort(-z)[:5]; print("scored in",round(time.process_time()-T,2),[(A.prog(g),int(A.costs[g]),round(float(b[g])),int(k[g])) for g in o])
