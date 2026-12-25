"""python3 judge.py <folder>: G-A0 and G-A1 as fixed in PLAN.md"""
import sys,os,json
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../../.."; D=sys.argv[1]; R={}
for a in "KAL":
    for w in range(1,6):
        try: r=json.load(open(f"{D}/{a}_w{w}.json"))
        except OSError: continue
        if not r.get("partial") and r["why"]!="limit": R[a,w]=r
same={w:({i:v["prog"] for i,v in R["K",w]["solved"].items()}=={i:v["prog"] for i,v in b["solved"].items()} and [h["nodes"] for h in R["K",w]["hist"]]==[h["nodes"] for h in b["hist"]]) for w in range(1,6) if ("K",w) in R for b in[json.load(open(f"{S}/results/LOOP2/B_int_latent_w{w}.json"))]}
print("G-A0  everything awake = stored arm B, answers and nodes:",same,"->","넘음" if len(same)==5 and all(same.values()) else "미달/미정")
ok=lambda a,w:{i for i,v in R[a,w]["solved"].items() if v["exact"]}; bad=lambda a,w:len(R[a,w]["solved"])-len(ok(a,w)); cpu=lambda a,w:R[a,w]["cpu"]; wk=lambda a,w:sum(R[a,w]["work"])
for w in range(1,6):
    print(f"world {w}:",{a:dict(solved=len(ok(a,w)),wrong=bad(a,w),cpu=round(cpu(a,w),1),work=round(wk(a,w)/1e6,1),cycles=len(R[a,w]["hist"]),kept=len(R[a,w]["inv"]),backward_cpu=round(sum(h["backward_cpu"] for h in R[a,w]["hist"]),1),wake_cpu=round(sum(h["cpu"] for h in R[a,w]["hist"] if h["woken_all"]),1)) for a in "KAL" if (a,w) in R})
def verdict(a):
    W=[w for w in range(1,6) if ("K",w) in R and (a,w) in R]
    if not W: return None
    c=sum(cpu(a,w) for w in W)/sum(cpu("K",w) for w in W); k=sum(wk(a,w) for w in W)/sum(wk("K",w) for w in W); lost=sum(len(ok("K",w)-ok(a,w)) for w in W); won=sum(len(ok(a,w)-ok("K",w)) for w in W); g=sum(len(ok(a,w)) for w in W); wr=sum(bad(a,w) for w in W)-sum(bad("K",w) for w in W); back=sum(h["backward_cpu"] for w in W for h in R[a,w]["hist"])/sum(h["backward_cpu"] for w in W for h in R["K",w]["hist"]); aw=sum(h["awake"]*h["cpu"] for w in W for h in R[a,w]["hist"])/max(1e-9,sum(h["kept"]*h["cpu"] for w in W for h in R[a,w]["hist"]))
    print(f"{a} against K on worlds {W}: total CPU x{c:.2f}, work x{k:.2f}, backward CPU x{back:.2f} | solved {g} of K's {sum(len(ok('K',w)) for w in W)}: lost {lost}, won {won}, net loss {lost-won} | extra wrong {wr} | awake share of kept laws, by CPU {aw:.2f}")
    return dict(full=len(W)==5,c=c,k=k,lost=lost,net=lost-won,solved=g,wrong=wr,cpu=sum(cpu(a,w) for w in W),pass_=c<.8 and k<.8 and lost<=1,split=(c<.8)!=(k<.8) and lost<=1)
a,l=verdict("A"),verdict("L"); t=lambda v:"미정" if not v or not v["full"] else "넘음" if v["pass_"] else "미정 (the two measures disagree)" if v["split"] else "미달"
print("G-A1  A:",t(a),"| the same numbers for L (recency):",t(l))
if a and l and a["full"] and l["full"]: print("simple first: A is kept only if it solves at least 2 more than L, or solves no fewer at 0.9 of L's CPU or less ->","A" if a["solved"]>=l["solved"]+2 or (a["solved"]>=l["solved"] and a["cpu"]<=.9*l["cpu"]) else "L (the simple rule)")
print("total CPU of all arms",round(sum(r["cpu"] for r in R.values())),"s")
