"""FORM-1, evaluator's side: phenomena with a state that is never shown. usage: phen.py <seed> <kinds, e.g. M,M,F,J,O,R> <out.json>
One phenomenon: a hidden law s' = f(s, y) on 5-8 states, a reading y' = g(s', x, r1, r2) in which s passes through an operation that loses information (max min div mod half),
(data revised once at gate D0: 5-8 living states instead of 3-8, and the state must still matter in terms 17-30 of every later problem)
64 trajectories to learn from, 16 to promote on, 20 later problems in which the same law is seen through a reading never seen before. The learner's file holds observations only."""
import sys,json,random
UN={"inc":lambda a:a+1,"dec":lambda a:max(a-1,0),"dbl":lambda a:2*a,"half":lambda a:a//2,"sq":lambda a:a*a}
BN={"add":lambda a,b:a+b,"sub":lambda a,b:max(a-b,0),"mul":lambda a,b:a*b,"div":lambda a,b:a//b if b else None,"mod":lambda a,b:a%b if b else None,"max":max,"min":min}
LOSS={"max","min","div","mod","half"}; CAP=10**6
def ev(t,e):
    if isinstance(t,int): return t
    if isinstance(t,str): return e[t]
    a=ev(t[1],e)
    if a is None: return None
    if t[0] in UN: v=UN[t[0]](a)
    else:
        b=ev(t[2],e)
        if b is None: return None
        v=BN[t[0]](a,b)
    return v if v is None or v<=10**12 else None
def has(t,l): return t==l if not isinstance(t,tuple) else any(has(c,l) for c in t[1:])
def lossy(t): return isinstance(t,tuple) and any(has(c,"s") and (t[0] in LOSS or lossy(c)) for c in t[1:])
def term(r,k,leaves):
    if not k: return r.choice(leaves)
    o=r.choice(list(UN)+list(BN))
    if o in UN: return (o,term(r,k-1,leaves))
    l=r.randrange(k); return (o,term(r,l,leaves),term(r,k-1-l,leaves))
def law(r,kind,K):
    """the hidden law: {'k','m','tab'}: next state = tab[s][y mod m]; half of them are written by a short formula, half are drawn freely"""
    while True:
        m=1 if kind=="M" else r.choice((2,3)); form=None
        if r.random()<.5:
            c=[i for i in range(1,K+1)]; form=term(r,r.choice((1,2)),["s"]+(["q"]*2 if m>1 else [])+[r.choice(c)]); form=("mod",form,K)
            if not has(form,"s") or (m>1 and not has(form,"q")): continue
            tab=[[ev(form,{"s":s,"q":q}) for q in range(m)] for s in range(K)]
            if any(x is None for t in tab for x in t): continue
        elif m==1: p=list(range(K)); r.shuffle(p); tab=[[0] for _ in p]; [tab[a].__setitem__(0,b) for a,b in zip(p,p[1:]+p[:1])]
        else: tab=[[r.randrange(K) for _ in range(m)] for _ in range(K)]
        S=set(range(K))                                                                  # states that keep coming back
        while True:
            T={tab[s][q] for s in S for q in range(m)}
            if T==S: break
            S=T
        if len(S)<5 or (m>1 and sum(len(set(t)) > 1 for s,t in enumerate(tab) if s in S)<2): continue
        L={"k":K,"m":m,"tab":tab,"form":repr(form),"live":sorted(S)}
        W=[]                                                                             # the state must move: at least 3 values, changing in half of the steps
        for _ in range(30):
            q=[r.choice(L["live"])]
            for _ in range(26): q.append(tab[q[-1]][r.randrange(m)])
            W.append(len(set(q))>=3 and sum(a!=b for a,b in zip(q,q[1:]))>=13)
        if sum(W)>=27: return L
def run(r,L,g,n,s=None):
    y=[r.randint(0,60) for _ in range(3)]; s=r.choice(L["live"]) if s is None else s; S=[s]
    for i in range(1,3): S.append(L["tab"][S[-1]][y[i-1]%L["m"]])
    for i in range(3,n):
        s=L["tab"][S[-1]][y[-1]%L["m"]]; v=ev(g,{"s":s,"p":S[-1],"x":i,"r1":y[-1],"r2":y[-2]})
        if v is None or v>CAP: return None
        S.append(s); y.append(v)
    return y,S
def shown(L,g,y):
    """does the state matter in terms 17-30 of this very sequence: on average at most 70% of the states would have given the same term"""
    a=[sum(ev(g,{"s":s,"x":i,"r1":y[i-1],"r2":y[i-2]})==y[i] for s in L["live"]) for i in range(16,30)]; return sum(a)/len(a)<=.7*len(L["live"])
def reading(r,L,avoid):
    while True:
        g=term(r,r.choice((1,2,2,3,3,3)),["s","s","r1","r1","r2","x"])
        if repr(g) in avoid or not has(g,"s") or not lossy(g): continue
        T=[run(r,L,g,30) for _ in range(12)]
        if any(t is None for t in T): continue
        if sum(len(set(y[3:]))>=9 for y,_ in T)<9: continue                               # the observations themselves must not be a short cycle
        amb=[]; mv=sum(len(set(S[3:]))>=3 for _,S in T)
        if mv<9: continue
        for y,S in T:
            for i in range(3,30): amb.append(sum(ev(g,{"s":s,"x":i,"r1":y[i-1],"r2":y[i-2]})==y[i] for s in L["live"]))
        n=len(L["live"]); u=sum(a==1 for a in amb)/len(amb)
        late=[a for j,a in enumerate(amb) if j%27>=13]                                     # still shown in terms 17-30
        if u>.5 or sum(amb)/len(amb)>.7*n or sum(late)/len(late)>.7*n: continue                                        # one look must not give the state away, and something must be shown
        return g
def make(r,kind):
    if kind=="O":
        while True:
            g=term(r,r.choice((2,3)),["r1","r1","r2","x"]); L={"k":1,"m":1,"tab":[[0]],"live":[0],"form":""}; T=[run(r,L,g,60) for _ in range(80)]
            if any(t is None for t in T) or sum(len(set(y[3:]))>=9 for y,_ in T)<70: continue
            return {"kind":"O","law":L,"g":g,"traj":[t[0] for t in T],"later":[]}
    if kind=="R":
        T=[]
        for _ in range(80):
            y=[r.randint(0,60) for _ in range(3)]
            while len(y)<60: y.append(max(0,y[-1]+r.choice((-7,-4,-2,1,3,5,9))))
            T.append(y)
        return {"kind":"R","law":None,"g":None,"traj":T,"later":[]}
    while True:
        L=law(r,"M" if kind=="M" else "F",r.randint(5,8))
        g=("sub",("add",("add","r1",r.randint(0,3)),"p"),"s") if kind=="J" else reading(r,L,set()); T=[]
        for _ in range(400):
            t=run(r,L,g,60)
            if t and len(T)<80: T.append(t)
        if len(T)<80: continue
        used={repr(g)}; later=[]
        while len(later)<20:
            h=reading(r,L,used); t=run(r,L,h,30)
            if t and shown(L,h,t[0]): used.add(repr(h)); later.append({"g":h,"y":t[0],"s":t[1]})
        return {"kind":kind,"law":L,"g":g,"traj":[t[0] for t in T],"states":[t[1] for t in T],"later":later}
if __name__=="__main__":
    r=random.Random(sys.argv[1]); P=[]
    for i,k in enumerate(sys.argv[2].split(",")):
        p=make(random.Random(f"{sys.argv[1]}|{i}|{k}"),k); p["id"]=f"{k}{i}"; P.append(p); print(p["id"],p["law"] and {a:p["law"][a] for a in ("k","m","live","form","tab")},p["g"],p["traj"][0][:16],flush=True)
        for q in p["later"][:3]: print("    ",q["g"],q["y"][:14])
    json.dump(P,open(sys.argv[3],"w"))
