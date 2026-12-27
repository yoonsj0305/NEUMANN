"""Why the 84 were not solved, measured without any new engine. python3 cause.py > cause.txt (uses defs.py; more_time.*.jsonl if finished)
A  can the present forms hold it?  F: y(h:t)=R(h,y(t)) is impossible for every R if two inputs share h and the answer for t but differ in the answer for h:t.
   All lists used are at least as long as the shortest example and no value is above the largest one seen.
   Tested on the input itself and on its reversal and rotations (one-to-one rearrangements, where every shorter list is itself an input).
   D: a term of at most 6 operations can treat at most 6 places by their value. If more than 6 places each change the answer by themselves
   (order and distinctness of the elements kept, copying aside), no such term exists.
B  is it determined?  every one-edit neighbour of the true table that is not longer and fits the 16 shown examples; does any miss a judged one?
C  how long is it?  operations of the whole table, and of its longest single column or piece"""
import random,copy,ast,json,glob,itertools,collections
from defs import *
SMALL=dict(c074=1)
def val(i,x):
    try: return ALL[i].run(x)
    except Exception: return None
def inputs(i,r,n,seen):
    base=[e for x,_ in seen for e in x]; L=[]; lo=max(1,min(len(x) for x,_ in seen)); big=max(base)
    for _ in range(n):
        k=r.randint(lo,max(6,lo+2)); m=r.random(); L.append(tuple(r.choice(base) if m<.5 else r.randint(0,9) if m<.85 else r.randint(0,big) for _ in range(k)))
    return L
ROT=dict(none=lambda x:x,rev=lambda x:x[::-1],rotl=lambda x:x[1:]+x[:1],rotr=lambda x:x[-1:]+x[:-1])
def fold_witness(i,E,name,r):
    """y as a function g of the rearranged input: g(q(x))=f(x), so g(z)=f(q^-1(z)); look for h, t1, t2 with g(t1)=g(t2) and g(h:t1)!=g(h:t2)"""
    inv=dict(none='none',rev='rev',rotl='rotr',rotr='rotl')[name]; g=lambda z:val(i,ROT[inv](z)); by=collections.defaultdict(list)
    for z in inputs(i,r,2500,E):
        v=g(z)
        if v is not None: by[v].append(z)
    hs=[x[0] for x,_ in E if x]+list(range(10))
    for v,L in by.items():
        L=list(dict.fromkeys(L))
        for _ in range(min(400,20*len(L))):
            if len(L)<2: break
            a,b=r.sample(L,2); h=r.choice(hs); p,q=g((h,)+a),g((h,)+b)
            if p is not None and q is not None and p!=q: return (h,a,b,v,p,q)
def places(i,r):
    best=0
    for _ in range(12):
        n=14; x=r.sample(range(1,99),n)
        if r.random()<.6: x[0]=r.randint(2,6); x=list(dict.fromkeys(x)); 
        n=len(x); f=val(i,tuple(x))
        if f is None: continue
        c=0; s=sorted(x)
        for j in range(n):
            k=s.index(x[j]); lo=s[k-1]+1 if k else 0; hi=s[k+1]-1 if k+1<n else 99
            for w in range(lo,hi+1):
                if w==x[j]: continue
                z=list(x); z[j]=w; g=val(i,tuple(z))
                if g is not None and g!=tuple(w if e==x[j] else e for e in f): c+=1; break
        best=max(best,c)
    return best
BIN=[ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod]
def spots(p):
    for a,(n,e) in enumerate(p.cols): yield ('c',a),e
    for a,(w,rp,k,v) in enumerate(p.pieces): yield ('k',a),k; yield ('v',a),v
