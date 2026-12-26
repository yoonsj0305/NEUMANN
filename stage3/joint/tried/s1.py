import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from eye import *
x=signal("a03"); Sc=Beats(x); r=np.random.default_rng(0); c=None
while c is None: c=from_rest(Sc,Sc.whole(),r)
T=time.process_time(); [Sc.gain(c,x) for _ in range(10)]; a=time.process_time()-T; T=time.process_time(); [solve(Sc,c,x) for _ in range(10)]; print("gain ms",a*100,"solve ms",(time.process_time()-T)*100)
class Blank:
    def __call__(s,x,i): h=look(x,i)[:,:-1]; h=h-h.mean(1,keepdims=True); return h/np.sqrt((h*h).sum(1,keepdims=True)+1e-6)
for rec in DEV:
    x=signal(rec); b=beats(rec); o=[]
    for seed in range(3): Sc=Beats(x); cur,info=explain(Sc,by_eye(Blank()),3.,seed=seed,most=6); o.append((float(max([match(Sc.t[c.kind>=0],b) for c in cur.C] or [0])),info["bits"],len(cur.C),{k:tuple(v) for k,v in info["stat"].items()}))
    print(rec,o,flush=True)
