import sys,os,pickle,math,json; sys.path[:0]=["/tmp/lab/f081b","/tmp/lab/f081b/test"]
import numpy as np,others,said_as; from sayings import *
def read(e): # equation -> [(pieces [(blank, quantities)], coefficient)]
    return [([(lambda b:(b[0],tuple(b[1])))(blank(q)) for q in pieces(m)],c) for m,c in summed(e).items()]
def laws(part,k=None): return [[read(said_as.post(e)) for e in p["e"]] for p in others.load(part)[:k]]
def bed(f="/tmp/lab/w9/dump_told.pkl"):
    R=pickle.load(open(f,"rb")); B=[]
    for r in R:
        O=[]
        for o in r["O"]:
            try: o["L"]=[read(e) for e in o["e"]]
            except Exception: continue
            O.append(o)
        B.append(dict(r,O=O))
    return B
def judge(B,price,true=True,show=False):
    a=b=w=0; miss=[]
    for r in B:
        O=[o for o in r["O"] if true or not o["true"]]
        if not O: continue
        S=[o["m"]+r["ln"]*(o["num"]-o["ties"])+price(o["L"],r["d"]) for o in O]; i=int(np.argmin(S)); ok=O[i]["off"]<.03; a+=ok; can=any(o["off"]<.03 for o in O); b+=can
        S=np.array(S); g=np.array([o["off"]<.03 for o in O]); 
        if can: w+=min(max(S[g].min()-S[~g].min() if (~g).any() else -30,-30),30)
        if can and not ok: miss.append((r["id"],S[g].min()-S[i]))
    if show: print(miss)
    return a,b,round(w/max(b,1),2)
class Uni:
    def __init__(s,L,again=1.5):
        n={}; s.again=again
        for sy in L:
            for p in {p for eq in sy for T,_ in eq for p,_ in (T or [((),())])}: n[p]=n.get(p,0)+1
        s.T=Tongue(n)
    def __call__(s,L,d):
        seen=set(); o=0.
        for eq in L:
            for T,_ in eq:
                k=repr(T); c=sum(s.T.cost(p) for p,_ in T) if T else s.T.cost(()); o+=min(c,s.again) if k in seen and len(T)>0 and not(len(T)==1 and T[0][0]==(("x0",1),)) else c; seen.add(k)
        return o
if __name__=="__main__":
    B=bed(); 
    for k in (0,16,64,157):
        L=laws("life",k); print(k,judge(B,Uni(L)),judge(B,Uni(L),False))
    print("free",judge(B,lambda L,d:0),judge(B,lambda L,d:4*sum(len(e) for e in L)))
    print("dev itself",judge(B,Uni(laws("dev"))))
