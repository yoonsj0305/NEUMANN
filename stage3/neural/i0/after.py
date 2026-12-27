"""After the verdict, explanation only.  python3 after.py <worlds> <choices.json>
A which needed laws were found, and was the like of them in the self-made worlds  B hits counted again with separate selection code  C among informative middles only  D is "same law or coincidence" also told by simple counts"""
import sys,io,contextlib; W5,CH=sys.argv[1:3]
sys.argv=["judge5.py",W5,CH]
with contextlib.redirect_stdout(io.StringIO()): from judge5 import *
import selfworld as Q
mine=collections.Counter(); T=0
for s in range(1200):
    try: law,callers_,_=Q.make(f"train{s}",Z[:1])
    except Exception: continue
    for p,m in zip(law,callers_):
        if len(m)>=2: T+=1; mine[tuple(map(str,[Q.ev(p,u,law) for u in Z]))]+=1
seen={k:sum(mine[tuple(map(str,r))] for r in set(map(tuple,F))) for k,F in FM.items()}
print("shared self-made laws",T,"| tested laws (20) with a like among them",sum(v>0 for k,v in seen.items()),"| needed ones",sum(seen[w,h]>0 for w in Y for h in NEED[w]),"of 18")
names=[n for n in R]; hit={n:{(w,h):bool(Y[w][h][R[n][str(w)]["pick"]].any()) for w in Y for h in NEED[w]} for n in names}
for k in hit["N1"]: print("  law",k,"like in the lessons",seen[k],"| different middle values",len({str(v) for v in FM[k][0]}),"| found by",[n for n in names if hit[n][k]])
new=[k for k in hit["N1"] if seen[k]==0]; print("A found among needed laws with no like in the lessons, of",len(new),{n:sum(hit[n][k] for k in new) for n in names},"| with a like, of",18-len(new),{n:sum(hit[n][k] for k in hit[n] if seen[k]>0) for n in names})
def ten2(s,own,ok):                                    # written apart: walk down a sorted list of tuples
    o=sorted((-(float(a)),i) for i,a in enumerate(s) if ok[i]); c=collections.defaultdict(int); out=[]
    while o and len(out)<10:
        _,i=o.pop(0)
        if c[own[i]]<2: c[own[i]]+=1; out.append(i)
    return out
for lab,f in(("B all",lambda A:np.ones(len(A),bool)),("C >=20 places, >=8 values",lambda A:(( A>=0).sum(1)>=20)&(np.array([len(set(r[r>=0].tolist())) for r in A])>=8)),("C >=30 places, >=12 values",lambda A:((A>=0).sum(1)>=30)&(np.array([len(set(r[r>=0].tolist())) for r in A])>=12))):
    t=collections.Counter(); rnd=0; g=np.random.default_rng(4)
    for w in Y:
        d=np.load(f"{W5}/w{w}.npz"); own=d["own"].tolist(); ok=d["free"][d["own"].astype(int)]&f(d["table"])
        for n in names: p=ten2(R[n][str(w)]["score"],own,ok); t[n]+=sum(Y[w][h][p].any() for h in NEED[w])
        for _ in range(100): p=ten2(g.random(len(own)),own,ok); rnd+=sum(Y[w][h][p].any() for h in NEED[w])/100
    print(lab,dict(t),"random %.1f"%rnd)
for w in Y:
    d=np.load(f"{W5}/w{w}.npz"); A=d["table"]; p=d["pairs"].astype(int); a,b=A[p[:,0]],A[p[:,1]]; m=(a>=0)&(b>=0); sh=m.sum(1); dv=np.array([len(set(x[q].tolist())) for x,q in zip(a,m)]); own_bits=np.minimum(d["glob"][p[:,0],4],d["glob"][p[:,1],4]); print("D world",w,"same law against coincidence: shared places %.2f, different shared values %.2f, bits %.2f"%(auc(sh,SAME[w]),auc(dv,SAME[w]),auc(own_bits,SAME[w])),"| reader",[round(float(auc(R[n][str(w)]["near"],SAME[w])),2) for n in("N1","N2","N3","U1")])
