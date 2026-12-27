import sys,json,math
sys.path.insert(0,"."); import b8; Q=b8.Q
from multiprocessing import Pool
if __name__=="__main__":
    b=Q.base("SEP"); f=json.load(open(Q.B+"sep/sep_fit.json")); S={o["id"]:s for s in f for o in f[s]}
    with Pool(2) as p: M=dict(p.map(b8.go,list(b8.IT),chunksize=16))
    json.dump(M,open("mid.json","w")); D={}
    for a in b8.IT:
        e=b[a]; r=D[a]={}
        for n in ("1","3","10","20","80"): r["engine %s s"%n]=e[n]
        for n in ("1","3"):
            for k in ("formed","random","flat"):
                w,ok=M[a][k]; r[f"engine {n} s, then {k}"]=e[n] if e[n][1] else (bool(ok),ok is not None,e[n][2]+w)
    json.dump(D,open("replace.json","w"))
    for g in ("LINK","NAT",""):
        A=[a for a in D if S[a].startswith(g)]; print("==",g or "all",len(A)); ref=sum(D[a]["engine 20 s"][2] for a in A)
        for k in D[A[0]]: 
            R=sum(D[a][k][0] for a in A); W=sum(D[a][k][1] and not D[a][k][0] for a in A); w=sum(D[a][k][2] for a in A); print(k.ljust(26),"right",R,"wrong",W,"work/problem %.3g"%(w/len(A)),"= %.2f of 20 s"%(w/ref),"work per right answer %.3g"%(w/R))
    def pair(x,y,g=""):
        A=[a for a in D if S[a].startswith(g)]; G=sum(D[a][x][0] and not D[a][y][0] for a in A); L=sum(D[a][y][0] and not D[a][x][0] for a in A); m=G+L; p=min(1,2*sum(math.comb(m,i) for i in range(min(G,L)+1))/2**m); print(f"{g or 'all'}: {x} vs {y}: gained {G} lost {L} p={p:.2g}")
    for g in ("LINK","NAT"):
        for y in ("engine 20 s","engine 80 s","engine 3 s, then random","engine 3 s, then flat"): pair("engine 3 s, then formed",y,g)