def edits(e,names):
    """all trees one edit away"""
    out=[]
    def go(node,put):
        if isinstance(node,ast.Constant):
            for c in range(0,13):
                if c!=node.value: put(ast.Constant(c))
            for m in names: put(ast.Name(m,ast.Load()))
        elif isinstance(node,ast.Name):
            for m in names:
                if m!=node.id: put(ast.Name(m,ast.Load()))
            for c in range(0,10): put(ast.Constant(c))
        elif isinstance(node,ast.BinOp):
            put(node.left); put(node.right)
            for o in BIN:
                if not isinstance(node.op,o): put(ast.BinOp(node.left,o(),node.right))
            for f in('min','max'): put(ast.Call(ast.Name(f,ast.Load()),[node.left,node.right],[]))
            go(node.left,lambda s:put(ast.BinOp(s,node.op,node.right))); go(node.right,lambda s:put(ast.BinOp(node.left,node.op,s)))
        elif isinstance(node,ast.Call):
            f=node.func.id
            for a in node.args: 
                if f!='T': put(a)
            if f=='eq':
                put(ast.Call(ast.Name('no',ast.Load()),[ast.BinOp(node.args[0],ast.Sub(),node.args[1])],[])); put(ast.Call(ast.Name('no',ast.Load()),[ast.BinOp(node.args[1],ast.Sub(),node.args[0])],[]))
            if f in('min','max'): put(ast.Call(ast.Name('max' if f=='min' else 'min',ast.Load()),node.args,[]))
            for q,a in enumerate(node.args): go(a,lambda s,q=q:put(ast.Call(node.func,[s if z==q else b for z,b in enumerate(node.args)],[])))
    go(e,out.append); return out
def total(p): return sum(ops(e) for _,e in spots(p))
def neighbours(i,p):
    colnames=[n for n,_ in p.cols]
    for (kind,a),e in spots(p):
        have=['x']+(colnames[:a] if kind=='c' else colnames)
        names=['x','x_F','x_L','x_D']+[z for c in have[1:] for z in (c,c+'_F',c+'_L')]+(['u'] if kind=='c' else [])+(['t'] if kind=='v' else [])
        if kind!='c' and p.pieces[a][0]=='z': names=[m for m in names if m[-2:] in('_F','_L')]+(['t'] if kind=='v' else [])
        for m in edits(e,names):
            q=Prog(p.src,list(p.cols),list(p.pieces))
            if kind=='c': q.cols[a]=(p.cols[a][0],m)
            else: w,rp,k,v=p.pieces[a]; q.pieces[a]=(w,rp,m,v) if kind=='k' else (w,rp,k,m)
            if total(q)<=total(p): yield (kind,a,ast.unparse(e),ast.unparse(m)),q
    if len(p.pieces)>1:
        for a in range(len(p.pieces)): q=Prog(p.src,list(p.cols),[z for b,z in enumerate(p.pieces) if b!=a]); yield ('drop',a,'',''),q
def info(i,p):
    E=ex(i); n=fit=0; bad=[]
    for lab,q in neighbours(i,p):
        n+=1; ok=True
        for x,y in E[:16]:
            try: ok=q.run(x)==y
            except Exception: ok=False
            if not ok: break
        if not ok: continue
        fit+=1; miss=0
        for x,y in E[16:]:
            try: miss+=q.run(x)!=y
            except Exception: miss+=1
        if miss: bad.append((total(q),miss,lab))
    return n,fit,sorted(bad,key=lambda b:b[:2])
if __name__=='__main__':
    r=random.Random(20261224); MT={}
    for f in glob.glob('more_time.*.jsonl'):
        for l in open(f): d=json.loads(l); MT[d['id']]=d
    R={}
    for i,p in ALL.items():
        E=ex(i); W={q:fold_witness(i,E,q,r) for q in ROT}; pl=places(i,r); n,fit,bad=info(i,p); o=total(p); seg=[ops(e) for _,e in spots(p)]
        R[i]=dict(F={q:w is not None for q,w in W.items()},witness=W['none'],places=pl,neigh=n,fit=fit,bad=len(bad),bad0=bad[:1],ops=o,longest=max(seg),cols=len(p.cols),need=[c for c,_ in p.cols],T='T(' in ' '.join(ast.unparse(e) for _,e in spots(p)),at='at(' in ' '.join(ast.unparse(e) for _,e in spots(p)))
        print(i,'F impossible:',''.join('y' if w else '-' for w in W.values()),'places',pl,'| ops',o,'longest',max(seg),'cols',len(p.cols),'| neighbours',n,'fit',fit,'wrong later',len(bad),bad[:1],flush=True)
    json.dump(R,open('cause.json','w'))
