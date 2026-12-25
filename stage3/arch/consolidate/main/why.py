"""After the stop, explanation only: where the work measure falls short. Stored records and one timing without the engine; nothing is refitted and nothing is rerun."""
import json,os,timeit,random
H=os.path.dirname(os.path.abspath(__file__)); P=(80,100,200,10,20); wk=lambda m:sum(a*b for a,b in zip(m,P))/1e9; T={}
for w in(1,2,5,4):
    for a in "KL":
        r=json.load(open(f"{H}/check/check_{a}_w{w}.json")); d=json.load(open(f"{H}/../dev/run/{a}_w{w}.json"))["hist"][:len(r["hist"])]
        fc=sum(h["forward_cpu"] for h in r["hist"]); bc=sum(h["backward_cpu"] for h in r["hist"]); fw=sum(wk(h["forward_m"]) for h in r["hist"]); bw=r["work"]-fw; t=T.setdefault(a,[0]*4); T[a]=[x+y for x,y in zip(t,(fc,fw,bc,bw))]
        print(f"world {w} {a}: forward work/CPU {fw/fc:.2f}, backward {bw/bc:.2f} | forward share of CPU {fc/(fc+bc):.2f} | CPU against the development run x{r['cpu']/sum(h['cpu'] for h in d):.2f}")
print("all",{a:(round(t[1]/t[0],2),round(t[3]/t[2],2)) for a,t in T.items()},"forward, backward work/CPU")
r=random.Random(1); B=lambda a,b:a+b; big=lambda v:v>10**15
for n in(8,40,80):
    a,b=[tuple(r.randrange(999) for _ in range(n)) for _ in "ab"]; seen=set(); s=min(timeit.repeat("nv=tuple(B(p,q) for p,q in zip(a,b)); any(big(t) for t in nv); nv in seen",globals=dict(a=a,b=b,B=B,big=big,seen=seen),number=50000,repeat=5))/50000*1e9; print(f"one value of {n} elements: {s:.0f} ns, {s/n:.0f} ns an element (price used: 100)")
