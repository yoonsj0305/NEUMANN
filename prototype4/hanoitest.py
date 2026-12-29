"""How far each way of designing gets on Hanoi, all with the true pipe law and the same number of whole-network solutions; then what each design loses when a pipe breaks. python3 hanoitest.py <solutions> <seeds>"""
from hanoi import *
calls,seeds=int(sys.argv[1]),[int(s) for s in sys.argv[2].split(",")]; w=World("water Hanoi"); W=w.what; true=lambda q,u:10.667*u[0]*q**1.852/(u[2]**1.852*u[1]**4.871); R={}
def breaks(z):
    """one pipe at a time out of service: share of the water that still reaches its node, on average (nodes that are cut off get nothing)"""
    B=setup(W,true); o=[]
    for l in np.flatnonzero(z): 
        on=(z>0); on[l]=False; seen={0}; st=[0]
        while st:
            u=st.pop()
            for k in range(B.m):
                if on[k] and u in(B.a[k],B.b[k]):
                    v=int(B.a[k]+B.b[k]-u)
                    if v not in seen: seen.add(v); st.append(v)
        o.append(sum(B.draw[v] for v in seen)/B.draw.sum())
    return float(np.mean(o))
for nm,rem,how in(("sizes only, by worth",False,"worth"),("sizes and removal, by worth",True,"worth"),("sizes only, genetic algorithm",False,"ga"),("sizes and removal, genetic algorithm",True,"ga"),("sizes only, same search without worth",False,"blind")):
    for s in seeds:
        B=setup(W,true,rem); b,c=genetic(B,calls,s) if how=="ga" else redesign(B,1200,s,use_worth=how=="worth",calls=calls)
        m,_=carry_out(w,b[1]); at=lambda n:min([x[1] for x in c if x[0]<=n],default=None); R.setdefault(nm,[]).append(dict(cost=b[0],epanet=m,removed=int((b[1]==0).sum()),at=[at(n) for n in(1000,10000,50000)],sizes=b[1].tolist(),breaks=breaks(b[1]))); print(f"{nm:40s} seed {s}: {b[0]:.4f} million (after 1k {at(1000) or 0:.3f}, 10k {at(10000) or 0:.3f}, 50k {at(50000) or 0:.3f}); EPANET worst {m:.2f} m; removed {(b[1]==0).sum()}; one pipe broken: {breaks(b[1]):.1%} of the water still arrives",flush=True)
json.dump(R,open("run/hanoitest.json","w"))
