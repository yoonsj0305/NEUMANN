"""Development check of CONSOLIDATE_CONTRACT (G-A0, G-A1): the five used integer worlds of LOOP-2, one process, one arm after the other.
  python3 run.py <out folder> <limit, CPU seconds>
Arms differ ONLY in the list of operations handed to the solver.   K everything awake (= stored arm B)   A called by a checked answer before, or kept in the last cycle   L kept in the last cycle only
The rule sees: which laws exist, in which cycle each was kept, which laws checked answers called. Nothing of the evaluator (true programs, last interval, layers) reaches it."""
import sys,os,json,time,random,resource
from base import *
RULE={"K":lambda k,j,born,called:True,"A":lambda k,j,born,called:k in called or born[k]>=j-1,"L":lambda k,j,born,called:born[k]>=j-1}
CAP,CYCLES=960000,20
def learn(tasks,ids,seed,rule,out=None,limit=1e9,start=30000,cap=CAP):
    t00=time.process_time(); w00=list(W); rp=random.Random(f"{seed}:probe"); P=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; G.PROBES=P; inv=[]; beh={G.behaviour("x",inv,P)}|{G.behaviour((o,"x"),inv,P) for o in G.UNARY}; invs=G.Inverses(); born={}; called=set(); solved={}; hist=[]; budget=start; full=False; why="cycles"
    for j in range(CYCLES):
        if time.process_time()>limit: why="limit"; break
        t0=time.process_time(); w0=list(W); awake=[k for k in range(len(inv)) if full or rule(k,j,born,called)]; vocab=list(G.UNARY)+[("I",k) for k in awake]; cs={o:2 for o in vocab+list(G.BINARY)}; now=[]; nodes=0
        for i in ids:
            if i in solved: continue
            p,n=G.solve(tasks[i],vocab,inv,budget,cs); nodes+=n; W[0]+=n*len(tasks[i]["train"])
            if p is not None: solved[i]=dict(cycle=j,via="forward",prog=p); now.append(i)
        t1=time.process_time(); un=[i for i in ids if i not in solved]; r=G.bidir_stage(tasks,un,vocab,inv,invs,min(budget,G.POOL_CAP),cs); nodes+=r[-1]; W[0]+=r[-1]*sum(len(tasks[i]["train"]) for i in un)
        for i,q,c in r[0]: solved[i]=dict(cycle=j,via="bidir",prog=q); now.append(i)
        t2=time.process_time()
        for i in now:                                             # knowledge keeping: nothing is ever removed from inv
            a=set(); G.refs(solved[i]["prog"],a); called|=a; b=G.behaviour(solved[i]["prog"],inv,P); W[6]+=len(P)+len(a)
            if b in beh or all(v is None for v in b): continue
            beh.add(b); inv.append(solved[i]["prog"]); born[len(inv)-1]=j
        W[6]+=len(inv); t3=time.process_time()
        hist.append(dict(cycle=j,budget=budget,kept=len(born) if not now else sum(born[k]<j for k in born),awake=len(awake),woken_all=full,solved_now=now,nodes=nodes,forward_cpu=round(t1-t0,3),backward_cpu=round(t2-t1,3),keeping_cpu=round(t3-t2,4),cpu=t3-t0,work=[a-b for a,b in zip(W,w0)]))
        if out: out(hist)
        if len(solved)==len(ids): why="all solved"; break
        if now: continue
        if budget<cap: budget=min(cap,budget*2); continue
        if full or len(awake)==len(inv): why="end"; break
        full=True                                                  # largest budget, nothing new: wake everything; it stays awake until a cycle brings nothing
    return dict(why=why,inv=[repr(p) for p in inv],born=born,called=sorted(called),solved=solved,hist=hist,cpu=time.process_time()-t00,work=[a-b for a,b in zip(W,w00)])
if __name__=="__main__":
    D,LIM=sys.argv[1],float(sys.argv[2]); os.makedirs(D,exist_ok=True); resource.setrlimit(resource.RLIMIT_CPU,(int(LIM)+280,int(LIM)+285))
    for w in(1,2,5,3,4):
        r=json.load(open(f"{S}/results/LOOP2/B_int_latent_w{w}.json"))
        for arm in "KAL":
            if time.process_time()>LIM: print("limit before",w,arm,flush=True); continue
            G.set_domain("int"); C,hid=G.make_world(r["seed"],"latent"); G.HIDDEN=hid; T=[G.make_task(p,hid,f"{r['seed']}:{i}") for i,(_,_,p) in enumerate(C)]; f=f"{D}/{arm}_w{w}.json"
            q=learn(T,r["posed"],r["seed"],RULE[arm],lambda h:json.dump(dict(partial=True,arm=arm,world=w,hist=h),open(f,"w")),LIM); I=[eval(p) if p!="'x'" else "x" for p in q["inv"]]
            q["solved"]={i:dict(cycle=v["cycle"],via=v["via"],prog=repr(v["prog"]),exact=all(G.safe(v["prog"],x,I)==y for x,y in T[i]["final"])) for i,v in q["solved"].items()}; json.dump(dict(q,arm=arm,world=w,posed=r["posed"],ran_so_far=round(time.process_time())),open(f,"w")); print("world",w,arm,q["why"],"cycles",len(q["hist"]),"CPU so far",round(time.process_time()),flush=True)
            if arm=="K" and q["why"]!="limit" and ({str(i):v["prog"] for i,v in q["solved"].items()}!={i:v["prog"] for i,v in r["solved"].items()} or [h["nodes"] for h in q["hist"]]!=[h["nodes"] for h in r["hist"]]): sys.exit(f"G-A0 missed on world {w}: stop, nothing is changed")
    print("END",round(time.process_time()),"s, memory",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,"MB",flush=True)
