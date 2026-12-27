"""G0 driver. The solver, the backward stage, the verifier and the whole-law memory are loop2.py's own functions, imported; the learning loop is loop2.run_condition for arm B, copied, with a list of learning tasks.
  python3 run.py same <w>              implementation check: the stored LOOP-2 run (int, arm B, world w) must come out identical
  python3 run.py world <base> <k> <out>  one G0 world: learn (R), then five single passes from the SAME final state"""
import sys,os,json,random,time,resource
from world import *
HERE=os.path.dirname(os.path.abspath(__file__)); CAP=960000; STOP=600.        # STOP: no new learning cycle after this many CPU seconds (fixed before the run)
def learn(tasks,ids,seed,stop=None,cycles=12,budget=30000,cap=CAP):
    rp=random.Random(f"{seed}:probe"); P=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; G.PROBES=P; inv=[]; vocab=list(G.UNARY); beh={G.behaviour("x",inv,P)}|{G.behaviour((o,"x"),inv,P) for o in G.UNARY}; invs=G.Inverses(); solved={}; hist=[]; why="end"; t00=time.process_time()
    def add(p):
        b=G.behaviour(p,inv,P)
        if b in beh or all(v is None for v in b): return
        beh.add(b); inv.append(p); vocab.append(("I",len(inv)-1))
    for cyc in range(cycles):
        if stop and time.process_time()-t00>stop: why="cpu stop"; break
        t0=time.process_time(); cs={o:2 for o in vocab+list(G.BINARY)}; now=[]; nodes=0
        for i in ids:
            if i in solved: continue
            p,n=G.solve(tasks[i],vocab,inv,budget,cs); nodes+=n
            if p is not None: solved[i]=dict(cycle=cyc,via="forward",prog=p); now.append(i)
        un=[i for i in ids if i not in solved]; r=G.bidir_stage(tasks,un,vocab,inv,invs,min(budget,G.POOL_CAP),cs); nodes+=r[-1]
        for i,full,c in r[0]: solved[i]=dict(cycle=cyc,via="bidir",prog=full); now.append(i)
        for i in now: add(solved[i]["prog"])
        hist.append(dict(cycle=cyc,solved_now=now,nodes=nodes,cpu=round(time.process_time()-t0,2),vocab=len(vocab),budget=budget))
        if len(solved)==len(ids): break
        if not now:
            if budget>=cap: break
            budget=min(cap,budget*2)
    return dict(inv=inv,vocab=vocab,invs=invs,solved=solved,hist=hist,why=why,P=P,cpu=round(time.process_time()-t00,1))
def one_pass(tasks,ids,st,extra=(),k=1):
    """every task once, forward then backward, from a frozen state plus the operations `extra`; nothing is learned. k: how many times the usual work"""
    t0=time.process_time(); inv=st["inv"]+list(extra); vocab=st["vocab"]+[("I",len(st["inv"])+j) for j in range(len(extra))]; invs=G.Inverses(); invs.tab.update(st["invs"].tab) ; cs={o:2 for o in vocab+list(G.BINARY)}; out={}; nodes=0
    for i in ids:
        p,n=G.solve(tasks[i],vocab,inv,CAP*k,cs); nodes+=n
        if p is not None: out[i]=("forward",p)
    un=[i for i in ids if i not in out]
    if un:
        r=G.bidir_stage(tasks,un,vocab,inv,invs,G.POOL_CAP*k,cs); nodes+=r[-1]
        for i,full,c in r[0]: out[i]=("bidir",full)
    return dict(solved={i:dict(via=v,prog=repr(p),exact=all(G.safe(p,x,inv)==y for x,y in tasks[i]["final"])) for i,(v,p) in out.items()},ids=list(ids),nodes=nodes,cpu=round(time.process_time()-t0,1),extra=[list(e) for e in extra])
def tasks_of(C,hid,seed): return [G.make_task(p,hid,f"{seed}:{i}") for i,(_,_,p) in enumerate(C)]
if __name__=="__main__":
    if sys.argv[1]=="same":
        w=int(sys.argv[2]); r=json.load(open(f"{S}/results/LOOP2/B_int_latent_w{w}.json")); G.set_domain("int"); C,hid=G.make_world(r["seed"],"latent"); G.HIDDEN=hid; T=tasks_of(C,hid,r["seed"]); a=learn(T,r["posed"],r["seed"])
        same={str(i):repr(v["prog"]) for i,v in a["solved"].items()}=={i:v["prog"] for i,v in r["solved"].items()} and [h["nodes"] for h in a["hist"]]==[h["nodes"] for h in r["hist"]]; print("world",w,"identical answers and nodes:",same,"| CPU",a["cpu"],"then",r["cpu"]); sys.exit(not same)
    _,_,base,k,out=sys.argv; seed,(C,hid,L,E,call)=world(base,k); G.HIDDEN=hid; T=tasks_of(C,hid,seed); h2=[h for h in call if C[h][0]==2]; h4=[h for h in call if C[h][0]==4]; e5=[i for i in E if C[i][0]==5]; l5=[i for i in L if C[i][0]==5]
    a=learn(T,L,seed,STOP); H=lambda q:[("H",h,"x") for h in q]
    rec=dict(seed=seed,levels=[l for l,_,_ in C],learn=L,eval=E,callers=call,concepts=[repr(p) for _,_,p in C],why=a["why"],learn_cpu=a["cpu"],hist=a["hist"],inv=[repr(p) for p in a["inv"]],
        solved={i:dict(cycle=v["cycle"],via=v["via"],prog=repr(v["prog"]),exact=all(G.safe(v["prog"],x,a["inv"])==y for x,y in T[i]["final"])) for i,v in a["solved"].items()}); passes={}; json.dump(dict(rec,passes=passes),open(out,"w"))
    todo=[i for i in l5 if i not in a["solved"]]
    # wrong principles: four from a world of another seed, same layers, expanded to base operations
    _,(C2,hid2,_,_,call2)=world(base+":other",k)
    def full(p): return p if p=="x" else sub(full(hid2[p[1]]),full(p[2])) if p[0]=="I" else (p[0],)+tuple(full(c) for c in p[1:])
    def sub(b,u): return u if b=="x" else (b[0],)+tuple(sub(c,u) for c in b[1:])
    other=[full(hid2[h]) for h in call2]
    judged=(("layer2 given l5",todo,H(h2),1),("plain l5+e5",todo+e5,(),1),("both given e5",e5,H(h2+h4),1),("eight times e5",e5,(),8)); record=(("layer2 given e5",e5,H(h2),1),("other world e5",e5,other,1))
    import fcntl; lock=open("/tmp/g0_eight.lock","w")
    for name,ids,extra,q in judged+record:
        if (name,ids,extra,q) in record and time.process_time()>1900: passes[name]="skipped: CPU"; continue
        if q>1: fcntl.flock(lock,fcntl.LOCK_EX)               # the large pass needs up to about 3 GB: one at a time
        try: passes[name]=one_pass(T,ids,a,extra,q)
        except MemoryError: passes[name]="memory"
        if q>1: fcntl.flock(lock,fcntl.LOCK_UN)
        json.dump(dict(rec,passes=passes,cpu=round(time.process_time(),1),maxrss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024),open(out,"w"))
    open(out+".done","w").write("done")
