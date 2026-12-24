"""After the verdict (not in PLAN.md): by domain, leaving a world out, other machine ratios, and what the combination-only answers were built from.  python3 after.py run"""
import sys,io,contextlib,ast,collections
with contextlib.redirect_stdout(io.StringIO()): exec(open("judge.py").read())
ex=lambda r:len(r["q"]["C"])-len(r["q"]["M"])-len(r["q"]["V"])+len(r["q"]["N"])
for d in("int","list"): x=[ex(r) for r in rows if r["d"]==d]; a=boot({d:x}); print(d,"extra by world",x,f"mean {a[0]:+.1f} [{a[1]:+.1f}, {a[2]:+.1f}]")
print("without one world, lowest 95% lower bound:",round(min(boot({d:[ex(r) for r in rows if r["d"]==d and (r["d"],r["w"])!=(z["d"],z["w"])] for d in("int","list")})[1] for z in rows),2))
for f in(.6,.8,1,1.25,1.6):
    q=[]
    for r in rows:
        x=json.load(open(f"{D}/{r['d']}_w{r['w']}.json")); N,V,M,C=mine(x,"F"),mine(x,"V"),stored("L8",r["d"],r["w"],r["k"]*f),stored("B",r["d"],r["w"],r["k"]*f); T=min(V[-1][0],C[-1][0]); q.append((r["d"],len(at(C,T))-len(at(M,T))-len(at(V,T))+len(at(N,T))))
    a=boot({d:[v for e,v in q if e==d] for d in("int","list")}); print(f"old machine's time taken {f} times as long: extra {a[0]:+.2f} [{a[1]:+.2f}, {a[2]:+.2f}]",{d:sum(v for e,v in q if e==d) for d in("int","list")})
t=collections.Counter(); has=lambda p:p!="x" and (p[0]=="I" or any(has(c) for c in p[1:] if not isinstance(c,int)))
for r in rows:
    b=J("B",r["d"],r["w"])
    for i in r["q"]["C"]-r["q"]["N"]-r["q"]["M"]-r["q"]["V"]: v=b["solved"][str(i)]; t[r["d"],v["via"],"calls a kept law" if has(ast.literal_eval(v["prog"])) else "calls none"]+=1
print("answers only the combination gave:",dict(t))
z=collections.Counter()
for r in rows:
    m=lambda a:sum(json.load(open(f"{D}/{r['d']}_w{r['w']}.json"))["V"][str(i)]["via"]=="bidir" for i in r["q"]["V"]) 
    z[r["d"]]+=m(0)
print("answers of V that came from the backward stage:",dict(z))
