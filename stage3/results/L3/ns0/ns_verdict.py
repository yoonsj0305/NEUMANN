"""NS-0 verdict, fixed before the sealed worlds existed. usage: ns_verdict.py <truth.txt> <folder with the run files>"""
import sys; from ns_score import *
P=truth(sys.argv[1]); d=sys.argv[2]+"/"; A={a:load(d+a+".txt",P) for a in "N N2 L O F U D X1 X2".split()}; H=[i for i in P if P[i]["hard"]]; ALL=list(P); t,full=.01,.5
f=lambda x:"%+.1f%%p [%+.1f, %+.1f]"%x
print("problems",len(ALL),"hard",len(H),"groups",len({p["g"] for p in P.values()}))
base=open(d+"base.txt").read().strip()                       # the structural arm chosen on the development worlds
print("comparison arm fixed on development:",base)
k1a=diff(A["N"],A[base],P,H,t); q=solved(A[base],ALL,full); cN,bN=cstar(A["N"],ALL,q); cB=cost(A[base],ALL,full); r=cN/cB if cN else None
K1=k1a[0]>=5 and k1a[1]>0 and r is not None and r<=.5
print(f"K1 hard at {1e3*t:g} ms, N - {base}: {f(k1a)} (needs >= +5 and lower end > 0); CPU to reach the {q} right answers {base} gets in {1e3*full:g} ms: {cB:.1f} s ->",f"{cN:.1f} s at {1e3*bN:g} ms, ratio {r:.2f} (needs <= 0.5)" if cN else "not reached","=>",K1)
k2=diff(A["N"],A["L"],P,H,t); K2=k2[1]>0; print("K2 hard, N - linear learner:",f(k2),"=>",K2)
k3=diff(A["N"],A["O"],P,H,t); K3=k3[0]>=3 and k3[1]>0; print("K3 hard, N - no exact leftover returned:",f(k3),"(needs >= +3 and lower end > 0) =>",K3)
w=lambda a:100*sum(x[0]<0 for x in A[a].values())/len(ALL); K4=w("N")<=w(base)+1; print("K4 wrong answers in %%: N %.1f, %s %.1f (needs <= +1) =>"%(w("N"),base,w(base)),K4)
s=[100*solved(A[a],H,t)/len(H) for a in ("U","X1","X2","N")]; k5=diff(A["N"],A["X2"],P,H,t); K5=all(x<y for x,y in zip(s,s[1:])) and k5[1]>0; print("K5 hard solved with 0, 0.15, 1.5, 15 million own experiences:"," ".join("%.1f"%x for x in s),"| last step",f(k5),"=>",K5)
rob=diff(A["N2"],A[base],P,H,t); print("second training seed, N2 -",base,f(rob),"(record)")
print("VERDICT core principle works (K1 and K3 and K4):","YES" if K1 and K3 and K4 else "NO","| the network is needed, a linear learner is not enough (K2):","YES" if K2 else "NO","| more own experience, less computation (K5):","YES" if K5 else "NO")
