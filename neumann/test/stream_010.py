"""After distribution shift, permit learning from the new inputs with no labels.
Report a disjoint frozen test and matched no-history CPU."""
from growth_010 import *
for seed in range(5):
    source=[table(k,True) for k in range(96)]
    shifted=[table(k,shift=True) for k in range(155000,155032)]
    test=[table(k,shift=True) for k in range(163000,163384)]
    if seed:
        random.Random(seed).shuffle(source)
        random.Random(seed).shuffle(shifted)
    for mode in ['cold','full','nonet','reset']:
        n=Neumann('',0)
        hist=evaluate(n,source,mode,False,True) if mode in ('full','nonet') else []
        for k in ([0] if mode=='cold' else [0,8,32]):
            if k: hist+=evaluate(n,shifted[0 if k==8 else 8:k],mode,False,True)
            R=evaluate(n,test,mode,False)
            print(json.dumps(dict(mode=mode,k=k,seed=seed,train=hist,tc=sum(p['cpu'] for p in hist),cpu=sum(p['cpu'] for p in R),rows=R,rss=resource.getrusage(0).ru_maxrss,bytes=len(json.dumps(n.store.facts,default=float))),default=float,allow_nan=False),flush=True)
