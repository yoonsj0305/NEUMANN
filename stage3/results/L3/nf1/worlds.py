"""Evaluator side: groups drawn by the frozen generators (abs_world.world: 80 learning problems, 200 evaluation problems; fe_world.layered:
80 and 120) from a seed. usage: worlds.py <seed> <nW> <nU> <nH> <out prefix>. Writes <out>.txt for the solver, whose judged part is only
read by the checking step after an answer is fixed, and <out>_learn.txt with the learning problems"""
import sys,json,os
from multiprocessing import Pool
S=os.path.abspath(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."))); sys.path[:0]=[S,S+"/results/L3/failev"]
import abs_world as W, fe_world as FE, abs_lang as L
tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t)
def one(a):
    seed,g=a; R=[]
    W.USES,W.AROUND=((1,4,4),(3,4,2)) if g[0]=="V" else ((4,4,2),(2,5,3))          # V: most problems use two or three hidden concepts
    if g[0]=="H":
        H,lv,A,B,T=FE.layered(f"{seed}|{g}")
        for part,Q in (("L",A),("E",B)):
            for o in Q: p=T[str(o["id"])]; R.append((part,g,f"{g}-{o['id']}",o["offset"],L.ops(tt(p["term"])),p["shortest"],int(p["summed"]),list(o["fit"])+list(p["judged"]),p["term"]))
    else:
        H,P,_=W.world(f"{seed}|{g}",g[0] in "WV")
        for i,p in enumerate(P): R.append(("L" if i<W.NT else "E",g,f"{g}-{i:03d}",p["offset"],p["k"],p["shortest"],int(p["summed"]),p["v"],p["term"]))
    return R,{g:H if g[0]!="U" else None}
if __name__=="__main__":
    seed,nw,nu,nh,out=sys.argv[1],0,0,0,sys.argv[3]; G=sys.argv[2].split(',')
    with Pool(2) as p: Z=p.map(one,[(seed,g) for g in G],1)
    R=[r for x in Z for r in x[0]]; json.dump({k:v for x in Z for k,v in x[1].items()},open(out+"_lib.json","w"))
    for part,fn in (("E",out+".txt"),("L",out+"_learn.txt")):
        Q=[r for r in R if r[0]==part]; open(fn,"w").write(f"{len(Q)}\n"+"\n".join(" ".join(map(str,(g,i,o,k,s,m,*v))) for _,g,i,o,k,s,m,v,_ in Q)+"\n"); print(fn,len(Q))
    json.dump({r[2]:r[8] for r in R},open(out+"_terms.json","w"))
