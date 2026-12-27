"""New worlds from the generator that already exists (neural/deep/worlds.py, the same rules and the same filters), new seeds.  python3 make.py <first> <last>"""
import sys,os; HM=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HM+"/../circle"]
import hole; from hole import *; hole.where=lambda w:f"{HM}/worlds/{w}.json"; from symb import Former as FS; from strike import Former as FE
L.clearlaws(); L.clearrules(); L.shelf(100000,8); S,E=FS(),FE(); X=questions("h"); places(X[85:]); L.shelf(100000,8); r0=random.Random("machines"); LG_=[tuple(r0.randrange(4) for _ in range(r0.randint(4,9))) for _ in range(24)]; CH={tuple(G.safe(p,x,[]) for x in LG_) for k in(1,2,3) for z in itertools.product(UN,repeat=k) for p in [functools.reduce(lambda q,a:(a,q),z,"x")]}
for n in range(int(sys.argv[1]),int(sys.argv[2])+1):
    r=random.Random(f"self hidden operations {n}"); M=[]
    while len(M)<4:
        m=draw(r); T=[(x,m(x)) for x in X]; row=I32([vid(y) for _,y in T]); o=np.empty(4,np.int32)
        if len({y for _,y in T})<30 or tuple(m(x) for x in LG_) in CH or L.onshelf(P(row),P(o),4)>0 or (ok_table(T) and (S.one(T) is not None or E.candidates(T,writes(T),1))): continue
        M.append(m)
    json.dump(dict(seed=f"self {n}",machines=[dump(m) for m in M]),open(hole.where(f"s{n}"),"w"))
print("made",sys.argv[1:],"CPU",round(time.process_time()))
