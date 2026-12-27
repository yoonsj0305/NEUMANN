import sys,json,collections,math,gzip
sys.path.insert(0,"."); import b8; X=b8.X; Q=b8.Q
from multiprocessing import Pool
D=json.load(open("replace.json")); F=json.load(open("factors.json")); b=Q.base("SEP"); AU=X.load("SEP"); L=json.load(gzip.open(Q.B+"extfail/sep_laws.json.gz"))
fk="engine 3 s, then formed"
def aud(a):
    if a in AU: return a,AU[a]["class"]
    it=b8.IT[a]; A=X.structures(it[1],it[2],14,5); return a,"budget" if any(l["good"] for l in A) else "not within 5"
if __name__=="__main__":
    G=[a for a in D if D[a][fk][0] and not D[a]["engine 20 s"][0]]; G3=[a for a in D if D[a][fk][0] and not b[a]["3"][0]]
    with Pool(2) as p: C=dict(p.map(aud,sorted(set(G)|set(G3))))
    def kind(a):
        if C[a]=="budget": return "order: within 5 operations of the old language"
        q=F.get(a); 
        if q and sum(x*m for x,m,_ in q[1])>3: return "range: needs more than three own values"
        return "length: old language can write it, longer than 5" if q else "no constant-coefficient recurrence, not within 5"
    print("solved by formed tables and not by the engine at 3 s",len(G3),collections.Counter(map(kind,G3))); print("... and not at 20 s",len(G),collections.Counter(map(kind,G))); H=[a for a in G if not b[a]["80"][0]]; print("... and not at 80 s",len(H),collections.Counter(map(kind,H)))
    json.dump({a:kind(a) for a in G3},open("kind.json","w"))
    ids=[a for a in D if a in AU]; S=collections.defaultdict(list)
    for a in ids:
        fin=bool(L[a]["cfin"] or L[a]["prec"]); S["S3 within 5" if AU[a]["class"]=="budget" else "S1 finite recurrence, not within 5" if fin else "S2 no recurrence found, not within 5"].append(a)
    print("audited",len(ids))
    for s in sorted(S):
        A=S[s]; print(s,len(A))
        for k in ("engine 3 s","engine 20 s","engine 80 s",fk,"engine 3 s, then random","engine 3 s, then flat"): print("   ",k.ljust(26),"right %.1f%%"%(100*sum(D[a][k][0] for a in A)/len(A)),"wrong %.1f%%"%(100*sum(D[a][k][1] and not D[a][k][0] for a in A)/len(A)),"work %.3g"%(sum(D[a][k][2] for a in A)/len(A)))
        for y in ("engine 20 s","engine 80 s","engine 3 s, then random","engine 3 s, then flat"): g=sum(D[a][fk][0] and not D[a][y][0] for a in A); l=sum(D[a][y][0] and not D[a][fk][0] for a in A); print("      formed vs",y,"gain",g,"loss",l)
    json.dump({s:v for s,v in S.items()},open("strata.json","w"))
