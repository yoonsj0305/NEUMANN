"""loop2.py, unchanged, loaded from its own text with counting lines added (none altered). Every place must be found exactly once inside the named function.
M: 0 nodes of programs executed, 1 operations on elements of values (thrown-away values included), 2 meetings examined, 3 elements put into requirement sets, 4 table look-ups.  PRICE in nanoseconds, from prices.txt, fixed in the contract."""
import os,types
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."); M=[0]*5; PRICE=(80,100,200,10,20); LAW={}
def calls(p,inv):
    """how many nodes the shared executor visits for one input (programs have no branches)"""
    if p=="x": return 1
    if p[0]=="I":
        k=p[1]
        if k not in LAW: LAW[k]=calls(inv[k],inv)
        return 1+LAW[k]+calls(p[2],inv)
    return 1+sum(calls(c,inv) for c in p[1:])
def meter(op,n,inv,direct):
    """operation op applied to n elements; direct: the law's body is run without the two wrapping nodes"""
    if isinstance(op,tuple): M[0]+=n*(calls((op[0],op[1],"x"),inv)-(2 if direct else 0))
    M[1]+=n
src=open(S+"/loop2.py").read()
def put(func,anchor,line,before=False,nth=0,of=1):
    global src
    a=src.index(func); b=src.find("\ndef ",a+5); b=len(src) if b<0 else b; e=src.find("\nclass ",a+5); b=min(b,e) if e>0 else b; seg=src[a:b]; assert seg.count(anchor)==of,(func,anchor,seg.count(anchor))
    i=-1
    for _ in range(nth+1): i=seg.index(anchor,i+1)
    j=i if before else i+len(anchor); src=src[:a]+seg[:j]+line+seg[j:]+src[b:]
put("def behaviour(","def behaviour(prog, inv, probes):\n","    M[0] += len(probes)*calls(prog, inv)\n")
put("def verify(","def verify(prog, task, inv):\n","    c_ = calls(prog, inv)\n"); put("def verify(","        for x, y in task[part]:\n","            M[0] += c_\n")
put("    def table(self","        pre = {}\n",'        meter(op, len(DOM["universe"]), inv, False)\n')
put("def backward_chains(","                    acc = set()\n","                    M[4] += len(S)\n"); put("def backward_chains(","                        acc.update(p)\n","                        M[3] += len(p)\n")
put("def solve(","                return None\n","                meter(op, len(out)+1, inv, True)\n",True,0,2); put("def solve(","            if b is None or big(b):\n","                meter(op, len(out)+1, inv, True)\n"); put("def solve(","        return tuple(out)\n","        meter(op, len(out), inv, True)\n",True)
put("def solve(","                        if any(big(t) for t in nv):\n","                        M[1] += len(nv)\n",True)
put("def bidir_stage(","            if b is None or big(b):\n","                meter(op, len(out)+1, inv, False)\n"); put("def bidir_stage(","        return tuple(out)\n","        meter(op, len(out), inv, False)\n",True)
put("def bidir_stage(","                        if any(big(t) for t in nv):\n","                        M[1] += len(nv)\n",True)
put("def bidir_stage(","            for v0 in sets[0]:\n","            M[4] += len(sets[0])\n",True); put("def bidir_stage(","    def check(prog, vals):\n","        M[4] += len(U)\n"); put("def bidir_stage(","            for chain, sets in cands:\n","            M[2] += len(cands)\n",True)
G=types.ModuleType("loop2_counted"); G.__file__=S+"/loop2.py"; G.__dict__.update(M=M,calls=calls,meter=meter); exec(compile(src,"loop2 with counters","exec"),G.__dict__)
work=lambda m:sum(a*b for a,b in zip(m,PRICE))/1e9
