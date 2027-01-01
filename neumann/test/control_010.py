"""Keep trained network but remove all episodic and structural memories."""
from growth_010 import *
from pysindy import STLSQ
for key in ('flow16','ode'):
    if key=='ode':
        train=list(map(ode,others.load('life')))
        test=list(map(ode,others.load('sealed')))
    else:
        train=[table(k,True) for k in range(96)]
        test=[flow(k,16) for k in range(131000,131192)]
    for seed in range(5):
        n=Neumann('',0)
        items=train.copy()
        if seed:random.Random(seed).shuffle(items)
        H=evaluate(n,items,'full',key=='ode',True)
        m=Neumann('',0)
        m.store.facts['circuits10']={k:n.circuits.mem[k] for k in ('E','W','v')}
        R=evaluate(m,test,'network',True)
        print(json.dumps(dict(task=key,seed=seed,mode='network',tc=sum(r['cpu'] for r in H),rows=R)),flush=True)
