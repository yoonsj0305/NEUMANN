"""The frozen loop D (neural/deep, untouched) on the same worlds with the same total CPU.  python3 dloop.py <world> <cpu>"""
import sys,os,json,random; H=os.path.dirname(os.path.abspath(__file__)); D=H+"/../../neural/deep"; sys.path[:0]=[D]
B_=H; from engine import *; import worlds as WO; from strike import Former as FE; from symb import Former as FS; w,T=sys.argv[1],float(sys.argv[2]); WO.F=lambda n:f"{B_}/../worlds/{n}.json"; W_=WO.world(w); give(UN); s=Grow(W_,T,FS(),None,FE(),carry=Exact()); s.run(); cpu=s.t()
d,M,C,hid=WO.build(w); po=[i for i,c in enumerate(C) if c[1]]; r_=random.Random("judge circle"); LG=[tuple(r_.randrange(4) for _ in range(r_.randint(*a))) for a,n in(((6,20),200),((30,60),60),((100,200),40)) for _ in range(n)]
def ok(n,p):
    with WO.On(M): F=G.make_task(C[po[n]][2],hid,f"{d['seed']}:{po[n]}")["final"]; Y=[G.run(C[po[n]][2],x,hid) for x in LG]
    try: return all(G.safe(p,x,W_.inv)==y for x,y in F) and all(G.run(p,x,W_.inv)==y for x,y in zip(LG,Y))
    except Exception: return False
R={int(n):ok(n,p) for n,p in W_.solved.items()}; json.dump(dict(world=w,cpu=cpu,solved=R),open(f"{B_}/run/d_{w}.json","w")); print(w,"solved",R,"cpu",round(cpu,1))
