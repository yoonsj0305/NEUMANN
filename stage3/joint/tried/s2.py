import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from eye import *
class Blank:
    def __call__(s,x,i): h=look(x,i)[:,:-1]; h=h-h.mean(1,keepdims=True); return h/np.sqrt((h*h).sum(1,keepdims=True)+1e-6)
for rec in ['a17','a19','a25']:
    x=signal(rec); b=beats(rec); o=[]
    for seed in range(3): Sc=Beats(x); cur,info=explain(Sc,by_eye(Blank()),3.,seed=seed,most=6); o.append((float(max([match(Sc.t[c.kind>=0],b) for c in cur.C] or [0])),info["bits"],len(cur.C),{k:tuple(v) for k,v in info["stat"].items()}))
    print(rec,o,flush=True)
