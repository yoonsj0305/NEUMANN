"""With the true surroundings: on how many questions do two unsolved problems both say what the shared unknown thing answers? (stored 176 answers each; and if every short list up to length 5 could be asked)  Knows the hidden programs."""
from relate import *; from plan import R,plan; tot=collections.Counter(); asked=[t for n in range(6) for t in itertools.product(range(4),repeat=n)]
for r in R:
    forget(); p=plan(r); W_,M,Z=open_world(r["world"]); d,_,C_,hid=WO.build(r["world"]); posed=[i for i,c in enumerate(C_) if c[1]]; sol={posed[n] for n in p["sol"]}; X=collections.defaultdict(list)
    def go(q,k):
        if q=="x": return "x"
        if q[0]=="I": z=go(q[2],k); return ("BOX",z) if q[1]==k else put(go(hid[q[1]],k),z)
        return (q[0],)+tuple(go(c,k) for c in q[1:])
    for n in p["left"]:
        for k in calls(C_[posed[n]][2],hid,set())|{posed[n]}:
            if k in sol: continue
            a=("BOX","x") if k==posed[n] else go(C_[posed[n]][2],k); ns=names(a)
            if ns.count("BOX")!=1 or any(q in M for q in ns): continue
            X[k].append((n,a))
    for k,v in X.items():
        if len(v)<2: continue
        Ts=[]
        for n,a in v:
            S,_=given_table(a,{"BOX"},evidence(W_,n)); S2=None
            with WO.On(M): E2=[(x,G.safe(Z[n]["flat"],x,[])) for x in asked]
            S2,_=given_table(a,{"BOX"},E2); Ts.append((n,{u:next(iter(q)) for u,q in S.items() if len(q)==1},{u:next(iter(q)) for u,q in S2.items() if len(q)==1}))
        best=max(((len(set(a[1])&set(b[1])),len({a[1][u] for u in set(a[1])&set(b[1])}),a[0],b[0]) for a,b in itertools.combinations(Ts,2)),default=(0,0)); best2=max(((len(set(a[2])&set(b[2])),len({a[2][u] for u in set(a[2])&set(b[2])}),a[0],b[0]) for a,b in itertools.combinations(Ts,2)),default=(0,0)); print(r["world"],"thing",k,"spoken" if k in posed else "unspoken","unknown inside" if hides(hid[k],hid,p["U"]) else "known","problems",[t[0] for t in Ts],"places each",[len(t[1]) for t in Ts],"| both, values",best,"| if 1365 were asked",best2); tot["things"]+=1; tot["overlap 30"]+=best[0]>=30; tot["overlap 12, 6 values"]+=best[0]>=12 and best[1]>=6; tot["overlap 12, 6 values if more asked"]+=best2[0]>=12 and best2[1]>=6; tot["one side alone 40 places"]+=max(len(t[1]) for t in Ts)>=40
print(dict(tot))
