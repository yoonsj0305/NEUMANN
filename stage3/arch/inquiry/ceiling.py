"""PLAN.md 1-3"""
import sys,os,itertools,random,collections,time
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../discovery"); from ask import *
isun=lambda p:p=="Z" or p=="x" or (len(p)==2 and isun(p[1]))
def plan(ops,X,Z,Qs):
    """choose places without any problem: x is worth what it adds to (inner chain b of <=3 steps, middle place) pairs not yet lit"""
    ix={u:n for n,u in enumerate(sorted(Z,key=lambda u:(len(u),u) if isinstance(u,tuple) else u))}; cols=[]
    chains=[c for k in(0,1,2,3) for c in itertools.product(ops,repeat=k)]
    def go(c,x):
        for o in reversed(c): x=G.UNARY[o](x)
        return x
    M_=np.full((len(X),len(chains)),-1,np.int32)
    for a,x in enumerate(X):
        for b,c in enumerate(chains):
            try: M_[a,b]=ix.get(go(c,x),-1)
            except Exception: pass
    lit=np.zeros((len(chains),len(ix)),bool); left=np.ones(len(X),bool); out=[]; cb=np.arange(len(chains))
    for _ in range(max(Qs)):
        g=np.where(left,((M_>=0)&~lit[cb,np.maximum(M_,0)]).sum(1),-1); a=int(g.argmax()); out.append(X[a]); left[a]=False; ok=M_[a]>=0; lit[cb[ok],M_[a][ok]]=True
    return out
if __name__=="__main__":
    t0=time.process_time(); Qs=(32,64,128,256); rnd=random.Random(5)
    for want in("LOOP-2 list","LOOP-2 int"):
        L=want=="LOOP-2 list"; need=[]; byw=collections.Counter(); opens=collections.Counter(); base=collections.Counter(); un=tot=0; got=collections.Counter(); gotu=collections.Counter(); pl=None; diff=[]; places=collections.defaultdict(list)
        for name,w,C,hid,seed,hs,posed,sb,so in worlds():
            if name!=want: continue
            U=[u for u in G.DOM["universe"] if len(u)<=6] if L else G.DOM["universe"]; Z=set(U[:85]) if L else set(range(64)); X=U[:1365] if L else list(range(2048))
            if pl is None: pl=plan(list(G.UNARY),X,Z,Qs); sh=X[:]; rnd.shuffle(sh); ways={"small first":X,"random":sh,"chosen":pl}
            diff.append(len(so&set(posed))-len(sb))
            for h in hs:
                c=callers(C,posed,h); o=[i for i in c if i not in sb and i in so]; tot+=len(c); sp={i:split(C[i][2],h) for i in c}; u=[i for i in c if isun(sp[i][0]) and isun(sp[i][1]) and "('I'" not in repr(sp[i])]; un+=len(u)
                if not o: continue
                need.append(h); byw[w]+=1; opens[w]+=len(o)
                for way,xs in ways.items():
                    for Q in Qs:
                        t={i:full_table(lambda x,i=i:G.safe(C[i][2],x,hid),*sp[i],hid,xs[:Q],U,Z) for i in c}
                        P=[(i,j) for i,j in itertools.combinations(c,2) if i not in sb or j not in sb]; n=[len(set(t[i])&set(t[j])) for i,j in P]; nu=[len(set(t[i])&set(t[j])) for i,j in P if i in u and j in u]
                        got[way,Q]+=max(n,default=0)>=8; gotu[way,Q]+=max(nu,default=0)>=8; places[way,Q].append(max(nu,default=0))
        print(want,"| needed principles",len(need),"of 20, by world",dict(byw),"| problems they open",sum(opens.values()),dict(opens),"| O minus B by world",diff,"| callers whose outside is unary only",un,"of",tot)
        for way in ways: print("   ",way,{Q:f"any outside {got[way,Q]}, unary outside {gotu[way,Q]}" for Q in Qs},f"of {len(need)}")
        print("CPU",round(time.process_time()-t0),flush=True)
