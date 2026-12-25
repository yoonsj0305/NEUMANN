"""G1. python3 g1.py <out folder> <CPU cap s>.  This file holds the world only to answer questions; the learner gets the callables."""
import sys,os,json,ast,random,time,resource
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../../.."; sys.path[:0]=[S_,H]; import loop2 as G; from choose import *
D,CAPS=sys.argv[1],float(sys.argv[2]); os.makedirs(D); L=lib(); P=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p); G.set_domain("list")
for w in range(1,6):
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); C,hid=G.make_world(b["seed"],"latent"); ids=b["posed"]; sol={int(k):P(v["prog"]) for k,v in b["solved"].items()}
    rp=random.Random(f"{b['seed']}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}
    for h in b["hist"]:
        for i in h["solved_now"]:
            k=f(sol[i])
            if k not in B and not all(v is None for v in k): B.add(k); inv.append(sol[i])
    assert len(inv)==b["n_ops"]
    for a in("D","S1","S2_20000","S2_60000","S2_200000","R"):
        if time.process_time()>CAPS: print("cap before",w,a,flush=True); continue
        t=time.process_time(); s=Learner(G.UNARY,G.BINARY,lambda k,v:G.safe(inv[k],v,inv),len(inv),len(ids),[n for n,i in enumerate(ids) if i in sol],lambda n,x:G.safe(C[ids[n]][2],x,hid)); o=Chooser(L,s,a.split("_")[0],600,int((a.split("_")+["0"])[1])).run(); o["cpu"]=time.process_time()-t
        json.dump(o,open(f"{D}/{a}_w{w}.json","w")); print(w,a,o["ended"],len(o["chosen"]),"CPU",round(o["cpu"],1),"total",round(time.process_time()),flush=True)
print("END",round(time.process_time()),"memory MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
