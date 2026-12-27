"""One common state, and the two ways of using the same parts.

An explanation carries: the program, its share (which shown examples it answers for), the condition under which it holds, its bits, the examples that speak for it, the ones that speak against it.
An open question carries: inputs, wanted outputs, the share it stands for, and how an answer to it completes the explanation it came from (that link is checked by running, never assumed).

complete: a part gets the original question and hands back a finished answer or nothing.
shared:   what a part leaves open is an open question for every part."""
import math,itertools; from parts import *
FULL=16; PAIR=3.0                                                                                  # PAIR: bits by which one whole explanation must beat another that predicts otherwise
bitsof=lambda m:[e for e in range(64) if m>>e&1]
class Ledger:
    def __init__(s,X,Y,allow):
        s.X,s.Y,s.end=X,Y,allow; s.n=len(Y); s.all=(1<<s.n)-1; s.whole=[]; s.log=dict(opened=0,closed=0,withdrawn=0,against=0,conflict=0); s.keep=[]; s.free=0.; s.why={}
    def left(s): return s.end-cpu()
    # ---- whole explanations: checked on everything shown, compared with the others, withdrawn when a cheaper one says otherwise
    def offer(s,node,bits,how):
        o=runs(node,s.X); against=[e for e in range(s.n) if o[e]!=s.Y[e]]
        if against: s.log["against"]+=1; return False                                               # a counterexample among the shown ones: the explanation is withdrawn
        if any(z is None for z in o[s.n:]): return False
        s.whole.append((bits,node,tuple(o[s.n:]),how)); s.log["closed"]+=1; return True
    def verdict(s):
        """the cheapest whole explanation; silent if another nearly as cheap predicts something else on new inputs"""
        if not s.whole: return None
        s.whole.sort(key=lambda w:w[0]); b,node,p,how=s.whole[0]; other=[w for w in s.whole[1:] if w[2]!=p]; s.log["withdrawn"]+=len(other)
        if other and other[0][0]<b+PAIR: s.log["conflict"]+=1; return dict(node=None,why="two explanations disagree",how=how,bits=b,law=say(node),law2=say(other[0][1]))
        return dict(node=node,how=how,bits=b,law=say(node))
def surprise(hit,tried): return [-math.log2((h+1)/(tried+2)) for h in hit]                         # how rarely a small law gives this very output
def cond(led,X,yes,no,tl):
    """a rule on whole examples: true on `yes`, false on `no`. The rest is not asked. The table engine finds it and applies its own rule of evidence."""
    q=yes+no
    if not yes or not no: return None
    for t in((tl,8*tl) if tl>=.3 else (tl,)):
        r,st,b=table([X[e] for e in q]+list(X[led.n:]),[(1,)]*len(yes)+[(0,)]*len(no),max(.05,min(t,led.left())),yes=True)
        if r is not None: return r,b
        if st: led.why["condition: the shown examples do not fix it"]=led.why.get("condition: the shown examples do not fix it",0)+1; return None
    led.why["condition: none found"]=led.why.get("condition: none found",0)+1; return None
def partial(X,Y,tl,extra):
    """small laws and the examples each answers for. A law stays only if what it explains is worth more than naming it."""
    node,ps,(hit,tried)=old(X,Y,tl,extra=extra,maxp=400); S=surprise(hit,tried); out=[]
    for p,m,rank in ps:
        gain=sum(S[e] for e in bitsof(m))-math.log2(rank+1)
        if gain>4: out.append((gain,p,m,math.log2(rank+1)))
    return node,sorted(out,key=lambda z:-z[0]),S
# ---- the parts, each complete in itself
def split_alone(led,P,until):
    """two small laws that between them answer for everything, and the rule that says when each holds"""
    c=[]
    for (g1,p1,m1,b1),(g2,p2,m2,b2) in itertools.combinations(P[:120],2):
        if m1|m2==led.all and m1!=led.all and m2!=led.all: c.append((b1+b2,p1,m1,p2,m2))
    for b,p1,m1,p2,m2 in sorted(c)[:40]:
        if cpu()>until: return
        r=cond(led,led.X,bitsof(m1&~m2),bitsof(m2&~m1),.25)
        if r: led.offer(join("I",p1,p2,r[0],bits=b+r[1]),b+r[1],"split: two small laws")
def complete(led,extra,rule,base_t):
    """every part on the original question, finished answers only; what is left of the time goes to the strongest part"""
    a=led.left(); node,P,S=partial(led.X,led.Y,min(1.,a/6),extra)
    if node is not None: led.offer(node,L.bits(node),"old: list composition")
    if not led.whole:
        f,_,_=old(led.X,led.Y,min(1.,a/6),fold=True,extra=extra)
        if f is not None: led.offer(f,L.bits(f),"old: self-reference")
    if not led.whole: split_alone(led,rule(led,P),cpu()+a/4)
    if not led.whole and led.left()>.2:                                                            # the time already spent on this question by the table engine counts as done
        t=cpu(); r,st,b=table(led.X,led.Y,base_t+led.left()); led.free=min(base_t,cpu()-t)
        if r is not None: led.offer(r,b,"table: longer")
