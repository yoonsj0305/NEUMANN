"""RECENCY_CONTRACT, one arm on one world in a fresh process.   python3 run.py <seed> <K|L> <out.json> <CPU s after which no cycle starts> <most cycles>
K hands every law to the solver, L only the laws kept in the last cycle. Same rule as arch/consolidate/dev/run.py (commit 97c678a9); arm A removed."""
import sys,json,time,random,resource
from base import *
RULE={"K":lambda k,j,born:True,"L":lambda k,j,born:born[k]>=j-1}
CAP,CYCLES=960000,20
def learn(tasks,ids,seed,rule,out=None,limit=1e9,start=30000,cap=CAP,cycles=CYCLES):
    LAW.clear(); t00=time.process_time(); m00=list(M); rp=random.Random(f"{seed}:probe"); P=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; G.PROBES=P; inv=[]; beh={G.behaviour("x",inv,P)}|{G.behaviour((o,"x"),inv,P) for o in G.UNARY}; invs=G.Inverses(); born={}; solved={}; hist=[]; budget=start; full=False; why="cycles"
    for j in range(cycles):
        if time.process_time()>limit: why="limit"; break
        t0=time.process_time(); m0=list(M); awake=[k for k in range(len(inv)) if full or rule(k,j,born)]; M[4]+=len(inv); kept=len(inv); vocab=list(G.UNARY)+[("I",k) for k in awake]; cs={o:2 for o in vocab+list(G.BINARY)}; now=[]; nodes=0
        for i in ids:
            if i in solved: continue
            p,n=G.solve(tasks[i],vocab,inv,budget,cs); nodes+=n
            if p is not None: solved[i]=dict(cycle=j,via="forward",prog=p); now.append(i)
        t1=time.process_time(); m1=list(M); r=G.bidir_stage(tasks,[i for i in ids if i not in solved],vocab,inv,invs,min(budget,G.POOL_CAP),cs); nodes+=r[-1]
        for i,q,c in r[0]: solved[i]=dict(cycle=j,via="bidir",prog=q); now.append(i)
        t2=time.process_time()
        for i in now:                                             # keeping: a law is added, none is ever removed
            b=G.behaviour(solved[i]["prog"],inv,P)
            if b in beh or all(v is None for v in b): continue
            beh.add(b); inv.append(solved[i]["prog"]); born[len(inv)-1]=j
        t3=time.process_time(); hist.append(dict(cycle=j,budget=budget,kept=kept,awake=len(awake),woken_all=full,solved_now=now,nodes=nodes,forward_cpu=t1-t0,backward_cpu=t2-t1,keeping_cpu=t3-t2,cpu=t3-t0,forward_m=[a-b for a,b in zip(m1,m0)],m=[a-b for a,b in zip(M,m0)]))
        if out: out(hist)
        if len(solved)==len(ids): why="all solved"; break
        if now: continue
        if budget<cap: budget=min(cap,budget*2); continue
        if full or len(awake)==len(inv): why="end"; break
        full=True                                                  # largest budget and nothing new: wake everything
    return dict(why=why,inv=[repr(p) for p in inv],born=born,solved=solved,hist=hist,cpu=time.process_time()-t00,m=[a-b for a,b in zip(M,m00)])
def world(seed):
    G.set_domain("int"); C,hid=G.make_world(seed,"latent"); G.HIDDEN=hid; return [G.make_task(p,hid,f"{seed}:{i}") for i,(_,_,p) in enumerate(C)],[i for i,(_,q,_) in enumerate(C) if q]
if __name__=="__main__":
    seed,arm,f,lim,cyc=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),int(sys.argv[5]); resource.setrlimit(resource.RLIMIT_CPU,(int(lim)+150,int(lim)+155)); T,ids=world(seed)
    q=learn(T,ids,seed,RULE[arm],lambda h:json.dump(dict(partial=True,arm=arm,seed=seed,hist=h),open(f,"w")),lim,cycles=cyc); I=[eval(p) if p!="'x'" else "x" for p in q["inv"]]
    q["solved"]={i:dict(cycle=v["cycle"],via=v["via"],prog=repr(v["prog"]),exact=all(G.safe(v["prog"],x,I)==y for x,y in T[i]["final"])) for i,v in q["solved"].items()}
    json.dump(dict(q,arm=arm,seed=seed,posed=ids,work=work(q["m"]),memory_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024),open(f,"w"))
