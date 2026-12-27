"""One world = several hidden operations. All problems lie in one heap, unlabelled. A round: write every open problem again with the present vocabulary -> estimate one unknown and all surroundings together -> make it exact, check -> into the vocabulary.
arms: net | win (no network, tables) | few (no joint estimate) | soft (the network alone: its own reading is the operation, nothing made exact)      grow=False: what is formed closes the problems it explains but does not enter the vocabulary"""
from base import *
KS=(1,2,3,4)
def tryone(kind,sec,seed,j=.4,fix=1,guess=1):
    """one attempt at one unknown. few: from one to three problems, no estimate | net, win: estimate the unknown and all surroundings together, then make it exact | soft: the network's own reading | back: what the exact side could explain so far is told to the network, which goes on from there; the exact side then goes on from what it had"""
    t=cpu(); info=(D*3)(); L.guess_(guess)
    if kind=="few": L.flat_(); s=L.settle_(sec,ints((1,2,3)),3,seed,fix,info)
    elif kind=="back": L.drop_(); L.tellnet_(); L.joint_(0,sec*j,seed,0,.3,1.); s=L.settle_(sec-(cpu()-t),ints(KS),4,seed,fix|2,info); L.quiet_()
    else:
        L.drop_(); L.joint_(int(kind=="win"),sec*j if kind!="soft" else sec*.95,seed,0,0.,1.); s=L.asis_(info) if kind=="soft" else L.settle_(sec-(cpu()-t),ints(KS),4,seed,fix,info)
    return s,int(info[0]),cpu()-t
ARMS=dict(few=("few",),net=("net",),win=("win",),soft=("soft",),integ=("few","net","back"),integ0=("few","net"),statw=("few","win"))
def rnd(arm,sec,seed,acc=36.,one=3.,patience=3,**k):
    """attempts by turns until the best one has been reached three times, or has stood for `patience` full turns, or the time is over"""
    t=cpu(); K=ARMS[arm]; best=0; by=None; n=since=again=0; log=[]
    while cpu()-t<sec-.3:
        kd=K[n%len(K)]
        if kd=="back" and best<=0: kd="net"
        if kd=="back": L.recall_()
        s,e,c=tryone(kd,min(one,sec-(cpu()-t)),seed*100+n,**k); n+=1; log.append((kd,round(s)))
        if s>best+1e-6: best=s; by=kd; since=again=0; L.store_()
        else: since+=1; again+=kd!="back" and abs(s-best)<1e-6
        if best>acc and (again>=2 or since>=patience*len(K)): break
    if best>0: L.recall_()
    return dict(by=by,score=round(best,1),log=log,cpu=round(cpu()-t,1))
def lib():
    out=[]
    for i in range(L.nform_()): m=ct.create_string_buffer(MSZ); L.get_(i,m); out.append(bytes(m.raw).hex())
    return out
def done(cs): return [z for z in range(len(cs)) if L.done_(z)]
def cascade(cs,arm,total,sec,seed=1,grow=True,acc=36.,learn=1,mend=4.,judge=None,verbose=False,miss=5,**k):
    L.clear_(); L.grow_(int(grow)); [L.add_(len(c["x"]),flat(c["x"],c["y"])) for c in cs]; L.set_(3,16,0,acc); L.costs_(0); t0=cpu(); R=[]; i=0; dm=(ct.c_int*2)(); op=L.again_(learn,0.,dm)
    bad=0
    while cpu()-t0<total-1 and bad<miss:
        r=rnd(arm,min(sec,total-(cpu()-t0)),seed*1000+i,acc=acc,**k); i+=1; r["ok"]=r["score"]>acc; bad=0 if r["ok"] else bad+1; r["open"]=op
        if r["ok"]: t=cpu(); L.accept_(); op=L.again_(learn,mend if arm!="soft" else 0.,dm); r.update(dropped=dm[0],mended=dm[1],again=round(cpu()-t,1))
        d=done(cs); nd=["".join(map(str,cs[z]["need"])) for z in d]; r.update(t=round(cpu()-t0,1),lib=L.nform_(),done={n:nd.count(n) for n in sorted(set(nd))})
        if judge: r["says"]=judge()
        R.append(r)
        if verbose: print("  ",r,flush=True)
        if not op: break
    return R
def strict(M,seed,n=48,q=3):
    """operation k never stands without operation k-1 (in the same problem)"""
    r=random.Random(seed); cs=[case(r,M,[k-1,k] if k else [0],q) for k in range(len(M)) for _ in range(n)]; r.shuffle(cs); return cs
def judge(M): return lambda:[sayable(m) for m in M]
def mixed(M,seed,n=192,q=3,sizes=(.2,.55,.25)):
    """nothing is arranged: each problem draws one, two or three of the hidden operations by chance, some oftener than others. nobody plans which can be found first"""
    r=random.Random(seed); w=[len(M)-i for i in range(len(M))]; cs=[]
    for _ in range(n):
        k=r.choices((1,2,3),sizes)[0]; nd=[]
        while len(nd)<k:
            z=r.choices(range(len(M)),w)[0]
            if z not in nd: nd.append(z)
        cs.append(case(r,M,nd,q))
    return cs
