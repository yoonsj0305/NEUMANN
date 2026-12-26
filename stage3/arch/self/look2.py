"""Two more counts from the stored records.  python3 look2.py
 D  how soon is a kept law called for the first time, and how many laws are in the vocabulary when nobody calls them?
 E  G0, world by world: place of each hidden principle among the hubs, next to what giving the layer-2 principles opened there"""
import look; from look import *
print("D")
for name in("LOOP-2 list","LOOP-2 int","G0 int"):
    gap=collections.Counter(); alive=idle=0; late=0
    for nm,w,inv,ans,Q,hidden in worlds():
        if nm!=name: continue
        r=json.load(open(f"{S}/results/LOOP2/B_{nm.split()[1]}_latent_w{w}.json" if nm[0]=="L" else f"{S}/combine/g0/run/w{w}.json")); pr={int(k):P(v["prog"]) for k,v in r["solved"].items()}; born={}; first={}
        for h in r["hist"]:
            for i in h["solved_now"]:
                for k in refs(pr[i]): first.setdefault(k,h["cycle"])
            for i in h["solved_now"]:
                for k,p in enumerate(inv):
                    if p==pr[i] and k not in born: born[k]=h["cycle"]; break
        last=r["hist"][-1]["cycle"]
        for k in range(len(inv)):
            if k in first: gap[first[k]-born[k]]+=1
        for h in r["hist"]:
            a=[k for k in born if born[k]<h["cycle"]]; alive+=len(a)*h["cpu"]; idle+=sum(k not in first for k in a)*h["cpu"]
    print(f"  {name}: cycles from keeping a law to its first call {dict(sorted(gap.items()))} | share of the vocabulary's laws that are never called, weighted by CPU {100*idle/max(1e-9,alive):.0f}%")
print("E")
for nm,w,inv,ans,Q,hidden in worlds():
    if nm!="G0 int": continue
    d=json.load(open(f"{S}/combine/g0/run/w{w}.json")); memo={}
    def beh(p):
        if p not in memo: memo[p]=tuple(G.safe(p,x,[]) for x in Q)
        return memo[p]
    full=[M.full(p,inv) for p in inv]; cnt=collections.Counter(); ln={}; own={beh(f) for f in full}
    for f in full:
        s=set()
        for t in set(M.parts(f)):
            for q in M.cut(t)|{t}:
                if size(q)>1 and sum(v is not None for v in beh(q))>=20: s.add(beh(q)); ln[beh(q)]=min(ln.get(beh(q),99),size(q))
        for b in s: cnt[b]+=1
    cand=sorted((b for b in cnt if cnt[b]>1 and b not in own),key=lambda b:(-(cnt[b]-1)*(ln[b]-1),-cnt[b])); g=lambda n:{int(i) for i,v in d["passes"][n]["solved"].items() if v["exact"]}; opened=len(g("layer2 given l5")-g("plain l5+e5"))
    print(f"  world {w}: kept laws {len(inv)}, hubs {len(cand)} |",[(f"layer {d['levels'][h]}",cand.index(b)+1 if (b:=tuple(G.safe(('H',h,'x'),x,[]) for x in Q)) in cand else ("is a kept law" if b in own else "-")) for h in hidden],f"| next-layer problems opened when layer 2 was given: {opened}")
