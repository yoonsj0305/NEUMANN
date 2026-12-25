"""loop2.py, unchanged, loaded from its own text with counters put in. Six lines are added, none is altered; every place must be found exactly once.
W: 0 forward and pool values, 1 requirement look-ups in the inverse tables, 2 entries of inverse tables built, 3 meetings examined, 4 look-ups for a meeting, 5 checks of a found answer, 6 knowledge keeping"""
import os,types
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."); src=open(S+"/loop2.py").read(); W=[0]*7
def put(after,line):
    global src
    assert src.count(after)==1,(src.count(after),after); src=src.replace(after,after+line)
put('        for u in DOM["universe"]:\n','            W[2] += 1\n')
put("                    for v in S:\n","                        W[1] += 1\n")
put("            cands = reqs[i].get(vals[a])\n","            W[4] += 1\n")
put("            for chain, sets in cands:\n","                W[3] += 1\n")
put('        for x, y in task[part]:\n','            W[5] += 1\n')
G=types.ModuleType("loop2_counted"); G.__file__=S+"/loop2.py"; G.W=W; exec(compile(src,"loop2 with counters","exec"),G.__dict__)
