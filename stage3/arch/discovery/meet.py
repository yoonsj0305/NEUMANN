"""PLAN 2 and 3. The true outside structure is GIVEN by us (a ceiling); nothing is searched or found. Then: how often do arbitrary outside structures agree by accident?"""
import sys,random,itertools,collections,statistics as st,time
from window import *
CAP=16
def world_task(C,hid,seed,i,name):
    if name.startswith("G0"): import world as W
    return G.make_task(C[i][2],hid,f"{seed}:{i}")
def split(p,h):
    """the call of h inside p: (inner argument, outer program with a hole Z). First call taken."""
    if p=="x": return None
    if p[0]=="I" and p[1]==h: return p[2],"Z"
    kids=p[2:] if p[0]=="I" else p[1:]
    for n,c in enumerate(kids):
        s=split(c,h)
        if s: k=list(kids); k[n]=s[1]; return s[0],(p[:2] if p[0]=="I" else p[:1])+tuple(k)
def ev(p,x,z,hid):
    if p=="x": return x
    if p=="Z": return z
    if p[0]=="I": return G.run(hid[p[1]],ev(p[2],x,z,hid),hid)
    a=[ev(c,x,z,hid) for c in p[1:]]; return (G.UNARY if len(a)==1 else G.BINARY)[p[0]](*a)
def table(ex,inner,outer,hid,U):
    """middle input -> set of middle values allowed by the example (None: more than CAP values, says nothing)"""
    t={}
    for x,y in ex:
        try: u=G.run(inner,x,hid)
        except Exception: continue
        s=set()
        for v in U:
            try:
                if ev(outer,x,v,hid)==y: s.add(v)
            except Exception: pass
            if len(s)>CAP: break
        if not s: return None
        s=s if len(s)<=CAP else None; t[u]=s if t.get(u) is None else t[u] if s is None else t[u]&s
    return t
if __name__=="__main__":
    t0=time.process_time(); rnd=random.Random(20261225)
    for want in("LOOP-2 list","LOOP-2 int","G0 int"):
        A=collections.defaultdict(list); tot=collections.Counter()
        for name,w,C,hid,seed,hs,posed,sb,so in worlds():
            if name!=want: continue
            U=G.DOM["universe"] if want!="LOOP-2 list" else [u for u in G.DOM["universe"] if len(u)<=6]
            task={}; ops=list(G.UNARY); ctx=[tuple(rnd.choice(ops) for _ in range(rnd.choice((1,2,3)))) for _ in range(60)]
            for h in hs:
                c=callers(C,posed,h)[:6]; tab={}
                for i in c:
                    T=task.setdefault(i,world_task(C,hid,seed,i,name)); s=split(C[i][2],h); ex=T["train"]; n_all=T["train"]+T["test"]
                    tab[i]=table(ex,*s,hid,U); tab[i,"more"]=table(n_all,*s,hid,U) if want!="LOOP-2 list" else None
                good=lambda t:{u:v for u,v in (t or {}).items() if v is not None}
                for k,lab in((lambda i:i,"train"),(lambda i:(i,"more"),"train+test")):
                    if any(tab.get(k(i)) is None for i in c): 
                        if lab=="train+test" and want=="LOOP-2 list": continue
                    g={i:good(tab.get(k(i))) for i in c}; A[lab,"places one problem shows"]+= [len(v) for v in g.values()]; A[lab,"places two problems share"]+=[len(set(g[i])&set(g[j])) for i,j in itertools.combinations(c,2)]
                    un=[i for i in c if i not in sb]; A[lab,"places shared, both unsolved"]+=[len(set(g[i])&set(g[j])) for i,j in itertools.combinations(un,2)]
                    three=c[:3]; al={}
                    for i in three:
                        for u,v in g[i].items(): al[u]=al[u]&v if u in al else v
                    A[lab,"places known after joining three"].append(len(al)); A[lab,"... of them with one value"].append(sum(len(v)==1 for v in al.values()))
            # accidents: two problems that share NO principle, arbitrary unary structures of 1-3 operations split at a random place
            ps=[i for i in posed if C[i][0]>1]; pairs=[p for p in itertools.combinations(ps,2) if not(M.calls(C[p[0]][2])&M.calls(C[p[1]][2]))]; rnd.shuffle(pairs)
            chain=lambda o,z:z if not o else (o[0],chain(o[1:],z)); memo={}
            def tt(i,c,k):
                if (i,c,k) not in memo: memo[i,c,k]=table(task.setdefault(i,world_task(C,hid,seed,i,name))["train"],chain(c[k:],"x"),chain(c[:k],"Z"),hid,U if want!="LOOP-2 list" else U[:1365])
                return memo[i,c,k]
            for i,j in pairs[:4]:
                L=[[t for c in ctx[:25] for k in [rnd.randint(0,len(c))] if (t:=tt(q,c,k))] for q in(i,j)]
                for a in L[0]:
                    for b in L[1]:
                        cm=[u for u in a if u in b and a[u] is not None and b[u] is not None]; agree=all(a[u]&b[u] for u in cm); tot["pairs"]+=1
                        for m in(2,3,4,6,8):
                            if len(cm)>=m: tot["shared>=%d"%m]+=1; tot["shared>=%d and all agree"%m]+=agree and len({min(a[u]&b[u]) for u in cm})>=min(3,m) if agree else 0
        print(want); [print("   ",k,"median",st.median(v),"quartiles",[sorted(v)[len(v)//4],sorted(v)[3*len(v)//4]],"| at least 3 in %.0f%%, at least 8 in %.0f%%"%(100*sum(x>=3 for x in v)/len(v),100*sum(x>=8 for x in v)/len(v)),"n",len(v)) for k,v in A.items() if v]; print("    accidents:",dict(tot),flush=True)
    print("CPU",round(time.process_time()-t0),"s")
