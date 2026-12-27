"""Worlds that need a new form. The world maker is the old one, but beside the 13 human operations it draws from four hidden ones: random machines that carry something along.
Kept only if they cannot be said by the human language (chains of three, a shelf of 100,000 programs) nor by one rule of the old form. The system is never told that they exist.  python3 worlds.py make <first> <last>"""
import sys,json,random; from machines import *; import loop2 as G
F=lambda w:f"{H}/worlds/{w}.json"
def build(w):
    d=json.load(open(F(w))); M={f"M{k}":undump(m) for k,m in enumerate(d["machines"])}; G.UNARY.update(M)
    try: C,hid=G.make_world(d["seed"],"latent")
    finally: [G.UNARY.pop(n) for n in M]
    return d,M,C,hid
class On:
    """the hidden operations exist only while the world itself is speaking"""
    def __init__(s,M): s.M=M
    def __enter__(s): G.UNARY.update(s.M)
    def __exit__(s,*a): [G.UNARY.pop(n,None) for n in s.M]
def world(w):
    from engine import World
    d,M,C,hid=build(w); po=[i for i,c in enumerate(C) if c[1]]
    def ask(i,x):
        with On(M): return G.safe(C[po[i]][2],x,hid)
    with On(M): T=[{k:v for k,v in G.make_task(C[i][2],hid,f"{d['seed']}:{i}").items() if k!="final"} for i in po]
    return World(ask,T,w)
if __name__=="__main__":
    from engine import *; from symb import Former as FS; from strike import Former as FE
    give(UN); L.clearlaws(); L.clearrules(); L.shelf(100000,8); S,E=FS(),FE(); X=questions("h"); places(X[85:]); L.shelf(100000,8); r0=random.Random("machines"); LG=[tuple(r0.randrange(4) for _ in range(r0.randint(4,9))) for _ in range(24)]; CH={tuple(G.safe(p,x,[]) for x in LG) for k in(1,2,3) for z in itertools.product(UN,repeat=k) for p in [functools.reduce(lambda q,a:(a,q),z,"x")]}; os.makedirs(H+"/worlds",exist_ok=True)
    for n in range(int(sys.argv[2]),int(sys.argv[3])+1):
        r=random.Random(f"hidden operations {n}"); M=[]; why=[]
        while len(M)<4:
            m=draw(r); T=[(x,m(x)) for x in X]; row=I32([vid(y) for _,y in T]); o=np.empty(4,np.int32)
            if len({y for _,y in T})<30: why.append("poor"); continue
            if tuple(m(x) for x in LG) in CH or L.onshelf(P(row),P(o),4)>0: why.append("human"); continue
            if ok_table(T) and (S.one(T) is not None or E.candidates(T,writes(T),1)): why.append("one rule"); continue
            M.append(m)
        json.dump(dict(seed=f"deep hidden {n}",machines=[SC_dump(m) for m in M] if False else [__import__("scan").dump(m) for m in M]),open(F(f"h{n}"),"w")); d,Q,C,hid=build(f"h{n}"); po=[c for c in C if c[1]]
        def needs(p): return False if p=="x" else p[0] in Q or (needs(hid[p[1]]) or needs(p[2]) if p[0]=="I" else any(needs(c) for c in p[1:]))
        print(f"h{n}","posed",len(po),"need a hidden operation",sum(needs(c[2]) for c in po),"thrown away",{k:why.count(k) for k in set(why)},[(m.kf,m.kb,m.each) for m in M],flush=True)
