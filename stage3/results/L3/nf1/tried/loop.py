"""the loop of one world: solve with what is known -> write and collect bodies -> justify them by what they save -> practise -> solve again.
usage: loop.py <pre> <arm> <rounds> <out> [worlds]; arms: S spelled parts only; I also bodies written by the network; L by the linear learner; R bodies drawn without looking at the problem"""
import subprocess,shutil,json
from former import *
SCH="2:0.005,3:0.495"
def edges(s,b,ar):
    """uses of a body inside a solution, by values, up to three holes"""
    n=len(s.keys); env=dict(s.env); idx=np.array(list(itertools.product(range(n),repeat=ar)),int).reshape(-1,ar) if ar else np.zeros((1,0),int)
    w=L.value(b,{**{k:v[None,:] for k,v in env.items()},**{f"#{i}":s.mat[idx[:,i]] for i in range(ar)}}); w=np.broadcast_to(w,(len(idx),s.mat.shape[1])); out=[]
    ok=np.nonzero(~np.isnan(w).any(1))[0]
    if not len(ok): return out
    hit=np.nonzero(np.isin(w[ok,-1],s.mat[:,-1])&np.isin(w[ok,-2],s.mat[:,-2]))[0]
    for q in ok[hit]:
        j=s.pos.get(tuple(w[q]))
        if j is not None and s.keys[j] not in s._ls and j not in idx[q]: out.append((j,list(idx[q])))
    return out
def bits(A):
    m=[sum(a==k for a,_ in A) for k in range(4)]; k=[sum(o for a,o in A if a==q) for q in range(4)]; z=4+m[0]
    return math.log2(5+m[1]+2*(7+m[2])*z+3*m[3]*z*z),math.log2(5+k[1]+2*(7+k[2])*z+3*k[3]*z*z)
import math
def select(S,cand):
    """the frozen objective of abs_lang.form (work of the enumeration, library included), for bodies of up to three holes from any source. cand: {identity: (body, origin)}"""
    C=[]; E=[]
    for k,(b,o) in cand.items():
        ar=len(holes(b)); e=[edges(s,b,ar) for s in S]
        if sum(map(bool,e))>=2: C.append((b,ar,o)); E.append(e)
    B={}
    def J(Lb):
        cb,wb=bits([(C[i][1],L.ops(C[i][0])) for i in Lb]); tot=0
        for i in Lb:                                     # writing the library: a body may use smaller ones
            key=(i,tuple(sorted(j for j in Lb if L.ops(C[j][0])<L.ops(C[i][0]))))
            if key not in B:
                if i not in B:
                    ok=~np.isnan(L.value(C[i][0],ENV)); B[i]=L.Solution(C[i][0],{q:v[ok] for q,v in ENV.items()},("#0","#1","#2")+L.LEAVES)
                e=[]
                for j in key[1]:
                    if (i,j,"e") not in B: B[i,j,"e"]=edges(B[i],C[j][0],C[j][1])
                    e+=B[i,j,"e"]
                B[key]=B[i].size(e) if e else L.ops(C[i][0])
            tot+=cb*B[key]
        for j,s in enumerate(S):
            e=[x for i in Lb for x in E[i][j]]; z=sz(j,tuple(i for i in Lb if E[i][j]),e); tot+=(z-1)*cb+wb if z else 0
        return tot
    M={}
    def sz(j,k,e):
        if (j,k) not in M: M[j,k]=S[j].size(e) if e else L.ops(S[j].t)
        return M[j,k]
    lib=[]; best=J([])
    while True:
        g=[(J(lib+[i]),i) for i in range(len(C)) if i not in lib]+[(J([x for x in lib if x!=i]),-1-i) for i in lib]
        if not g or min(g)[0]>=best-1e-9: break
        best,i=min(g); lib=lib+[i] if i>=0 else [x for x in lib if x!=-1-i]
    return [C[i] for i in lib],len(C)
def spelled(S):
    cand={}; seen={}
    def parts(t):
        if not isinstance(t,str):
            yield t
            for c in t[1:]: yield from parts(c)
    for n,s in enumerate(S):
        for u in set(parts(s.t)):
            for p in L.patterns(u,s.env,6):
                if L.ops(p)<2: continue
                k=usable(p)
                if k is None: continue
                seen.setdefault(k,set()).add(n)
                if k not in cand or (L.ops(p),repr(p))<(L.ops(cand[k]),repr(cand[k])): cand[k]=p
    return {k:(b,"spelled") for k,b in cand.items() if len(seen[k])>=2}
def solve(prob,out,d,rows=None,pm=.1):
    subprocess.run(["./run",prob,"net","weights/N.bin",SCH,d+("+"+rows if rows else ""),str(pm),"0","1"],stdout=open(out,"w"),check=True)
if __name__=="__main__":
    pre,arm,R,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]; P=truth(pre+"_learn.txt"); W=sys.argv[5].split(",") if len(sys.argv)>5 else sorted({p["g"] for p in P.values()}); os.makedirs(out,exist_ok=True)
    s=Sub("JL.pkl","lin") if arm=="L" else Sub("J.pkl") if arm in "IR" else None; ref=reference(s) if s else None; txt=open(pre+"_learn.txt").read().split("\n")[1:]; log=open(out+"/log.jsonl","a")
    for g in W:
        prob=f"{out}/{g}.prob"; Q=[l for l in txt if l.startswith(g+" ")]; open(prob,"w").write(f"{len(Q)}\n"+"\n".join(Q)+"\n"); d=f"{out}/r0"; os.makedirs(d,exist_ok=True); open(f"{d}/{g}.txt","w").close(); solve(prob,f"{out}/{g}.0.sol",d)
        for r in range(1,R+1):
            t0=time.process_time(); fn=f"{out}/{g}.{r-1}.sol"; S=sols(P,fn,g); cand=spelled(S); a=len(cand); nb=0
            for l in open(f"{out}/r{r-1}/{g}.txt"): b=parse(l.strip()); cand.setdefault(ident(b),(b,"kept"))
            if s:
                G,V,m=goals(P,fn,g)
                if arm=="R": V=V.copy(); T_,V2,m2=None,None,None
                rk,nb=propose(s,G,V,m,ref,seed=r) if arm!="R" else blind(s,G,m,ref,r)
                for b,sc,_ in rk[:150]: cand.setdefault(usable(b),(b,"written"))
            Lb,n=select(S,cand); d=f"{out}/r{r}"; os.makedirs(d,exist_ok=True); open(f"{d}/{g}.txt","w").write("".join(sx(b)+"\n" for b,_,_ in Lb)); t1=time.process_time(); solve(prob,f"{out}/{g}.{r}.sol",d)
            log.write(json.dumps({"g":g,"round":r,"spelled":a,"written":nb,"pool":len(cand),"common":n,"kept":[(sx(b),o) for b,_,o in Lb],"cpu":t1-t0})+"\n"); log.flush(); print(g,r,"pool",len(cand),"common",n,"kept",len(Lb),dict(collections.Counter(o for _,_,o in Lb)),"%.0f s"%(t1-t0),flush=True)
