"""PLAN.md. Stored LOOP-2 solutions only; nothing is solved here.  python3 material.py"""
import sys,os,json,random,ast,itertools,collections
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path.insert(0,S); import loop2 as G
def full(p,inv):
    """learned operators written out; a call of a hidden concept (arm O) stays a call"""
    if p=="x": return p
    if p[0]=="I": return sub(full(inv[p[1]],inv),full(p[2],inv))
    if p[0]=="H": return ("H",p[1],full(p[2],inv))
    return (p[0],)+tuple(full(c,inv) for c in p[1:])
def sub(b,u):
    if b=="x": return u
    if b[0]=="H": return ("H",b[1],sub(b[2],u))
    return (b[0],)+tuple(sub(c,u) for c in b[1:])
kids=lambda p:() if p=="x" else (p[2],) if p[0]=="H" else p[1:]
def parts(p):
    yield p
    for c in kids(p): yield from parts(c)
def cut(p):
    """all terms got from p by replacing every occurrence choice of ONE inner value by the hole; the hole is written "x" and no other input is left"""
    o=set()
    for u in set(parts(p)):
        def go(t):
            if t==u: return "x"
            if t=="x": return None
            c=[go(z) for z in kids(t)]
            return None if None in c else ((t[0],t[1])+tuple(c) if t[0]=="H" else (t[0],)+tuple(c))
        if u!=p:
            q=go(p)
            if q is not None: o.add(q)
    return o
un=lambda p:p!="x" and (len(p)==2 or p[0]=="H")
def segs(p):
    o=set()
    for t in parts(p):
        c=[]
        while un(t):
            c.append(t); t=kids(t)[0]
            b="x"
            for z in reversed(c): b=("H",z[1],b) if z[0]=="H" else (z[0],b)
            o.add(b)
    return o
def world(dom,arm,w):
    r=json.load(open(f"{S}/results/LOOP2/{arm}_{dom}_latent_w{w}.json")); G.set_domain(dom); C,hid=G.make_world(r["seed"],"latent"); G.HIDDEN=hid; rp=random.Random(f"{r['seed']}:probe"); P=[G.DOM["inp"]["probe"](rp) for _ in range(30)]
    beh=lambda p:tuple(G.safe(p,x,[]) for x in P); inv=[]; B=set(); f=lambda p:tuple(G.safe(p,x,inv) for x in P)
    if arm=="O": inv+=[("H",k,"x") for k in r["hidden"]]
    B={f(p) for p in inv}|{f("x")}|{f((o,"x")) for o in G.UNARY}; prog={int(k):ast.literal_eval(v["prog"]) for k,v in r["solved"].items()}
    for h in r["hist"]:
        for i in h["solved_now"]:
            b=f(prog[i])
            if b not in B and not all(v is None for v in b): B.add(b); inv.append(prog[i])
    assert len(inv)==r["n_ops"],(arm,dom,w,len(inv),r["n_ops"])
    return r,C,hid,P,beh,{i:full(p,inv) for i,p in prog.items()}
def one(dom,arm,w):
    r,C,hid,P,beh,sol=world(dom,arm,w); xs={}; out=[]
    look={i:{"M":{beh(t) for t in parts(p)},"J":{beh(t) for t in segs(p)},"hole":{beh(q) for t in set(parts(p)) for q in cut(t)}|{beh(t) for t in parts(p)}} for i,p in sol.items()}
    vals={i:[beh(t) for t in set(parts(p))] for i,p in sol.items()}
    for h in r["hidden"]:
        b=beh(("H",h,"x")); call=[i for i in r["posed"] if h in calls(C[i][2])]; ap=lambda v:tuple(None if a is None else G.safe(("H",h,"x"),a,[]) for a in v)
        def seen(i):
            V=set(vals[i]); return any((z:=ap(v))!=v and z in V and sum(q is not None for q in z)>=20 for v in V)
        body=fullh(hid[h],hid); cls={"M":True,"J":all(un(t) for t in parts(body) if t!="x")}
        out.append(dict(level=C[h][0],callers=len(call),solved=sum(i in sol for i in call),unary=cls["J"],**{k:[i for i in sol if b in look[i][k]] for k in("M","J","hole")},value=[i for i in sol if seen(i)]))
    cnt=collections.Counter()
    for i in sol:
        for k in("M","J","hole"):
            for b in look[i][k]: cnt[k,b]+=1
    triv={beh("x")}|{beh((o,"x")) for o in G.UNARY}; own={beh(sol[i]) for i in sol}
    sh={k:sum(c>=2 and b not in triv and b not in own and sum(v is not None for v in b)>=20 for (q,b),c in cnt.items() if q==k) for k in("M","J","hole")}
    return out,sh,len(sol)
def calls(p):
    a=set(); G.refs(p,a); return a
def fullh(p,hid):
    if p=="x": return p
    if p[0]=="I": return sub(fullh(hid[p[1]],hid),fullh(p[2],hid))
    return (p[0],)+tuple(fullh(c,hid) for c in p[1:])
if __name__=="__main__":
    for dom in("list","int"):
        print("==",dom)
        for arm in("L","B","O"):          # J adds operators that its record does not spell out, so its answers cannot be rebuilt; the plan did not need it
            R=[one(dom,arm,w) for w in range(1,6)]; H=[h for o,_,_ in R for h in o]; g=lambda k,m,l=None:sum(len(h[k])>=m for h in H if l is None or h["level"]==l)
            if arm=="L": print("hidden principles",len(H),"| written out, one unary chain (all that J can form):",sum(h["unary"] for h in H))
            print(f"{arm}: solutions {sum(n for *_,n in R)} | principles with >=2 of their callers solved {sum(h['solved']>=2 for h in H)} (layer 2: {sum(h['solved']>=2 for h in H if h['level']==2)}, layer 4: {sum(h['solved']>=2 for h in H if h['level']==4)}) | present in >=1 / >=2 solutions: as M part {g('M',1)}/{g('M',2)}, J chain {g('J',1)}/{g('J',2)}, one-hole part {g('hole',1)}/{g('hole',2)}, by value only counted {g('value',1)}/{g('value',2)} | one-hole but not M or J in >=2: {sum(len(h['hole'])>=2 and len(h['M'])<2 and len(h['J'])<2 for h in H)} | any shared new part (>=2 solutions): M {sum(s['M'] for _,s,_ in R)}, J {sum(s['J'] for _,s,_ in R)}, one-hole {sum(s['hole'] for _,s,_ in R)}")
