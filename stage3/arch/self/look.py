"""Before designing: what would an agent find if it looked again at the laws it already keeps?  Stored answers only; no solver is called. Exploratory, used development data.  python3 look.py
 A  the kept laws: which are called by others, which call others
 B  the same laws written again with ALL kept laws available, also the ones learned later (evaluated by values, inside the law's own written-out text)
 C  parts with one open place shared by two or more laws ("hubs"): where do the true hidden principles stand among them?"""
import sys,os,json,ast,random,collections
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../.."; sys.path[:0]=[S,S+"/combine"]; import loop2 as G, material as M
P=lambda s:"x" if s in("x","'x'") else ast.literal_eval(s); refs=lambda p:(lambda a:(G.refs(p,a),a)[1])(set()); size=lambda p:0 if p=="x" else 1+size(p[2]) if p[0] in "IH" else 1+sum(map(size,p[1:]))
def worlds():
    for dom in("list","int"):
        for w in range(1,6):
            r=json.load(open(f"{S}/results/LOOP2/B_{dom}_latent_w{w}.json")); G.set_domain(dom); C,hid=G.make_world(r["seed"],"latent"); G.HIDDEN=hid; rp=random.Random(f"{r['seed']}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}; pr={int(k):P(v["prog"]) for k,v in r["solved"].items()}
            for h in r["hist"]:
                for i in h["solved_now"]:
                    b=f(pr[i])
                    if b not in B and not all(v is None for v in b): B.add(b); inv.append(pr[i])
            yield "LOOP-2 "+dom,w,inv,[pr[i] for h in r["hist"] for i in h["solved_now"]],Q,r["hidden"]
    G.set_domain("int")
    for w in(1,2,3,4):
        d=json.load(open(f"{S}/combine/g0/run/w{w}.json")); C=[P(s) for s in d["concepts"]]; G.HIDDEN=C; rp=random.Random(f"{d['seed']}:probe"); yield "G0 int",w,[P(s) for s in d["inv"]],[P(d["solved"][str(i)]["prog"]) for h in d["hist"] for i in h["solved_now"]],[G.DOM["inp"]["probe"](rp) for _ in range(30)],[int(h) for h in d["callers"]]
def shortest(f,ops,beh):
    """fewest operations for the law f, reading only its own written-out text, when every function in ops (a set of behaviours) counts as one operation"""
    memo={}
    def go(t):
        if t=="x": return 0
        if t in memo: return memo[t]
        b=1+sum(go(c) for c in t[1:])
        for u in set(M.parts(t)):
            if u==t: continue
            q=open_at(t,u)
            if q is not None and beh(q) in ops: b=min(b,1+go(u))
        memo[t]=b; return b
    return go(f)
def open_at(t,u):
    if t==u: return "x"
    if t=="x": return None
    c=[open_at(z,u) for z in t[1:]]; return None if None in c else (t[0],)+tuple(c)
if __name__=="__main__":
    A=collections.defaultdict(collections.Counter); rank=collections.defaultdict(list); hubs=collections.Counter(); tot=collections.Counter()
    for name,w,inv,ans,Q,hidden in worlds():
        c=A[name]; memo={}
        def beh(p):
            if p not in memo: memo[p]=tuple(G.safe(p,x,[]) for x in Q)
            return memo[p]
        full=[M.full(p,inv) for p in inv]; B=[beh(f) for f in full]; use=collections.Counter(k for p in ans for k in refs(p)); hid={h:tuple(G.safe(("H",h,"x"),x,[]) for x in Q) for h in hidden}
        c["laws"]+=len(inv); c["called by a later answer"]+=sum(use[k]>0 for k in range(len(inv))); c["called twice or more"]+=sum(use[k]>1 for k in range(len(inv))); dv=[k for k in range(len(inv)) if refs(inv[k])]; c["derived (calls another law)"]+=len(dv); c["derived and called"]+=sum(use[k]>0 for k in dv); c["not derived, never called"]+=sum(use[k]==0 for k in range(len(inv)) if k not in dv)
        now=again=true=0
        for k,f in enumerate(full):
            a=size(inv[k]); o=set(B[:k]+B[k+1:]); s=min(a,shortest(f,o,beh)); z=min(s,shortest(f,o|set(hid.values()),beh)); now+=a; again+=s; true+=z; c["shorter when looked at again"]+=s<a; c["shorter still with the true principles"]+=z<s
        c["operations as written"]+=now; c["operations looked at again"]+=again; c["operations with the true principles"]+=true
        cnt=collections.Counter(); ln={}
        for f in full:
            seen=set()
            for t in set(M.parts(f)):
                for q in M.cut(t)|{t}:
                    n=size(q)
                    if n<2: continue
                    b=beh(q)
                    if sum(v is not None for v in b)<20: continue
                    seen.add(b); ln[b]=min(ln.get(b,99),n)
            for b in seen: cnt[b]+=1
        own=set(B); cand=[b for b in cnt if cnt[b]>1 and b not in own]; cand.sort(key=lambda b:(-(cnt[b]-1)*(ln[b]-1),-cnt[b])); hubs[name]+=len(cand); tot[name]+=len(hid)
        for h,b in hid.items():
            if b in cand: rank[name].append((cand.index(b)+1,len(cand),cnt[b]))
    for n in A: print(n,dict(A[n])); print("   hubs (shared by >=2 laws, not itself a kept law):",hubs[n],"| hidden principles",tot[n],"| among the hubs",len(rank[n]),"| their place (rank of how many, laws holding it):",sorted(rank[n]))
