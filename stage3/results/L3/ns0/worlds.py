"""Evaluator side: groups drawn by the frozen generators (abs_world.world: 80 learning problems, 200 evaluation problems; fe_world.layered:
80 and 120) from a seed. usage: worlds.py <seed> <nW> <nU> <nH> <out prefix>. Writes <out>.txt for the solver, whose judged part is only
read by the checking step after an answer is fixed, and <out>_learn.txt with the learning problems"""
import sys,json,os
from multiprocessing import Pool
S=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../..")); sys.path[:0]=[S,S+"/results/L3/failev"]
import abs_world as W, fe_world as FE, abs_lang as L
tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t)
def one(a):
    seed,g=a; R=[]
    if g[0]=="H":
        H,lv,A,B,T=FE.layered(f"{seed}|{g}")
        for part,Q in (("L",A),("E",B)):
            for o in Q: p=T[str(o["id"])]; R.append((part,g,f"{g}-{o['id']}",o["offset"],L.ops(tt(p["term"])),p["shortest"],int(p["summed"]),list(o["fit"])+list(p["judged"]),p["term"]))
    else:
        H,P,_=W.world(f"{seed}|{g}",g[0]=="W")
        for i,p in enumerate(P): R.append(("L" if i<W.NT else "E",g,f"{g}-{i:03d}",p["offset"],p["k"],p["shortest"],int(p["summed"]),p["v"],p["term"]))
    return R
if __name__=="__main__":
    seed,nw,nu,nh,out=sys.argv[1],*map(int,sys.argv[2:5]),sys.argv[5]; G=[f"W{i}" for i in range(1,nw+1)]+[f"U{i}" for i in range(1,nu+1)]+[f"H{i}" for i in range(1,nh+1)]
    with Pool(2) as p: R=[r for x in p.map(one,[(seed,g) for g in G],1) for r in x]
    for part,fn in (("E",out+".txt"),("L",out+"_learn.txt")):
        Q=[r for r in R if r[0]==part]; open(fn,"w").write(f"{len(Q)}\n"+"\n".join(" ".join(map(str,(g,i,o,k,s,m,*v))) for _,g,i,o,k,s,m,v,_ in Q)+"\n"); print(fn,len(Q))
    json.dump({r[2]:r[8] for r in R},open(out+"_terms.json","w"))
