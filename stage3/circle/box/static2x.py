"""the unknown things two unsolved problems share, with the true surroundings: one direction for each pair that gives enough to see and something new to foretell"""
from relate import *
def things(w,p,W_,Z,most=2):
    keep=dict(MADE); d,M,C_,hid=None,None,None,None; forget(); d,M,C_,hid=WO.build(w); [(MADE.__setitem__(k,r),G.UNARY.__setitem__(k,r)) for k,r in keep.items()]
    posed=[i for i,c in enumerate(C_) if c[1]]; sol={posed[n] for n in p["sol"]}; X=collections.defaultdict(list); out=[]
    def go(q,k):
        if q=="x": return "x"
        if q[0]=="I": z=go(q[2],k); return ("BOX",z) if q[1]==k else put(go(hid[q[1]],k),z)
        return (q[0],)+tuple(go(c,k) for c in q[1:])
    for n in p["left"]:
        for k in calls(C_[posed[n]][2],hid,set())|{posed[n]}:
            if k in sol: continue
            a=("BOX","x") if k==posed[n] else go(C_[posed[n]][2],k); ns=names(a)
            if ns.count("BOX")!=1 or any(q in M for q in ns): continue
            S,_=given_table(a,{"BOX"},evidence(W_,n)); X[k].append((n,{u:next(iter(v)) for u,v in S.items() if len(v)==1}))
    for k,v in X.items():
        z=[]
        for (n,a),(m_,b) in itertools.permutations(v,2):
            new={u:y for u,y in b.items() if u not in a}
            if len(a)>=40 and len(new)>=8 and len(set(new.values()))>=4: z.append(dict(k=k,a=n,b=m_,Ta=a,Tb=b,inside="unknown inside" if hides(hid[k],hid,p["U"]) else "known"))
        out+=sorted(z,key=lambda q:-len(q["Tb"]))[:most]
    return out
