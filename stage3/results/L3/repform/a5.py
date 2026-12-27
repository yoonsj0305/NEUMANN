import json,sys,collections
sys.path.insert(0,"/home/claude/neumann/stage3")
import ext_audit as X
R={}
for p in (0,1):
    for l in open(f"scan_{p}.jsonl"): a,r,t=json.loads(l); R[a]=r
M=X.load("ABS"); F=json.load(open("factors.json"))
import gzip; N=json.load(gzip.open("/home/claude/neumann/stage3/results/L3/extfail/laws.json.gz"))
def base(a): return M[a]["class"]
G=collections.defaultdict(list)
for a in R: G[base(a)].append(a)
print("scanned",len(R))
for g,A in G.items():
    ok=[a for a in A if any(v[0] and v[0][2] for v in R[a].values())]
    # the honest choice: smallest inner law over all tables, frame counted one step; needs >=8 evidence points
    def pick(a):
        c=[(v[0][0]+(k!="same"),v[1],k,v[0]) for k,v in R[a].items() if v[0] and v[0][3]>=8]
        return min(c,key=lambda z:(z[0],z[1])) if c else None
    P={a:pick(a) for a in A}; r=sum(1 for a in A if P[a] and P[a][3][2]); w=sum(1 for a in A if P[a] and not P[a][3][2])
    print(g.ljust(12),len(A),"right law of <=4 operations on some table",len(ok),"| shortest answer right",r,"wrong",w)
new=[a for g in ("range","lags","longer","information") for a in G[g] if any(v[0] and v[0][2] for k,v in R[a].items())]
c=collections.Counter(); 
for a in new:
    s=min((v[0][0],k) for k,v in R[a].items() if v[0] and v[0][2]); c[s[1]]+=1
print("frames that open them (shortest)",c.most_common(30))
json.dump(new,open("new.json","w"))
for a in new[:60]:
    s=min((v[0][0],k,str(v[0][4])) for k,v in R[a].items() if v[0] and v[0][2]); print(a,base(a),F.get(a,[None,"-"])[:2],s[1],s[0],s[2],"|",N[a]["N"][:70])
