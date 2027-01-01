"""Replay frozen public-model runs after indexing change. Compare formulas, evidence and attribution."""
from growth_010 import *
from summary_010 import lines
Q=lines('ode')
source=list(map(ode,others.load('life')))
test=list(map(ode,others.load('sealed')))
def compare(A,B):
    assert len(A)==len(B)
    for x,y in zip(A,B):
        assert x['id']==y['id']
        for k in ('e','law','off','error','r'):
            assert x.get(k)==y.get(k),(x['id'],k)
for seed in range(5):
    n=Neumann('',0)
    items=source.copy()
    if seed: random.Random(seed).shuffle(items)
    H=[]
    for q in Q:
        if q['seed']!=seed or q['mode']!='full':continue
        H+=evaluate(n,items[len(H):q['k']],'full',True,True)
        compare(q['train'],H)
        compare(q['rows'],evaluate(n,test,'full',True))
        print(seed,len(H),'PASS',len(test),flush=True)
