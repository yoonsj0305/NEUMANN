"""What the system finds out about its own operations. A statement is `a after b is the same as c` (or nothing at all, or another pair).
Every statement carries what it rests on: proven (proof.py, only for operations whose inside is known), or seen to hold on so many lists up to such a length. A statement that is only seen puts a step off, it never removes it. One list that contradicts it withdraws it for good, and the list is kept."""
import random,itertools,time; from rule import *
from space import OP
from proof import same
class Axioms:
    def __init__(s,prove=True,shuffle=False):
        s.shuffle=shuffle; s.tp=0.
        r=random.Random("axioms"); s.r=random.Random("fresh"); s.E=[t for n in range(5) for t in itertools.product(range(4),repeat=n)]+[tuple(r.randrange(4) for _ in range(r.randint(5,20))) for _ in range(150)]; s.ids=I32([vid(x) for x in s.E]); s.all={}; s.dropped=[]; s.der={}; s.prove=prove; s.cpu=0.; s.pc={}
    def row(s,o,ids): return run_ids((OP(o),"x"),ids)
    def find(s,ops,size):
        """all statements about pairs, and which operations follow from others"""
        t0=time.process_time(); n=len(s.E); Y={o:s.row(o,s.ids) for o in ops}; D={s.ids.tobytes():(-2,)}; new={}; pair={}
        for o in ops: D.setdefault(Y[o].tobytes(),(o,))
        for a in ops:
            for b in ops:
                z=s.row(a,Y[b]); pair[a,b]=z
                if (z<0).sum()>n//20: continue
                k=z.tobytes()
                if k in D:
                    if D[k]!=(a,b): new[a,b]=D[k]
                else: D[k]=(a,b)
        for k,v in new.items():
            if k in s.all and s.all[k]["is"]==v: continue
            if any(z["pair"]==k and z["is"]==v for z in s.dropped): continue
            s.all[k]=dict(pair=k,**{"is":v},status="seen",lists=n,longest=20)
            if s.prove and s.tp<2. and all(o>=13 or o==-2 for o in k+v):
                t1=time.process_time(); s.all[k]["status"]="proven" if same([MADE[OP(o)] for o in k],[MADE[OP(o)] for o in v if o!=-2]) else "seen"; s.tp+=time.process_time()-t1
        for k in [k for k in s.all if k not in new and k[0] in ops and k[1] in ops]: del s.all[k]          # said through something else now
        s.follow(ops,size,Y,pair); s.recheck(); s.cpu+=time.process_time()-t0
    def follow(s,ops,size,Y,pair):
        """keep the smallest operations; one that two or three of the kept ones make together follows from them"""
        s.der={}; keep=list(ops); by={Y[o].tobytes():o for o in ops}
        made={}
        for (a,b),z in pair.items():
            o=by.get(z.tobytes())
            if o is not None and a!=o and b!=o: made.setdefault(o,[]).append((a,b))
        for (b,c),z in pair.items():
            if len(set((b,c)))<1: continue
            for a in ops:
                o=by.get(s.row(a,z).tobytes()) if (b,c) not in s.all else None
                if o is not None and o not in (a,b,c): made.setdefault(o,[]).append((a,b,c))
        for o in sorted(made,key=lambda o:(-size(o),-o)):
            w=[z for z in made[o] if all(q in keep for q in z)]
            if w: keep.remove(o); s.der[o]=min(w,key=lambda z:(len(z),sum(size(q) for q in z)))
    def recheck(s,k=120):
        """every statement in use is put to lists it has never seen"""
        X=[tuple(s.r.choice(c) for _ in range(s.r.randint(3,40))) for _ in range(k) for c in [s.r.sample(range(4),s.r.randint(1,4))]]; ids=I32([vid(x) for x in X]); f=lambda p:ids if p==(-2,) else s.chain(p,ids)
        for key,z in list(s.all.items()):
            a,b=f(key),f(z["is"]); q=(a>=0)&(b>=0)
            if (a[q]!=b[q]).any(): u=int(np.nonzero(q&(a!=b))[0][0]); z["against"]=X[u]; s.dropped.append(z); del s.all[key]
            else: z["lists"]+=int(q.sum()); z["longest"]=max(z["longest"],max([len(x) for x,g in zip(X,q) if g],default=0))
        for o,w in list(s.der.items()):
            a,b=s.row(o,ids),s.chain(w,ids); q=(a>=0)&(b>=0)
            if (a[q]!=b[q]).any(): del s.der[o]
    def chain(s,p,ids):
        for o in reversed(p): ids=s.row(o,ids)
        return ids
    def tell(s,follow=True):
        """hand the statements to the exact part"""
        e=np.zeros((NU,NU),np.int32); t=np.zeros((NU,NU),np.uint8); d=np.zeros(NU,np.uint8)
        if s.shuffle:                                                                               # a control: as many steps put off, but for no reason
            ops=sorted({o for k in s.all for o in k}); r=random.Random(len(s.all)); free=[(a,b) for a in ops for b in ops if (a,b) not in s.all]; r.shuffle(free)
            for a,b in free[:len(s.all)]: e[a,b]=-2; t[a,b]=2
            for o in r.sample(ops,min(len(ops),len(s.der))) if follow else (): d[o]=2
        for (a,b),z in () if s.shuffle else s.all.items(): v=z["is"]; e[a,b]=v[0] if len(v)==1 else NU+v[0]*NU+v[1]; t[a,b]=1 if z["status"]=="proven" else 2
        if follow and not s.shuffle:
            for o in s.der: d[o]=2
        L.equations(P(e),t.ctypes.data_as(ct.c_void_p),d.ctypes.data_as(ct.c_void_p))
    def show(s): nm=lambda p:"nothing" if p==(-2,) else "∘".join(OP(o) for o in p); return dict(statements=[dict(left=nm(k),right=nm(z["is"]),status=z["status"],lists=z["lists"],longest=z["longest"]) for k,z in s.all.items()],withdrawn=[dict(left=nm(z["pair"]),right=nm(z["is"]),after=z["lists"],against=z["against"]) for z in s.dropped],follows={OP(o):nm(w) for o,w in s.der.items()},cpu=round(s.cpu,2),proof_cpu=round(s.tp,2))
