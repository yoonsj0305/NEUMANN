"""Before writing contract A: where did the base (memory + backward + check) spend its computing, and which part could resting laws save at all?  Stored records only.  python3 cost.py"""
import json,os,math,collections
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../.."); J=lambda f:json.load(open(f"{S}/{f}"))
R=[("LOOP-2 int",w,J(f"results/LOOP2/B_int_latent_w{w}.json"),J(f"results/LOOP2/F_int_latent_w{w}.json")) for w in range(1,6)]+[("G0",w,J(f"combine/g0/run/w{w}.json"),None) for w in(1,2,3,4)]
T=collections.defaultdict(collections.Counter); fit=collections.defaultdict(list)
for n,w,r,f in R:
    H=r["hist"]; c=sum(h["cpu"] for h in H); last=max((k for k,h in enumerate(H) if h["solved_now"]),default=-1); t=T[n]; t["CPU"]+=c; t["cycles that solved something"]+=sum(h["cpu"] for h in H if h["solved_now"]); t["cycles that solved nothing"]+=sum(h["cpu"] for h in H if not h["solved_now"]); t["after the last answer"]+=sum(h["cpu"] for h in H[last+1:])
    # CPU of one node in a forward search: base arm F of the same world (no backward stage); G0 has none, so the mean of the others on this machine is used
    rate=sum(h["cpu"] for h in f["hist"])/sum(h["nodes"] for h in f["hist"]) if f else 4.4e-6
    fw=sum(h["nodes"] for h in H)*rate; t["forward, estimated"]+=min(fw,c); t["backward stage and tables, estimated"]+=max(0,c-fw)
    print(f"{n} {w}: total {c:.0f} s |",[(h["budget"]//1000,h["vocab"],len(h["solved_now"]),round(h["cpu"])) for h in H])
for n,t in T.items(): print(n,{k:f"{v:.0f} s ({100*v/t['CPU']:.0f}%)" for k,v in t.items()})
