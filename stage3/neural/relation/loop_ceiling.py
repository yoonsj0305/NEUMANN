"""PLAN 5. The base goes on from where it stopped, with the hidden laws added as PROBLEMS (never as programs). A ceiling for perfect gathering."""
import sys,os,json,random,time,ast
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../.."; sys.path[:0]=[S_,S_+"/arch/discovery"]; import loop2 as G; from window import worlds,callers
P=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p); t0=time.process_time(); want=set(map(int,sys.argv[1].split(","))); K=0
for name,w,C,hid,seed,hs,posed,sb,so in worlds():
    if name!="LOOP-2 list" or w not in want: continue
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); sol={int(k):P(v["prog"]) for k,v in b["solved"].items()}; rp=random.Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}
    def keep(p):
        k=f(p)
        if k not in B and not all(v is None for v in k): B.add(k); inv.append(p)
    for h in b["hist"]:
        for i in h["solved_now"]: keep(sol[i])
    T={i:G.make_task(C[i][2],hid,f"{seed}:{i}") for i in posed}; T.update({} if sys.argv[2:]==["alone"] else {h:G.make_task(C[h][2],hid,f"middle:{seed}:{h}") for h in hs}); done=set(sol); new=[]; bud=30000; nv=G.Inverses(); mid=[]
    for rnd in range(14):
        voc=list(G.UNARY)+[("I",k) for k in range(len(inv))]; cs={o:2 for o in voc+list(G.BINARY)}; now=[]
        for i in [j for j in T if j not in done]:
            p,_=G.solve(T[i],voc,inv,bud,cs)
            if p is not None: now.append((i,p)); done.add(i)
        un=[j for j in T if j not in done]
        if un:
            for i,p,_ in G.bidir_stage(T,un,voc,inv,nv,min(bud,150000),cs)[0]: now.append((i,p)); done.add(i)
        for i,p in now: keep(p); (mid if i in hs else new).append((rnd,i,all(G.safe(p,x,inv)==y for x,y in T[i]["final"])))
        if not now:
            if bud>=240000: break
            bud*=2
    print("world",w,"solved by the base",len(sol),"| new problems",[(r,i) for r,i,o in new],"right",sum(o for *_,o in new),"| hidden laws turned into programs",[(r,i) for r,i,_ in mid],"of",len(hs),"| O",len(so&set(posed)),"| CPU",round(time.process_time()-t0),flush=True)
