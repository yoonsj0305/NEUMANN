"""PLAN 1. Stored worlds and answers only."""
import sys,os,json,collections,ast
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../.."; sys.path[:0]=[S,S+"/combine",S+"/combine/g0"]; import loop2 as G, material as M
size=G.size; P=lambda s:"x" if s in("x","'x'") else ast.literal_eval(s)
def worlds():
    for dom in("list","int"):
        for w in range(1,6):
            R={a:json.load(open(f"{S}/results/LOOP2/{a}_{dom}_latent_w{w}.json")) for a in "BO"}; G.set_domain(dom); C,hid=G.make_world(R["B"]["seed"],"latent"); ok=lambda a:{int(k) for k in R[a]["solved"]}
            yield "LOOP-2 "+dom,w,C,hid,R["B"]["seed"],[i for i,(_,q,_) in enumerate(C) if not q],[i for i,(_,q,_) in enumerate(C) if q],ok("B"),ok("O")
    import world as W
    for w in(1,2,3,4):
        d=json.load(open(f"{S}/combine/g0/run/w{w}.json")); hid=[P(s) for s in d["concepts"]]; C=[(d["levels"][i],i in d["learn"] or i in d["eval"],p) for i,p in enumerate(hid)]; G.set_domain("int"); yield "G0 int",w,C,hid,d["seed"],[int(h) for h in d["callers"]],sorted(d["learn"]),{int(k) for k in d["solved"]},None
def callers(C,posed,h): return [i for i in posed if h in M.calls(C[i][2])]
if __name__=="__main__":
    T=collections.defaultdict(collections.Counter); r_=collections.defaultdict(collections.Counter); e_=collections.defaultdict(list)
    for name,w,C,hid,seed,hs,posed,sb,so in worlds():
        t=T[name]
        for h in hs:
            c=callers(C,posed,h); s=[i for i in c if i in sb]; u=[i for i in c if i not in sb]; t["principles"]+=1; t["callers"]+=len(c); t["callers solved without the principle"]+=len(s)
            t["material: >=2 callers solved"]+=len(s)>=2; t["need: >=1 caller unsolved"]+=len(u)>=1; t["both"]+=len(s)>=2 and len(u)>=1; t["unsolved callers of those"]+=len(u) if len(s)>=2 else 0; t[">=2 callers unsolved"]+=len(u)>=2; t["neither solved twice nor all solved"]+=len(s)<2
            if so is not None: t["unsolved callers that open when the principle is given"]+=sum(i in so for i in u); t["... of principles with <2 solved callers"]+=sum(i in so for i in u) if len(s)<2 else 0
            for i in c: r_[name][size(C[i][2])-1]+=1
            e_[name].append(size(hid[h],hid,True))
    for n,t in T.items(): print(n); [print("   ",k,v) for k,v in t.items()]; print("    operations outside the principle, r:",dict(r_[n]),"| principle written out:",sorted(e_[n]))
