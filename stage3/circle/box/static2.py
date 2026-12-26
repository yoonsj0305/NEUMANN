"""Ceiling of a wider idea: any unsolved problem is itself an unknown thing with a table. Two unsolved problems are related when both can be written over the same unknown thing: b = Ab o X o Bb, a = Aa o X o Ba, X a law (spoken or not) that is not known. Surroundings of known words only (own answers count as words). Counts pairs, laws and problems; knows the hidden programs."""
import sys,os; B_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[B_+"/../bundle",B_+"/.."]
from plan import *; from static import around; import collections
T=collections.Counter()
for r in R:
    p=plan(r); d,M,C_,hid=WO.build(r["world"]); posed=[i for i,c in enumerate(C_) if c[1]]; sol={posed[n] for n in p["sol"]}; left=[n for n in p["left"]]; X=collections.defaultdict(list)
    def go(q,k):
        if q=="x": return "x"
        if q[0]=="I": z=go(q[2],k); return ("BOX",z) if q[1]==k else (f"L{q[1]}",z) if q[1] in sol else put(go(hid[q[1]],k),z)
        return (q[0],)+tuple(go(c,k) for c in q[1:])
    for n in left:
        for k in calls(C_[posed[n]][2],hid,set())|{posed[n]}:
            if k in sol or not hides(hid[k],hid,set()) and False: continue
            a=("BOX","x") if k==posed[n] else go(C_[posed[n]][2],k); ns=names(a)
            if ns.count("BOX")!=1 or any(q in p["U"] for q in ns): continue
            out,below,_=true_path(a,{"BOX"}); s=(len(out),len(names(below)),max([len(names(o[2])) for o in out if not isinstance(o,str)],default=0))
            if s[0]<=2 and s[1]<=3 and s[2]<=3: X[k].append((n,s))
    Z={k:v for k,v in X.items() if len({n for n,_ in v})>=2}; cov={n for v in Z.values() for n,_ in v}; T["unsolved"]+=len(left); T["in some relation within reach"]+=len(cov); T["shared unknown things"]+=len(Z); T["of them spoken problems"]+=sum(k in posed for k in Z); print(r["world"],"unsolved",len(left),{("spoken" if k in posed else "unspoken",k,"unknown inside" if hides(hid[k],hid,p["U"]) else "all known"):v for k,v in Z.items()})
print(dict(T))
