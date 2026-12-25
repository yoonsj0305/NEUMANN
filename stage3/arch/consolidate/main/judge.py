"""python3 judge.py <folder>: RECENCY_CONTRACT section 5, fixed before the run"""
import sys,os,json,math,random,glob
D=sys.argv[1]; R={}
for f in glob.glob(D+"/[KL]_w*.json"):
    r=json.load(open(f))
    if not r.get("partial") and r["why"]!="limit": R[r["arm"],int(f.split("_w")[1][:-5])]=r
W=sorted(w for a,w in R if a=="K" and ("L",w) in R); n=len(W); ok=lambda a,w:{i for i,v in R[a,w]["solved"].items() if v["exact"]}; bad=lambda a:sum(len(R[a,w]["solved"])-len(ok(a,w)) for w in W)
if not n: sys.exit("no finished world: 미정")
rnd=random.Random(20261225); draws=[[rnd.randrange(n) for _ in range(n)] for _ in range(20000)]
lost=[len(ok("K",w)-ok("L",w)) for w in W]; won=[len(ok("L",w)-ok("K",w)) for w in W]; d=[b-a for a,b in zip(lost,won)]; low=sorted(sum(d[i] for i in s)/n for s in draws)[499]
P1=sum(lost)<=4 and low>-.5 and bad("L")-bad("K")<=2
print("worlds finished",n,"| solved K",sum(len(ok("K",w)) for w in W),"L",sum(len(ok("L",w)) for w in W),"of",sum(len(R["K",w]["posed"]) for w in W),"| lost",sum(lost),lost,"won",sum(won),won,"| wrong K",bad("K"),"L",bad("L"),"| lower bound of L-K a world %.2f"%low,"| laws kept K",sum(len(R["K",w]["inv"]) for w in W),"L",sum(len(R["L",w]["inv"]) for w in W)); print("P1 preservation:",P1)
P={}
for name,key in(("CPU","cpu"),("work","work")):
    x=[(R["K",w][key],R["L",w][key]) for w in W]; rt=lambda s:sum(b for _,b in s)/sum(a for a,_ in s); bs=sorted(rt([x[i] for i in s]) for s in draws); sav=[a-b for a,b in x]; big=max(range(n),key=lambda i:sav[i]); rest=rt([v for i,v in enumerate(x) if i!=big]) if n>1 else 9; ch=sum(b<a for a,b in x); P[name]=(bs[19499]<.9,rest<.9 and ch>=math.ceil(2*n/3))
    print(f"{name}: K {sum(a for a,_ in x):.0f} L {sum(b for _,b in x):.0f} s, L/K {rt(x):.3f} [{bs[499]:.3f}, {bs[19499]:.3f}] | without world {W[big]} {rest:.3f} | cheaper in {ch} of {n} | geometric mean {math.exp(sum(math.log(b/a) for a,b in x)/n):.3f} | share of net saving by world {[round(s/(sum(sav) or 1e-9),2) for s in sav]} | by world {[round(b/a,2) for a,b in x]} | P2 {P[name][0]} P3 {P[name][1]}")
c,k=P["CPU"],P["work"]; v="미정 (12세계를 마치지 못함)" if n<12 else "실패" if not P1 or not(c[0] or k[0]) or not(c[1] or k[1]) else "성공" if all(c+k) else "미정 (두 자가 어긋남)"
print("VERDICT:",v)
