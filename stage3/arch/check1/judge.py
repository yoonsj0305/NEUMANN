"""python3 judge.py <folder>   Four arms at equal compute. N neither, M memory only, V backward only, C both. N and V: this run. M and C: the stored records of LOOP-2 (M = L8, which is L with a larger cap; C = B), their CPU turned into this machine's by the ratio measured on identical work."""
import sys,os,json,random
H=os.path.dirname(os.path.abspath(__file__)); R=H+"/../../results/LOOP2/"; D=sys.argv[1]; J=lambda a,d,w:json.load(open(f"{R}{a}_{d}_latent_w{w}.json"))
def boot(X,B=10000):
    """worlds drawn again within each domain; X = {domain: [value a world]}"""
    r=random.Random(1); f=lambda q:sum(map(sum,q.values()))/sum(map(len,q.values())); m=sorted(f({d:r.choices(v,k=len(v)) for d,v in X.items()}) for _ in range(B)); return f(X),m[int(.025*B)],m[int(.975*B)]
def stored(a,d,w,k):
    """[(CPU so far, tasks solved and right so far)] at the end of every cycle"""
    r=J(a,d,w); ok={int(i) for i,v in r["solved"].items() if v["final_exact"]}; c=0; s=set(); o=[(0,set())]
    for h in r["hist"]: c+=h["cpu"]*k; s|=set(h["solved_now"])&ok; o.append((c,set(s)))
    return o
def mine(x,a):
    ok={int(i) for i,v in x[a].items() if v["exact"]}; c=0; s=set(); o=[(0,set())]
    for l in x["levels"]:
        if a in l["arms"]: c+=l[a+"_cpu"]; s|=set(l[a+"_new"])&ok; o.append((c,set(s)))
    return o
at=lambda o,T:max((z for z in o if z[0]<=T*1.0001),key=lambda z:z[0])[1]
rows=[]; bad=[]
for d in("int","list"):
    for w in range(1,6):
        x=json.load(open(f"{D}/{d}_w{w}.json")); k=x["ratio"]
        if not x["same_as_stored_F"] or not k: bad.append((d,w)); continue
        N,V,M,C=mine(x,"F"),mine(x,"V"),stored("L8",d,w,k),stored("B",d,w,k); T=min(V[-1][0],C[-1][0]); q={"N":at(N,T),"M":at(M,T),"V":at(V,T),"C":at(C,T)}; e={"N":N[-1][1],"M":M[-1][1],"V":V[-1][1],"C":C[-1][1]}
        rows.append(dict(d=d,w=w,T=T,k=k,q=q,e=e,cost={"N":N[-1][0],"M":M[-1][0],"V":V[-1][0],"C":C[-1][0]}))
print("worlds left out (check failed):",bad)
for name,key in(("EQUAL COMPUTE (each world: the smaller of what V and C used)","q"),("everything each arm ever solved (compute not equal)","e")):
    print("==",name)
    for r in rows: print(f"  {r['d']:4s} {r['w']} T {r['T']:.0f} s |",{a:len(r[key][a]) for a in "NMVC"},"| total CPU",{a:round(r["cost"][a]) for a in "NMVC"},f"| ratio {r['k']:.2f}")
    n=lambda r,a:len(r[key][a]); G=lambda f,ds=("int","list"):{d:[f(r) for r in rows if r["d"]==d] for d in ds if any(r["d"]==d for r in rows)}
    print("  solved:",{d:{a:sum(n(r,a) for r in rows if r["d"]==d) for a in "NMVC"} for d in("int","list")})
    for t,f in(("memory alone M-N",lambda r:n(r,"M")-n(r,"N")),("backward alone V-N",lambda r:n(r,"V")-n(r,"N")),("both C-N",lambda r:n(r,"C")-n(r,"N")),("C better than the better of the two",lambda r:n(r,"C")-max(n(r,"M"),n(r,"V"))),("EXTRA of the combination C-M-V+N",lambda r:n(r,"C")-n(r,"M")-n(r,"V")+n(r,"N")),("C beyond the union of M and V",lambda r:len(r[key]["C"]-(r[key]["M"]|r[key]["V"]))-len((r[key]["M"]|r[key]["V"])-r[key]["C"]))):
        a=boot(G(f)); print(f"  {t}: {a[0]:+.2f} tasks a world [{a[1]:+.2f}, {a[2]:+.2f}] |",{d:round(sum(v)/len(v),2) for d,v in G(f).items()})
    U=lambda r,s:set().union(*(r[key][a] for a in s)); print("  tasks only the combination solved:",{d:sum(len(r[key]["C"]-U(r,"NMV")) for r in rows if r["d"]==d) for d in("int","list")},"| solved by M or V but not by C:",{d:sum(len(U(r,"MV")-r[key]["C"]) for r in rows if r["d"]==d) for d in("int","list")})
q=lambda f:{d:[f(r) for r in rows if r["d"]==d] for d in("int","list")}; L=lambda r,a:len(r["q"][a]); X=q(lambda r:L(r,"C")-L(r,"M")-L(r,"V")+L(r,"N")); Y=q(lambda r:L(r,"C")-max(L(r,"M"),L(r,"V")))
if bad: print("VERDICT: 미정 (check failed)")
else:
    a,b=boot(X),boot(Y); pos={d:sum(v)>0 for d,v in X.items()}; print("VERDICT at equal compute | better than either alone:", "예" if b[1]>0 else "아니오","| extra contribution of the combination:","예" if a[1]>0 and all(pos.values()) else "아니오","| extra > 0 by domain",pos)
