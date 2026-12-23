# layers as the only representation change the engine has: shortest right structure on the table itself (L0) and on its 1st/2nd differences
import sys, json, collections, glob
sys.path.insert(0,"/home/claude/neumann/stage3")
import ext_audit as X
R={}
for s in ("ABS","SEP","AR55","AR56","AR58","AR59"):
    for a,r in X.load(s).items(): R.setdefault(a,r)
print("distinct sequences audited",len(R))
def refs(t,out):
    if isinstance(t,str): out.add(t)
    else:
        for u in t[1:]: refs(u,out)
    return out
J=collections.Counter(); sizes=[]; kind=collections.Counter(); ex=collections.defaultdict(list)
def deep(l,t):       # deepest own past value needed after unfolding layer l
    d=max((int(x[1]) for x in refs(t,set()) if x[0]=="r"),default=0); return (d+l) if d else l
for a,r in R.items():
    A=r["A"]; g=[l["good_min"] for l in A]+[None]*(3-len(r["A"]))
    if all(v is None for v in g): continue
    b=min(v for v in g[1:] if v is not None) if any(v is not None for v in g[1:]) else None
    J[(g[0],b)]+=1
    if g[0] is None:
        l=min((x for x in A[1:] if x["good_min"] is not None),key=lambda x:x["good_min"]); d=deep(l["layer"],l["good_term"]); kind["range" if d>3 else "length"]+=1; ex["range" if d>3 else "length"].append((a,l["layer"],l["good_min"],d,l["good_term"]))
    sizes+= [l["sizes"] for l in A if len(l["sizes"])==5]
f=lambda v:"-" if v is None else str(v)
cols=[0,1,2,3,4,5,None]; print("rows: shortest on the table itself; columns: shortest on a difference table")
print("      "+"".join(f(c).rjust(6) for c in cols))
for x in cols: print(f(x).rjust(4)+"  "+"".join(str(J[(x,c)]).rjust(6) for c in cols))
print("none on the table itself within 5, but on a difference table:",dict(kind))
for k in ex: print(k,ex[k][:4]); print("   inner sizes",sorted(collections.Counter(e[2] for e in ex[k]).items()),"deepest value",sorted(collections.Counter(e[3] for e in ex[k]).items()))
import statistics as st
m=[st.median(s[i] for s in sizes) for i in range(5)]; print("median distinct vectors per size",m,"growth",[round(m[i+1]/m[i],1) for i in range(4)])
short=[(g0,g1) for (g0,g1),n in J.items() for _ in range(n) if g0 is not None and g1 is not None]
print("both exist",len(short),"mean L0-L1",sum(a-b for a,b in short)/len(short),collections.Counter(a-b for a,b in short))
json.dump({k:[list(e) for e in v] for k,v in ex.items()},open("layer_only.json","w"))