def answer_open(led,X,Y,tl,extra,deep=True):
    """an open question goes to every part. -> (node, bits, which part)"""
    r,st,b=table(X,Y,min(tl,led.left()))
    if r is not None: return r,b,"table"
    if led.left()>.1:
        node,_,_=old(X,Y,min(tl,led.left()),extra=extra)
        if node is not None: return node,L.bits(node),"old"
    return None
INV={"rev":lambda y:y[::-1],"rotl":lambda y:y[-1:]+y[:-1],"rotr":lambda y:y[1:]+y[:1],"dup":lambda y:y[::2] if len(y)%2==0 and y[::2]==y[1::2] else None}
def shared(led,extra,rule,base_t,memory):
    a=led.left(); stop=cpu()+a*.7; node,P,S=partial(led.X,led.Y,min(1.,a/6),extra); X,Y,n=led.X,led.Y,led.n
    if node is not None: led.offer(node,L.bits(node),"old: list composition"); return
    Q=[]                                                                                            # open questions: (order, inputs, wanted, how to complete, what it is)
    # 1. shares: a small law answers for some examples, the others stay open
    for g,p,m,b in rule(led,P)[:40]:
        rest=[e for e in range(n) if not m>>e&1]
        def done(r,rb,who,p=p,m=m,b=b,rest=rest):
            o=runs(r,X); no=[e for e in range(n) if o[e]!=Y[e]]; yes=[e for e in range(n) if not m>>e&1]   # each explanation's share, read off by running it
            c=cond(led,X,no,yes,.3)
            if not c: led.keep+=[p,r]                                                               # both parts are good laws; only the rule between them is missing
            return c and led.offer(join("I",p,r,c[0],bits=b+rb+c[1]),b+rb+c[1],f"share: small law, then {who}")
        if len(rest)>=3: Q.append((-g,[X[e] for e in rest]+list(X[n:]),[Y[e] for e in rest],done,"share"))
    # 2. an outer step taken off, 3. an inner step already made (a kept law first), 4. a beginning or an end already explained
    for o,f in INV.items():
        Z=[f(y) for y in Y]
        if None not in Z and Z!=list(Y): Q.append((-1.,X,Z,lambda r,rb,who,o=o:led.offer(join("O",r,o=OPS.index(o),bits=rb+3.6),rb+3.6,f"outer step, then {who}"),"outer"))
    for k in memory:
        W=runs(k,X)
        if None in W: continue
        if W!=list(X) and any(len(w)>1 for w in W):
            _,q,(hit,tried)=old(W,Y,.004,extra=(),maxp=1); s=sum(1 for h in hit if h)
            Q.append((-sum(S[e] for e,h in enumerate(hit) if h)/2-1e-3*s,W,list(Y),lambda r,rb,who,k=k:led.offer(join("A",r,k,bits=rb+7),rb+7,f"kept law first, then {who}"),"kept law inside"))
        if all(w and y[:len(w)]==w for w,y in zip(W,Y)): Q.append((-20.,X,[y[len(w):] for w,y in zip(W,Y)],lambda r,rb,who,k=k:led.offer(join("C",k,r,bits=rb+7),rb+7,f"kept law begins, then {who}"),"beginning"))
        elif all(w and y[len(y)-len(w):]==w for w,y in zip(W,Y)): Q.append((-20.,X,[y[:len(y)-len(w)] for w,y in zip(W,Y)],lambda r,rb,who,k=k:led.offer(join("C",r,k,bits=rb+7),rb+7,f"{who}, then a kept law ends"),"end"))
        if cpu()>stop: break
    Q.sort(key=lambda q:q[0]); led.log["opened"]=len(Q); led.kinds={}
    for tl in(.12,.5,1.5):
        for q in Q:
            if cpu()>stop or led.whole: break
            z=answer_open(led,q[1],q[2],tl,extra)
            if z: led.kinds[q[4]]=led.kinds.get(q[4],0)+1; q[3](*z)
        if led.whole:                                                                               # a little longer, to see whether anything contradicts it
            t=cpu()+min(1.,a*.1)
            for q in Q:
                if cpu()>t: break
                z=answer_open(led,q[1],q[2],.12,extra)
                if z: q[3](*z)
            return
    # nothing came of it: back to the proven way with everything that is left
    f,_,_=old(led.X,led.Y,min(1.,led.left()/3),fold=True,extra=extra)
    if f is not None: led.offer(f,L.bits(f),"old: self-reference"); return
    split_alone(led,rule(led,P),cpu()+led.left()/4)
    if not led.whole and led.left()>.2:
        t=cpu(); r,st,b=table(led.X,led.Y,base_t+led.left()); led.free=min(base_t,cpu()-t)
        if r is not None: led.offer(r,b,"table: longer")
plain=lambda led,P:P
