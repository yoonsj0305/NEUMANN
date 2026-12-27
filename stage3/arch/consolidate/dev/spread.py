"""After the verdict, explanation only: how much of the saving sits in one world, and what 12 worlds like these five would show. No engine is run."""
import json,random,math,os
H=os.path.dirname(os.path.abspath(__file__)); R={(a,w):json.load(open(f"{H}/run/{a}_w{w}.json")) for a in "KAL" for w in range(1,6)}
f={"CPU":lambda r:r["cpu"],"work":lambda r:sum(r["work"])}
for a in "AL":
    for n,g in f.items():
        x=[(g(R[a,w]),g(R["K",w])) for w in range(1,6)]; rt=lambda s:sum(p for p,_ in s)/sum(q for _,q in s); rnd=random.Random(1); ups=[]
        b=sorted(rt([rnd.choice(x) for _ in x]) for _ in range(5000))
        for _ in range(400):
            t=[rnd.choice(x) for _ in range(12)]; bb=sorted(rt([rnd.choice(t) for _ in t]) for _ in range(400)); ups.append(bb[389])
        print(a,n,"by world",[round(p/q,2) for p,q in x],"| sum %.2f, resampled worlds %.2f to %.2f | geometric mean %.2f | without world 4 %.2f | share of the saving from world 4 %.0f%% | P2 (upper < 0.9) in %.0f%% of 12-world draws from these five"%(rt(x),b[125],b[4874],math.exp(sum(math.log(p/q) for p,q in x)/5),rt([v for i,v in enumerate(x) if i!=3]),100*(x[3][1]-x[3][0])/sum(q-p for p,q in x),100*sum(u<.9 for u in ups)/len(ups)))
for w in range(1,6):
    print("world",w,"CPU microseconds per counted step",{a:round(1e6*R[a,w]["cpu"]/sum(R[a,w]["work"]),2) for a in "KAL"},"backward CPU per awake count at the largest pool",{a:[(h["awake"],round(h["backward_cpu"],1)) for h in R[a,w]["hist"] if h["budget"]>=240000] for a in "KAL"})
cost=lambda a:sum(R[a,w]["cpu"] for w in range(1,6)); wake=lambda a:sum(h["cpu"] for w in range(1,6) for h in R[a,w]["hist"] if h["woken_all"]); print("waking share of all compute",{a:round(wake(a)/cost(a),2) for a in "AL"})
