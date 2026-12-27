"""The missing arm of LOOP-2: backward search WITHOUT memory, and beside it the arm with neither, both from the same forward runs. All computing functions are loop2.py's own, imported.
What "no memory" removes: a solved law is not added to the operations (nothing learned on one task reaches another). What stays: the bank and seen-set inside a search, the pool shared by the tasks of one
stage, the tables of inverses of the BASE operations, the list of solved tasks. Without memory a repeated budget repeats the same work, so the budget always doubles (the stored arm F repeats it; here it does not).
  python3 run.py <out folder> <limit, CPU seconds> <int|list>"""
import sys,os,json,time,ast,resource
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../.."; sys.path.insert(0,S); import loop2 as G
OUT,LIM=sys.argv[1],float(sys.argv[2]); t0=time.process_time(); used=lambda:time.process_time()-t0; J=lambda a,d,w:json.load(open(f"{S}/results/LOOP2/{a}_{d}_latent_w{w}.json"))
class World:
    def __init__(s,dom,w):
        s.dom,s.w=dom,w; G.set_domain(dom); s.f=J("F",dom,w); s.C,s.hid=G.make_world(s.f["seed"],"latent"); G.HIDDEN=s.hid; s.T=[G.make_task(p,s.hid,f"{s.f['seed']}:{i}") for i,(_,_,p) in enumerate(s.C)]; s.posed=s.f["posed"]; s.invs=G.Inverses(); s.F={}; s.V={}; s.lev=[]; s.ratio=None
        s.old={int(i):(v["prog"],s.f["hist"][v["cycle"]]["budget"]) for i,v in s.f["solved"].items()}
    def level(s,b,arms="FV"):
        """one budget: forward for every task some arm still needs, then the backward stage of arm V"""
        G.set_domain(s.dom); G.HIDDEN=s.hid; voc=list(G.UNARY); cs={o:2 for o in voc+list(G.BINARY)}; r=dict(budget=b,arms=arms,F_cpu=0.,V_cpu=0.,F_new=[],V_new=[],F_nodes=0)
        for i in s.posed:
            f,v="F" in arms and i not in s.F,"V" in arms and i not in s.V
            if not(f or v): continue
            t=time.process_time(); p,n=G.solve(s.T[i],voc,[],b,cs); c=time.process_time()-t; r["F_nodes"]+=n if f else 0
            if f: r["F_cpu"]+=c
            if v: r["V_cpu"]+=c
            if p is not None:
                if f: s.F[i]=dict(prog=repr(p),budget=b); r["F_new"].append(i)
                if v: s.V[i]=dict(prog=repr(p),budget=b,via="forward"); r["V_new"].append(i)
        if "V" in arms:
            t=time.process_time(); un=[i for i in s.posed if i not in s.V]; z=G.bidir_stage(s.T,un,voc,[],s.invs,min(b,G.POOL_CAP) if b<=960000 else G.POOL_CAP*(b//960000),cs); r["V_cpu"]+=time.process_time()-t; r["back_cpu"]=time.process_time()-t
            for i,full,c in z[0]: s.V[i]=dict(prog=repr(full),budget=b,via="bidir"); r["V_new"].append(i)
        s.lev.append(r); s.save()
    def save(s):
        for D in(s.F,s.V):
            for i,v in D.items():
                if "exact" not in v: p=ast.literal_eval(v["prog"]) if v["prog"]!="'x'" else "x"; v["exact"]=all(G.safe(p,x,[])==y for x,y in s.T[i]["final"])
        json.dump(dict(domain=s.dom,world=s.w,posed=s.posed,levels=s.lev,F=s.F,V=s.V,ratio=s.ratio,same_as_stored_F=s.same(),cpu_total=round(used(),1)),open(f"{OUT}/{s.dom}_w{s.w}.json","w"))
    def same(s):
        """implementation check: up to the old cap the forward answers must be those of the stored arm F, at the same budgets"""
        top=max([l["budget"] for l in s.lev if "F" in l["arms"]],default=0); a={i:(v["prog"],v["budget"]) for i,v in s.F.items() if v["budget"]<=960000}; b={i:v for i,v in s.old.items() if v[1]<=top}; return a==b
    def calibrate(s):
        """this machine against the old one, on identical work: stored F, CPU of the first cycle at each budget; tasks not solved before are the same"""
        old=new=0; seen=set()
        for h in s.f["hist"]:
            if h["budget"] in seen: continue
            seen.add(h["budget"]); l=[l for l in s.lev if l["budget"]==h["budget"]]
            if l and l[0]["F_nodes"]==h["nodes"]: old+=h["cpu"]; new+=l[0]["F_cpu"]
        s.ratio=new/old if old else None
if __name__=="__main__":
    os.makedirs(OUT,exist_ok=True); W=[World(d,w) for d in(sys.argv[3],) for w in range(1,6)]
    for s in W:
        for b in(30000,60000,120000,240000,480000,960000):
            if used()>LIM: break
            s.level(b)
        s.calibrate(); s.save(); print(s.dom,s.w,"F",len(s.F),"V",len(s.V),"same as stored F",s.same(),"ratio",s.ratio and round(s.ratio,2),"CPU so far",round(used()),flush=True)
    # equal compute: arms F and V get further doublings while the next level still fits into what arm B spent in that world; cheapest first
    while True:
        best=None
        for s in W:
            if not s.ratio: continue
            T=J("B",s.dom,s.w)["cpu"]*s.ratio
            for a in "FV":
                L=[l for l in s.lev if a in l["arms"]]; c=sum(l[a+"_cpu"] for l in L); nxt=2*L[-1][a+"_cpu"]; b=2*L[-1]["budget"]
                if b<=7680000 and c+nxt<=T and used()+nxt<=LIM and (best is None or nxt<best[0]): best=(nxt,s,a,b)
        if not best: break
        _,s,a,b=best; s.level(b,a); print("more:",s.dom,s.w,a,b,"F",len(s.F),"V",len(s.V),"CPU so far",round(used()),flush=True)
    print("END CPU",round(used()),"memory MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
