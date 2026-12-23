"""record after the verdict: learning cost and break-even, kinds of worlds, how far problems were taken apart, external gains and losses"""
import sys,os,statistics as st; sys.path.insert(0,sys.argv[1]); from ns_score import *
P=truth("truth.txt"); ids=list(P); H=[i for i in ids if P[i]["hard"]]; A={a:load(a+".txt",P) for a in "N N2 L O F U D X1 X2".split()}
q=solved(A["F"],ids,.5); cF=cost(A["F"],ids,.5); LC={"N":1668,"N2":1483,"L":783,"O":1822,"X1":float(sys.argv[2]),"X2":192}
print("learning cost included, to reach the",q,"right answers of F at 500 ms (F uses %.1f s)"%cF)
for a in LC:
    c,b=cstar(A[a],ids,q)
    if c: s=(cF-c)/len(ids); print(f"  {a}: use {c:.1f} s at {1e3*b:g} ms, learning {LC[a]:.0f} s, saves {1e3*s:.1f} ms a problem, repaid after {LC[a]/s:,.0f} problems; on these 2,600: {(LC[a]+c)/cF:.2f} x F")
for k in "WUH":
    I=[i for i in H if i[0]==k]; J=[i for i in ids if i[0]==k]; print(k,"hard",len(I)," ".join(f"{a} {100*solved(A[a],I,.01)/len(I):.1f}/{100*solved(A[a],I,.5)/len(I):.1f}" for a in "NLOFU"),"| wrong",{a:sum(A[a][i][0]<0 for i in J) for a in "NF"})
for a in "NLOFU":
    R=A[a]; s=[R[i] for i in H if R[i][0]==1]; print(a,"hard solved, median goals opened",st.median(x[3] for x in s),"share needing steps 0/1/2/3+",[round(100*sum((x[4]==k if k<3 else x[4]>2) for x in s)/len(s)) for k in range(4)])
for t in (.01,.5):
    g=[i for i in ids if A["N"][i][0]==1 and A["N"][i][1]<=t]; f=[i for i in ids if A["F"][i][0]==1 and A["F"][i][1]<=t]; print(f"at {1e3*t:g} ms: N only {len(set(g)-set(f))}, F only {len(set(f)-set(g))}")
print("full budget, N - F all:","%+.1f [%+.1f, %+.1f]"%diff(A["N"],A["F"],P,ids,.5),"hard:","%+.1f [%+.1f, %+.1f]"%diff(A["N"],A["F"],P,H,.5)); print("full budget hard, N - L","%+.1f [%+.1f, %+.1f]"%diff(A["N"],A["L"],P,H,.5),"N - O","%+.1f [%+.1f, %+.1f]"%diff(A["N"],A["O"],P,H,.5))
E=truth(sys.argv[1]+"/external_problems.txt"); X={a:load("ext"+a+".txt",E) for a in "NFLU"}; print("external right/wrong/none",{a:[sum(r[0]==k for r in X[a].values()) for k in (1,-1,0)] for a in X})
print("external answered with 1 goal (closing only):",{a:sum(r[0] and r[3]<=2 for r in X[a].values()) for a in X},"wrong by steps in N",collections.Counter(r[4] for r in X["N"].values() if r[0]<0),"wrong size median",st.median(r[2] for r in X["N"].values() if r[0]<0),"right size median",st.median(r[2] for r in X["N"].values() if r[0]>0))
