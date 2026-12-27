"""PLAN 1. The needed laws of the five list worlds handed to the unchanged base as problems. A ceiling: we give the middle problem."""
import sys,os,json,random,time,ast
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../.."; sys.path[:0]=[S_,S_+"/arch/discovery"]; import loop2 as G; from window import worlds,callers
P=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p); t0=time.process_time(); tot=ok=0
for name,w,C,hid,seed,hs,posed,sb,so in worlds():
    if name!="LOOP-2 list": continue
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); sol={int(k):P(v["prog"]) for k,v in b["solved"].items()}; rp=random.Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}
    for h in b["hist"]:
        for i in h["solved_now"]:
            k=f(sol[i])
            if k not in B and not all(v is None for v in k): B.add(k); inv.append(sol[i])
    voc=list(G.UNARY)+[("I",k) for k in range(len(inv))]; cs={o:2 for o in voc+list(G.BINARY)}; nv=G.Inverses()
    for h in hs:
        if not any(i not in sb and i in so for i in callers(C,posed,h)): continue
        T=G.make_task(C[h][2],hid,f"middle:{seed}:{h}"); tot+=1; got=None; t=time.process_time(); calls=[i for i in __import__("re").findall(r"\('I', (\d+)",repr(C[h][2]))]
        for bud in(30000,120000,480000):
            p,n=G.solve(T,voc,inv,bud,cs)
            if p is None: r=G.bidir_stage({0:T},[0],voc,inv,nv,min(bud,150000),cs); p=r[0][0][1] if r[0] else None
            if p is not None: got=(bud,p,all(G.safe(p,x,inv)==y for x,y in T["final"])); break
        ok+=got is not None and got[2]; print("world",w,"law",h,"built on law",calls,"which the base had",["solved" if int(c) in sb else "NOT solved" for c in calls],"->",("found at %d, right on long lists %s: %s"%(got[0],got[2],got[1])) if got else "not found","| CPU",round(time.process_time()-t),flush=True)
print("needed laws the base turns into a program when handed as a problem:",ok,"of",tot,"| CPU",round(time.process_time()-t0))
