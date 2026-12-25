"""Second count, written apart from judge.py, and where the compute went. Explanation only; changes no verdict.  python3 look.py <folder>"""
import sys,json,collections
D=sys.argv[1]; B="/home/claude/neumann/stage3/results/LOOP2/B_int_latent_w%d.json"; tot=collections.defaultdict(lambda:collections.Counter()); prev={}
for w in(1,2,3,4,5):
    b=json.load(open(B%w)); st={i for i,v in b["solved"].items() if v["final_exact"]}
    for a in "KAL":
        try: r=json.load(open(f"{D}/{a}_w{w}.json"))
        except OSError: continue
        if r.get("partial"): print(w,a,"not finished",[round(h["cpu"]) for h in r["hist"]]); continue
        t=tot[a]; H=r["hist"]; s={i for i,v in r["solved"].items() if v["exact"]}
        t["worlds"]+=1; t["solved"]+=len(s); t["lost_vs_stored"]+=len(st-s); t["won_vs_stored"]+=len(s-st)
        for h in H:
            k="wake" if h["woken_all"] else "climb" if not h["solved_now"] else "fruitful"; t["cpu "+k]+=h["cpu"]; t["cycles "+k]+=1; t["cpu"]+=h["cpu"]; t["forward"]+=h["forward_cpu"]; t["backward"]+=h["backward_cpu"]; t["keeping"]+=h["keeping_cpu"]
        for n,x in zip(["values","lookups","table entries","meetings","meet lookups","checks","keeping steps"],r["work"]): t["work "+n]+=x
        t["laws kept"]+=len(r["inv"]); t["laws ever called"]+=len(r["called"]); t["solved in the waking cycles"]+=sum(len(h["solved_now"]) for h in H if h["woken_all"])
        print(w,a,"| cycle: budget/awake of kept/solved/CPU |"," ".join(f"{h['budget']//1000}k/{h['awake']}of{h['kept']}/{len(h['solved_now'])}/{h['cpu']:.0f}{'W' if h['woken_all'] else ''}" for h in H),"| solved in the waking cycle",[i for h in H if h["woken_all"] for i in h["solved_now"]])
        prev[a,w]=s
    if ("A",w) in prev: print("   A lost",sorted(prev["K",w]-prev["A",w],key=int),"won",sorted(prev["A",w]-prev["K",w],key=int),"| L lost",sorted(prev["K",w]-prev.get(("L",w),set()),key=int),"won",sorted(prev.get(("L",w),set())-prev["K",w],key=int))
for a,t in tot.items(): print(a,{k:round(v,1) for k,v in t.items()})
