import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from eye import *
class Blank:                                                                                       # the same proposer without any teaching: likeness of the raw waves
    def __call__(s,x,i): h=look(x,i)[:,:-1]; h=h-h.mean(1,keepdims=True); return h/np.sqrt((h*h).sum(1,keepdims=True)+1e-6)
v=[]
for rec in DEV:
    x=signal(rec); b=beats(rec); o=[]
    for seed in range(3): Sc=Beats(x); cur,info=explain(Sc,by_eye(Blank()),6.,seed=seed,most=6); o.append((float(max([match(Sc.t[c.kind>=0],b) for c in cur.C] or [0])),info["bits"],len(cur.C),info["stat"].get("new",[0,0])[0]))
    v+=o; print(rec,"untaught",o,flush=True)
print("untaught mean F1",round(np.mean([z[0] for z in v]),3),"found",sum(z[0]>=.8 for z in v),"of 15 bits",round(np.mean([z[1] for z in v])))
