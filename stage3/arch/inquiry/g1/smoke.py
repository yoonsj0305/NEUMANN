"""Throw-away world: do the lines run, does the true outside give the true middle, what does it cost. Only here is the truth looked at while writing the program."""
import sys; sys.path[:0]=["/home/claude/neumann/stage3","/home/claude/neumann/stage3/arch/inquiry/g1","/home/claude/neumann/stage3/arch/discovery"]
import loop2 as G; from choose import *; import ast
seed=sys.argv[1]; r=G.run_condition("B",seed,"latent",12,30000,60000,lambda *a:0) if G.set_domain("list") is None else 0; C,hid=G.make_world(seed,"latent"); G.HIDDEN=hid; ids=r["posed"]; P=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p) if isinstance(p,str) else p
sol={int(k):P(v["prog"]) for k,v in r["solved"].items()}; rp=random.Random(f"{seed}:probe") if 0 else __import__("random").Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}
for h in r["hist"]:
    for i in h["solved_now"]:
        b=f(sol[i])
        if b not in B: B.add(b); inv.append(sol[i])
print("solved",len(sol),"of",len(ids),"laws",len(inv),flush=True); from window import callers; from ask import split
L=lib()
from score import forms
for arm in sys.argv[2:]:
    arm,order=(arm.split("-")+["least"])[:2]
    S=Learner(G.UNARY,G.BINARY,lambda k,v:G.safe(inv[k],v,inv),len(inv),len(ids),[n for n,i in enumerate(ids) if i in sol],lambda n,x:G.safe(C[ids[n]][2],x,hid)); c=Chooser(L,S,arm,400,200000,order); o=c.run()
    print(arm,order,{k:v for k,v in o.items() if k not in("chosen","stat")},flush=True); hs=[h for h in range(len(C)) if not C[h][1]]; F={h:forms(G,h,hid) for h in hs}
    for h in hs: cl=callers(C,ids,h); print("  principle",h,"callers",cl,"unsolved",[i for i in cl if i not in sol])
    for z in o["chosen"]: print("  ",[ids[p] for p in z["problems"]],z["shared"],len(z["table"]),z["outside"][:60],"|",(z["partner"] or "")[:60],"=>",{h:[n for n,g in F[h].items() if all(g(tuple(u))==tuple(v) for u,v in z["table"])][:3] for h in hs if any(all(g(tuple(u))==tuple(v) for u,v in z["table"]) for g in F[h].values())})
