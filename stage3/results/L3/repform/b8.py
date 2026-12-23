# same cap for every way (20 s = 1e8 applications, restart-free): engine 3 s, then the middle step, then the engine again with what is left. Only the middle step differs. Used data, simulated from records.
import sys,json,collections,math,statistics as st,random
sys.path.insert(0,"."); import a6,b3; from a7sig import sig; import b6base as Q
from multiprocessing import Pool
import a9
X=a6.X; NUM3=[4,60,1000,19500]; NUM8=[9,190,8000,400000]; TAU=5; CAP=1.0e8
IT={i[0]:i for i in X.items("SEP")}
def evid(t_vals,ops,num,mult): return sig(t_vals)*len(t_vals)>math.log2(num[min(3,ops)]*mult)+TAU
def tabs(a,order,K=10):
    off,v=IT[a][1],IT[a][2]; sh,jd=v[:16],v[16:30]; T=a6.tables(off,sh); o=sorted(T,key=lambda z:sig(z[4])) if order=="signal" else random.Random(int(a[1:])).sample(T,min(K,len(T))); w0=0
    for i,(b,q,inv,s,w) in enumerate(o[:K]):
        w0+=b3.cost(off+s,w); z=a6.smallest(off+s,w,3,14)
        if z is None or z[3] is None: continue
        t=X.layers(off+s,w)[z[1]]; e=[t[n] for n in sorted(t) if n-3 in t]
        if evid(e,X.ops(z[2]),NUM3,3*(i+1)): return w0,a6.unfold(off,sh,q,inv,z[3])==list(jd)
    return w0,None
def flat(a,W=8):
    off,v=IT[a][1],IT[a][2]; sh,jd=v[:16],v[16:30]; z=a9.flat(off,sh,W,3)
    if z is None: return 0,None
    if not z[0]: return z[1],None
    u=min(z[0],key=X.ops); return z[1],(a9.flatpred(u,off,sh,W,14)==list(jd)) if evid(sh[W:],X.ops(u),NUM8,1) else None
def go(a): return a,{"formed":tabs(a,"signal"),"random":tabs(a,"random"),"flat":flat(a)}
if __name__=="__main__":
    b=Q.base("SEP"); 
    with Pool(2) as p: M=dict(p.map(go,list(IT),chunksize=16))
    f=json.load(open(Q.B+"sep/sep_fit.json")); S={o["id"]:s for s in f for o in f[s]}; out={}
    for a in IT:
        e=b[a]; r={}
        if e["3"][1]: r={k:(e["3"][0],True,e["3"][2]) for k in ("engine only","formed","random","flat")}
        else:
            r["engine only"]=(e["20"][0],e["20"][1],e["20"][2])
            for k in ("formed","random","flat"):
                w,ok=M[a][k]; w=min(w,CAP)
                if ok is not None: r[k]=(ok,True,e["3"][2]+w)
                else: r[k]=(e["10"][0],e["10"][1],min(CAP,e["10"][2]+w)) if e["10"][1] else (e["20"][0] and e["20"][2]+w<=CAP*1.001,e["20"][1] and e["20"][2]+w<=CAP*1.001,min(CAP,e["20"][2]+w))
        out[a]=r
    json.dump(out,open("policy.json","w"))
    for g in ("LINK","NAT"):
        A=[a for a in out if S[a].startswith(g)]; print("==",g,len(A))
        for k in ("engine only","formed","random","flat"):
            print(k.ljust(12),"right",sum(out[a][k][0] for a in A),"wrong",sum(out[a][k][1] and not out[a][k][0] for a in A),"total work %.4g"%sum(out[a][k][2] for a in A),"= %.3f of the engine"%(sum(out[a][k][2] for a in A)/sum(out[a]["engine only"][2] for a in A)))
        for k in ("engine only","random","flat"):
            G=sum(out[a]["formed"][0] and not out[a][k][0] for a in A); L=sum(out[a][k][0] and not out[a]["formed"][0] for a in A); print("   formed vs",k,"gained",G,"lost",L)
