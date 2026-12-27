"""PLAN.md. Predict which tasks a stored run solved, from the generator's true programs alone. No solver is called.  python3 ladder.py"""
import sys,os,json,random,collections
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path.insert(0,S); import loop1,loop2
def width(p,hid,known,memo=None):
    """fewest operations: a known concept is one operation, an unknown one is written out"""
    if p=="x": return 0
    if p[0] in("I","H"): return (1 if p[1] in known else width(hid[p[1]],hid,known))+width(p[2],hid,known)
    return 1+sum(width(c,hid,known) for c in p[1:])
def climb(posed,prog,hid,d,given=()):
    known=set(given); got=set()
    while True:
        new={i for i in posed if i not in got and width(prog[i],hid,known)<=d}
        if not new: return got
        got|=new; known|=new
def boot(D,B=4000):
    r=random.Random(1); k=len(D); m=sorted(sum(r.choices(D,k=k))/k for _ in range(B)); return sum(D)/k,m[int(.025*B)],m[int(.975*B)]
def rows():
    for wt in("hier","mixed","flat","sparse"):
        for w in(1,2,3):
            for arm in "FLM":
                f=f"{S}/results/LOOP1/{arm}_{wt}_w{w}.json"
                if not os.path.exists(f): continue
                r=json.load(open(f)); C,hid=loop1.make_world(r["world"],wtype="hier" if wt=="sparse" else wt); assert [a for a,_ in C]==r["levels"]
                yield "LOOP-1 "+wt,arm,w,r.get("posed") or list(range(len(C))),[p for _,p in C],hid,{int(i) for i in r["solved"]},()
    for dom in("list","int"):
        for w in range(1,6):
            for arm in("F","L","B","J","O"):
                r=json.load(open(f"{S}/results/LOOP2/{arm}_{dom}_latent_w{w}.json")); loop2.set_domain(dom); C,hid=loop2.make_world(r["seed"],"latent"); assert [a for a,_,_ in C]==r["levels"]
                yield "LOOP-2 "+dom,arm,w,r["posed"],[p for _,_,p in C],hid,{int(i) for i in r["solved"]},r["hidden"] if arm=="O" else ()
if __name__=="__main__":
    T=collections.OrderedDict(); main=[]
    for name,arm,w,posed,prog,hid,real,given in rows():
        d=7 if arm in "BJ" else 4; a=climb(posed,prog,hid,d,given) if arm!="F" else {i for i in posed if width(prog[i],hid,set())<=d}; b={i for i in posed if width(prog[i],hid,set())<=d}; n=len(posed)
        ok=lambda q:sum((i in q)==(i in real) for i in posed)/n; T.setdefault((name,arm),[]).append((n,len(real),len(a),len(b),ok(a),ok(b),len(a&real)))
        if arm=="L": main.append(((name,w),ok(a),ok(b),n))
    print("arm: tasks | solved | rule predicts | no-chain rule predicts | right: rule, no-chain | predicted and solved")
    for (k,arm),v in T.items(): N=sum(x[0] for x in v); print(f"{k:14s} {arm}: {N:3d} | {sum(x[1] for x in v):3d} | {sum(x[2] for x in v):3d} | {sum(x[3] for x in v):3d} | {100*sum(x[4]*x[0] for x in v)/N:.0f}% {100*sum(x[5]*x[0] for x in v)/N:.0f}% | {sum(x[6] for x in v)}")
    N=sum(x[3] for x in main); m=boot([x[1]-x[2] for x in main]); print(f"PLAN: knowledge arms, {len(main)} worlds, {N} tasks: rule {100*sum(x[1]*x[3] for x in main)/N:.0f}% right, no-chain {100*sum(x[2]*x[3] for x in main)/N:.0f}%, difference by world {100*m[0]:+.0f} points [{100*m[1]:+.0f}, {100*m[2]:+.0f}]")
