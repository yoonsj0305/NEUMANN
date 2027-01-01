"""Measure update cost and end-to-end solve time with more distractor signatures."""
from growth_010 import *
import types,statistics,importlib.util
from circuits import Circuits
spec=importlib.util.spec_from_file_location('prior',sys.argv[1])
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
items=[table(k,True) for k in range(96)]
test=[table(k) for k in range(175000,175384)]
for size in (0,256,2048):
    for cls in (old.Circuits,Circuits):
        n=Neumann('',0)
        n.circuits=cls(n.store,False)
        for i in range(size):
            key='4:'+','.join(str(j) for j in range(15) if i>>j&1)
            n.circuits.roles[key]={'1,2':dict(count=2,sources=['u','v'],origin='u'),'active':['1,2']}
        n.circuits.unpack()
        n.circuits.rest()
        H=evaluate(n,items,'nonet',False,True)
        R=evaluate(n,test,'nonet',False)
        print(size,cls.__module__,sum(r['off']<.03 for r in R),sum(r['cpu'] for r in H),sum(r['cpu'] for r in R),len(json.dumps(n.store.facts)),flush=True)
        if cls==old.Circuits: ref=H+R
        else:
            for a,b in zip(ref,H+R):
                assert a['e']==b['e'] and a['r']==b['r']
