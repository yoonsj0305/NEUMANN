"""python3 bench.py <problem> <seconds> <seeds> [ways] [ending of the file name] : the same time, the same solver and the same law of parts for everybody"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/.."); from invent import *; from store import HOME; OUT=os.path.dirname(os.path.abspath(__file__))+"/../run"
P={"power33":lambda:grid("case33bw"),"oberrhein":lambda:grid("mv_oberrhein"),"ten":tenbar,"ten_all":lambda:tenbar(cut=False),"ten2":lambda:cantilever(4,3,2.3,cases=2),"hanoi":hanoi,"hanoi_all":lambda:hanoi(cut=False),"newyork":newyork,"cant":lambda:cantilever(5,3),"cant_stiff":lambda:cantilever(5,3,umax=25.),"cant2":lambda:cantilever(5,3,umax=30.,cases=2),"big":lambda:cantilever(7,4,2.3,umax=40.,cases=2)}
def habit(way,W): # both: learned on small frames and on small nets; other: only on the kind this problem is not
    f=lambda k:Taste.load(f"{HOME}/habit_{k}.npz"); return None if way=="blind" else [f("frame"),f("net")] if way=="both" else f("net" if W.w.kind=="frame" else "frame") if way=="other" else f(way)
if __name__=="__main__":
    name,sec,seeds=sys.argv[1],float(sys.argv[2]),[int(s) for s in sys.argv[3].split(",")]; ways=sys.argv[4].split(",") if len(sys.argv)>4 else ["both","other","blind","hand","anneal","genes"]; f=f"{OUT}/bench_{name}{sys.argv[5] if len(sys.argv)>5 else ''}.json"; R=json.load(open(f)) if os.path.exists(f) else {}
    W=P[name](); D=begin(W) if W.w.kind!="grid" else Draft(W,W.z0); print(name,"parts",W.w.E,"joints",W.w.J,"start",round(D.price,4),flush=True)
    if name=="cant" and "lp" not in R: v,z=lp(W); d=Draft(W,z); R["lp"]=dict(bound=v,rounded=d.price,breach=d.breach); print("  linear programming:",R["lp"])
    for way in ways:
        for s in seeds:
            k=f"{way} {sec:g} {s}"
            if k in R: continue
            g=np.random.default_rng(s); b=steep(D,g,sec) if way=="hand" else genes(D,g,sec) if way=="genes" else anneal(D,g,sec) if way=="anneal" else rebuild(D,habit(way,W),g,sec,shake=60)
            S=b.m[0].S; R[k]=dict(carried_out=W.true(b.z) if hasattr(W,'true') else None,price=b.price,z=b.z.tolist(),parts=int((b.z>0).sum()),stands=S.stands() if W.w.kind=="frame" else True,breach=b.breach); json.dump(R,open(f,"w"),default=float)
        v=[R[f"{way} {sec:g} {s}"] for s in seeds]; print(f"  {way:8s}",[round(x["price"],4) for x in v],*(["carried out",[x["carried_out"] and round(x["carried_out"],2) for x in v]] if hasattr(W,'true') else []),"parts",[x["parts"] for x in v],"stands",[x["stands"] for x in v],flush=True)
