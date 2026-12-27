"""Counting only, by CONTRACT.md. python3 tally.py"""
import json,glob,math,collections; D={}
for f in glob.glob("run/[NS]*_*.json"): r=json.load(open(f)); D[r["kind"],r["world"],r["arm"]+(":" + str(r["grow"]))]=r
AR=dict(N="integ:1 integ:0 few:1 statw:1 soft:1 integ0:1".split(),S="integ:1 integ:0 few:1 soft:1".split()); W={k:[w for w in range(12) if all((k,w,a) in D for a in AR[k])] for k in "NS"}
right=lambda k,w,a:sum(D[k,w,a]["right"]); formed=lambda k,w,a:[x is not None for x in D[k,w,a]["formed"]]; wrong=lambda k,w,a:sum(s and not r for s,r in zip(D[k,w,a]["said"],D[k,w,a]["right"]))
def cmp(a,b,ks):
    d=[right(k,w,a)-right(k,w,b) for k in ks for w in W[k]]; p=sum(x>0 for x in d); m=sum(x<0 for x in d); n=p+m; return dict(mean=round(sum(d)/len(d),2),better=p,worse=m,same=len(d)-n,p=round(sum(math.comb(n,i) for i in range(p,n+1))/2**n,4) if n else 1.,each=d)
for k in "NS":
    print(k,"worlds",W[k])
    for a in AR[k]:
        R=[D[k,w,a] for w in W[k]]; dr=[sum(r.get("dropped",0) for r in x["rounds"]) for x in R]; me=[sum(r.get("mended",0) for r in x["rounds"]) for x in R]
        print(f"  {a:8s} new problems right {[right(k,w,a) for w in W[k]]} mean {sum(right(k,w,a) for w in W[k])/max(1,len(R)):.1f} | wrong {sum(wrong(k,w,a) for w in W[k])} | formed {[sum(formed(k,w,a)) for w in W[k]]} total {sum(sum(formed(k,w,a)) for w in W[k])} | closed {[x['closed'] for x in R]} | library {[x['rounds'][-1]['lib'] for x in R]} | withdrawn {sum(dr)} mended {sum(me)} | cpu {sum(x['cpu'] for x in R)/max(1,len(R)):.0f}")
print("1. chain, N: with growth - without",cmp("integ:1","integ:0","N"))
dep=lambda a:[next((i for i,x in enumerate(formed("S",w,a)) if not x),4) for w in W["S"]]; print("2. depth, S: formed in a row from the first",{a:dep(a) for a in AR["S"]})
print("3. network: integ - few",cmp("integ:1","few:1","NS")); print("4. network rather than tables, N",cmp("integ:1","statw:1","N")); print("5. exact side: integ - soft",cmp("integ:1","soft:1","NS")); print("6. telling the network, N: integ - integ0",cmp("integ:1","integ0:1","N"))
print("besides: few with growth - integ without",cmp("few:1","integ:0","N"),"\n         tables - few, N",cmp("statw:1","few:1","N"))
print("operations first accepted by which attempt (integ:1)",collections.Counter(r["by"] for k in "NS" for w in W[k] for r in D[k,w,"integ:1"]["rounds"] if r["ok"] and not r.get("dropped")))
print("rounds of the largest runs, N integ:1 (seconds, solved)"); [print("  ",w,[(r["t"],r["solved"]) for r in D["N",w,"integ:1"]["rounds"]]) for w in W["N"]]
