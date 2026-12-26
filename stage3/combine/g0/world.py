"""G0, evaluator side: the integer world of LOOP-2 (loop2.make_world) with the two changes of COMBINE_CONTRACT section 4 and nothing else:
 (1) every hidden principle has 12 posed callers instead of 3 (first 8 made: learning, last 4: evaluation)   (2) a layer-4 principle calls a layer-2 principle, not a posed law.
Copied line by line from loop2.make_world; only `plan`, the mode "prev2" and the split are new."""
import os,sys,random
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../.."); sys.path.insert(0,S); import loop2 as G
def make_world(seed):
    G.set_domain("int"); r=random.Random(f"{seed}:g0:int"); probe=[G.DOM["inp"]["probe"](r) for _ in range(40)]; fin=[G.DOM["inp"]["final"](r) for _ in range(10)]; hid=[]; concepts=[]
    def rand_prog(sz,must):
        def gen(n,need):
            if n==0: return "x"
            if need is not None and (n==1 or r.random()<0.5): return ("I",need,gen(n-1,None))
            if r.random()<0.2 and n>=2:
                k=r.randint(0,n-2); op=r.choice(list(G.BINARY)); left=need if (need is not None and k>0 and r.random()<0.5) else None
                return (op,gen(k,left),gen(n-1-k,None if left is not None else need))
            return (r.choice(list(G.UNARY)),gen(n-1,need))
        return gen(sz,must)
    seen=set()
    def accept(p):
        outs=[]
        for x in probe+fin:
            v=G.safe(p,x,hid)
            if v is None or G.DOM["bad_out"](v): return False
            outs.append(v)
        outs=tuple(outs[:len(probe)])
        if outs in seen or all(o==x for o,x in zip(outs,probe)) or len(set(outs))<20: return False
        seen.add(outs); return True
    plan=[(1,True,5,(3,4),None),(2,False,2,(4,4),"prev"),(3,True,24,(4,4),"fan"),(4,False,2,(4,4),"prev2"),(5,True,24,(4,4),"fan")]
    for lv,posed,n,(lo,hi),mode in plan:
        prev=[i for i,(l,_,_) in enumerate(concepts) if l==(2 if mode=="prev2" else lv-1)]; got=tries=0
        while got<n and tries<20000:
            tries+=1; must=None
            if mode in("prev","prev2"): must=r.choice(prev)
            elif mode=="fan": must=prev[got%len(prev)]
            p=rand_prog(r.randint(lo,hi),must)
            if must is not None:
                a=set(); G.refs(p,a)
                if must not in a: continue
            if p=="x" or not accept(p): continue
            concepts.append((lv,posed,p)); hid.append(p); got+=1
        if got<n: raise RuntimeError(f"level {lv}: {got}/{n}")
    call={h:[i for i,(l,q,p) in enumerate(concepts) if q and l==concepts[h][0]+1 and h in refs(p)] for h,(l,q,_) in enumerate(concepts) if not q}
    learn=[i for i,(l,_,_) in enumerate(concepts) if l==1]; ev=[]
    for lv in(3,5):
        for q in(0,1): t=[i for i,(l,_,_) in enumerate(concepts) if l==lv][q::2]; learn+=t[:8]; ev+=t[8:]
    return concepts,hid,sorted(learn),sorted(ev),call
def refs(p): a=set(); G.refs(p,a); return a
def world(base,k):
    """world k of a base string; a seed that cannot be filled is replaced by the next letter (written in the record)"""
    for z in "abcdefgh":
        try: return f"{base}:{k}{z}",make_world(f"{base}:{k}{z}")
        except RuntimeError: pass
    raise SystemExit("no world")
