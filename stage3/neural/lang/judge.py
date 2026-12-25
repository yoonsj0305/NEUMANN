"""After all runs. Right = the hidden problem's own answers on its last inputs and on lists of length 10-20 (200), 30-60 (60), 100-200 (60). Also: what is every made operation, seen from the human language?  python3 judge.py <folder>"""
import glob,collections,zlib; import sys; from engine import *; D=sys.argv[1]; r=random.Random("judge lang"); LG=[tuple(r.randrange(4) for _ in range(r.randint(*a))) for a,n in(((10,20),200),((30,60),60),((100,200),60)) for _ in range(n)]; R={}
def load(x):
    forget(); u=lambda h,t=np.uint8:np.frombuffer(h,t)
    for n,d in x["rules"].items(): q=Rule(0,0,[],0,0,np.zeros(4096),np.zeros(4096),np.zeros(65536),np.zeros(4)); q.nb1,q.nb2,q.side=d["nb1"],d["nb2"],d["side"]; f=bytes.fromhex; q.rel1=u(f(d["rel1"])).reshape(8,256).copy(); q.rel2=u(zlib.decompress(f(d["rel2"]))).reshape(4,65536).copy(); q.cnt=u(f(d["cnt"])).copy(); q.cls=u(f(d["cls"])).copy(); q.ord=u(zlib.decompress(f(d["ord"]))).copy(); q.map=np.array(d["map"],np.uint8); q._c=None; MADE[n]=q; G.UNARY[n]=q
hide([]); L.clearlaws(); L.clearrules(); L.shelf(500000,6); PL0=[val(int(k)) for k in PL_]
def human(q):
    """the same function in the human language, if a short one exists"""
    row=I32([vid(q(x)) for x in PL0]); o=np.empty(64,np.int32)
    for h in o[:L.onshelf(P(row),P(o),64)]:
        p=shelf_prog(h)
        if all(G.run(p,x,[])==q(x) for x in LG[:200]): return p
    return None
WO={}
for w in range(1,6): b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); WO[w]=(b,)+G.make_world(b["seed"],"latent")      # before any made operation is named: the world maker draws from the table of operations
for f in sorted(glob.glob(D+"/*_w*_*.json")):
    x=json.load(open(f)); w=x["world"]; load(x); b,C,hid=WO[w]; po=b["posed"]; inv=[TREE(p) for p in x["inv"]]; good=[];bad=[]
    for i,p in x["solved"].items():
        c=po[int(i)]; p=TREE(p)
        try: ok=all(G.safe(p,q,inv)==y for q,y in G.make_task(C[c][2],hid,f"{b['seed']}:{c}")["final"]) and all(G.run(p,q,inv)==G.run(C[c][2],q,hid) for q in LG)
        except Exception as e: ok=False
        (good if ok else bad).append(int(i))
    uses=lambda n:[i for i,p in x["solved"].items() if (lambda s:n in s)(json.dumps(expand_(TREE(p),inv)))] if False else None
    def deep(p,acc):
        if p=="x": return acc
        if p[0]=="I": deep(inv[p[1]],acc); return deep(p[2],acc)
        acc.add(p[0]); [deep(c,acc) for c in p[1:]]; return acc
    U={i:deep(TREE(p),set()) for i,p in x["solved"].items()}; born={}
    for m in x["made"]:
        q=human(MADE[m["name"]]); m["human"]=repr(q); m["what"]="found again" if q is not None and len(q)==2 and q[1]=="x" and q[0] in x["hidden"] else "a chain of human operations" if q is not None else "not in the human language"; m["used by"]=sum(m["name"] in u and int(i) in good for i,u in U.items())
    R[x["arm"],w,"+".join(x["hidden"]) or "0"]=dict(right=len(good),wrong=len(bad),good=sorted(good),made=[(m["name"],m["what"],m["human"],m["size"],m["used by"],m["at"]) for m in x["made"]],cpu=x["stat"]["cpu"],tables=x["stat"].get("tables",0),fitted=x["stat"].get("fitted",0),fbw=x["stat"].get("fitted but wrong",0)); bad and print("  wrong",x["arm"],w,x["hidden"],bad)
cells=sorted({(k[2],k[1]) for k in R}); arms=[a for a in("0","T","S","L","N") if any(k[0]==a for k in R)]+sorted({k[0] for k in R}-set("0TSLN")); print("hidden   world",*[f"{a:>5s}" for a in arms]); tot=collections.Counter(); ce=lambda w:R.get(("T",w,"0"),{}).get("right")
for h,w in cells:
    g=lambda a:ce(w) if a=="T" else R.get((a,w,h),{}).get("right"); print(f"{h:12s} w{w}",*[f"{'-' if g(a) is None else g(a):>5}" for a in arms]); 
    if h!="0" and "+" not in h:
        for a in arms:
            if g(a) is not None: tot[a]+=g(a); tot[a,h]+=g(a)
print("single operations hidden, all cells:",{k:v for k,v in tot.items() if isinstance(k,str)},"| by operation",{h:{a:tot[a,h] for a in arms if (a,h) in tot} for h in("rev","sort","dedup","inc")})
for k,v in sorted(R.items(),key=lambda z:(z[0][2],z[0][1],z[0][0])):
    if k[0] not in("0","T"): print(k,"right",v["right"],"wrong",v["wrong"],"tables",v["tables"],"fitted",v["fitted"],"refuted by the parents",v["fbw"],"made",v["made"])
json.dump({"|".join(map(str,k)):v for k,v in R.items()},open(D+"/judged.json","w"))
