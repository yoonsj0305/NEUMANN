"""States of the search: a problem with some known steps taken off. Exact, from the frozen engine. Nothing here knows the hidden program except true_states."""
from hole import *
class Bench:
    def __init__(s,W_):
        s.W=W_; s.X=questions(W_.seed); places(s.X[85:]); L.clearlaws(); L.clearrules(); L.setplaces(P(Sp.PL_)); s.nshelf=L.shelf(100000,8); L.reset(); operands(); s.mark=L.nvals()
    def root(s,n): s.n=n; L.reset(); s.E=evidence(s.W,n); s.row0=I32([vid(s.W.ask(n,x)) for x in s.X]); s.r=L.root(P(s.row0),n); return s.r
    def said(s):
        """is there already a program of the human language that answers everything this problem ever answered?"""
        o=np.empty(64,np.int32)
        return any(all(y is None or G.safe(q,x,[])==y for x,y in s.E) for h in o[:L.onshelf(P(s.row0),P(o),64)] for q in [shelf_prog(h)])
    def children(s,st):
        out=[]
        for k in STEPS_:
            c=L.peel(st,k,MIN)
            if c>=0:
                if L.hash(c)==L.hash(st): L.drop(c)
                else: out.append((k,c))
        L.slim(st); return out
    def row(s,st): r=np.empty(WW,np.int32); L.single(st,P(r)); return r
    def table(s,row): return [(s.X[u],val(int(row[u]))) for u in np.nonzero(row>=0)[0]]
    def wrap(s,st): a=steps_of(st); return lambda m:through(a,m)
STEPS_=[k for k in range(NSX) if (k%NU<13 if k<2*NU else (k-2*NU)%NG<48)]
def true_states(B,root,flat,M):
    """hashes of the states on the right way, by depth; or why there is none"""
    out,below,h=true_path(flat,M); IN=[]; p=below
    while p!="x":
        if len(p)!=2: return None,"the inside is no chain"
        IN.append(p[0]); p=p[1]
    IN=IN[::-1]; OUT=[]
    for o in out:
        if isinstance(o,str): OUT.append(UN.index(o)); continue
        r=[G.safe(o[2],x,[]) for x in B.X]; g=next((k for k,q in enumerate(OPND[:48]) if [G.safe(q,x,[]) for x in B.X]==r),None)
        if g is None: return None,"an operand out of reach"
        OUT.append(2*NU+2*NG*BI.index(o[0])+NG*o[1]+g)
    D=len(OUT)+len(IN)
    if D>7: return None,"too deep"
    if D==0: return [{L.hash(root)}],root
    at={0:{L.hash(root)}}; end=None; pre=root; chain_=[root]
    for k in OUT:
        pre=L.peel(pre,k,MIN)
        if pre<0: return None,"too little left"
        chain_.append(pre)
    for i,st in enumerate(chain_):
        at.setdefault(i,set()).add(L.hash(st)); c=st
        for j,o in enumerate(IN):
            c=L.peel(c,NU+UN.index(o),MIN)
            if c<0:
                if i==len(chain_)-1: return None,"too little left"
                break
            at.setdefault(i+j+1,set()).add(L.hash(c))
        if i==len(chain_)-1: end=c
    return [at[d] for d in range(D+1)],end
if __name__=="__main__":
    ex=Exact()
    for w in sys.argv[1:]:
        W_,M,Z=open_world(w); B=Bench(W_)
        for z in Z:
            if len(z["calls"])!=1: continue
            r=B.root(z["n"]); said=B.said(); t,e=true_states(B,r,z["flat"],M); a=dict(w=w,n=z["n"],around=len(names(z["flat"]))-1,said=said)
            if t is None: a["why"]=e
            else:
                T=B.table(B.row(e)); ok,c=form(T,B.wrap(e),B.E,ex); a.update(depth=len(t)-1,known=len(T),said_table=c,ok=len(ok),one=bool(ok) and one_answer(ok,B.wrap(e)),itself=bool(ok) and same_far(ok[0],M[z["calls"][0]]))
                t0=time.process_time(); ch=B.children(r); a.update(children=len(ch),ms=round(1000*(time.process_time()-t0),1))
            print(a,flush=True)
