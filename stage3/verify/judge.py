"""Can one answer rule, with the same constants everywhere, stand in for today's separate rules? PLAN.md. python3 judge.py > judge.txt"""
import collections,random; from common import *
R=list(everything()); D=list(dict.fromkeys(r["dom"] for r in R)); by={d:[r for r in R if r["dom"]==d and (d!="lists" or r["arm"]=="G")] for d in D}
tie=lambda r:r["dom"] in("lists","table on sequences") and not r["now"]                      # the program itself saw equally short laws disagree
M=lambda r:r["E"]-r["C"]
RULES={"T  today, a rule for each domain":lambda r:r["now"],"S  today's sequence rule everywhere":lambda r:OLD(r) and not tie(r),"C  common rule, frozen margin -10":lambda r:M(r)>=-10 and not tie(r)}
def tally(f,L): a=[r for r in L if f(r)]; return sum(r["right"] for r in a),sum(not r["right"] for r in a)
def table(name,f):
    print(name); ok=True
    for d in D:
        L=by[d]; r0,w0=tally(lambda r:r["now"],L); r,w=tally(f,L); lost=sum(x["right"] and x["now"] and not f(x) for x in L); a,b=lost<=.02*r0,w<=w0; ok&=a and b
        print(f"   {d:28s} right {r0:4d} -> {r:4d}  function lost {lost:3d} ({100*lost/max(1,r0):4.1f}%) {'ok ' if a else 'NO '} | wrong {w0:4d} -> {w:4d} {'ok' if b else 'NO'}")
    print("   every domain within both limits:",ok); return ok
for n,f in RULES.items(): table(n,f)
A=by[D[0]]; w0=tally(lambda r:r["now"],A)[1]; th=min(t for t in range(-60,200) if tally(lambda r:M(r)>=t,A)[1]<=w0); print("margin set on",D[0],"alone (the lowest with no more wrong answers than today):",th); table(f"C' common rule, that margin carried to every domain",lambda r:M(r)>=th and not tie(r))
print("is there any single margin that keeps every domain within both limits?"); G=[]
for t in range(-60,200):
    if all((lambda L:sum(x["right"] and x["now"] and not(M(x)>=t and not tie(x)) for x in L)<=.02*tally(lambda r:r["now"],L)[0] and tally(lambda r:M(r)>=t and not tie(r),L)[1]<=tally(lambda r:r["now"],L)[1])(by[d]) for d in D): G.append(t)
print("   margins:",(min(G),max(G)) if G else "none")
for d in D:
    L=by[d]; r0,w0=tally(lambda r:r["now"],L); lo=max([t for t in range(-60,200) if sum(x["right"] and x["now"] and not(M(x)>=t) and not tie(x) for x in L)<=.02*r0],default=None); hi=min([t for t in range(-60,200) if tally(lambda r:M(r)>=t and not tie(r),L)[1]<=w0],default=None); print(f"   {d:28s} function kept up to margin {lo}, wrong answers not above today from margin {hi}")
print("does the same margin mean the same thing? share right by margin (answers)"); B=[(-999,-10),(-10,0),(0,10),(10,20),(20,40),(40,80),(80,9999)]
for d in D:
    L=[r for r in (by[d] if d!="lists" else {(r["id"],r.get("law")):r for r in R if r["dom"]=="lists"}.values()) if not tie(r)]; x=[M(r) for r in L if r["right"]]; y=[M(r) for r in L if not r["right"]]; auc=sum((a>b)+.5*(a==b) for a in x for b in y)/(len(x)*len(y)) if x and y else None
    print(f"   {d:28s}",*[(lambda q:"  -      " if len(q)<10 else "%3d%%(%3d)"%(100*sum(r['right'] for r in q)/len(q),len(q)))([r for r in L if a<=M(r)<b]) for a,b in B],"| right above wrong",None if auc is None else round(auc,3))
print("the wrong list laws of every arm (different ones):"); W={(r["id"],r["law"]):r for r in R if r["dom"]=="lists" and not r["right"]}.values(); print("   ",len(W),"| the program saw a tie",sum(tie(r) for r in W),"| margins of the others",sorted(round(M(r)) for r in W if not tie(r)))
print("which part of the common rule does it (margin -10)")
for n,f in {"rows a law tells are all counted, not only from the fourth":lambda r:r["E3"]-r["C"]>=-10,"steps and starts priced":lambda r:r["E"]-r["C3"]>=-10}.items(): print("   without:",n,{d:tally(lambda r:f(r) and not tie(r),by[d]) for d in D})
print("without the clause on ties:",{d:tally(lambda r:M(r)>=-10,by[d]) for d in D if d in("lists","table on sequences")})
print("computation: checking one law, ms (mean), and all of it against the search that found the laws")
for d in D: L=by[d]; m=sum(r["ms"] for r in L); print(f"   {d:28s} {m/len(L):6.2f} ms a law, {m/1e3:6.2f} s in all, search {CPU[d]:6.0f} s",f"= {100*m/1e3/CPU[d]:.2f}%" if CPU[d] else "(search time not recorded per answer)")
json.dump([{k:r[k] for k in("dom","id","arm","right","now","E","C","E3","C3","k")} for r in R],open("records.json","w"))
