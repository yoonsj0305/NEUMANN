from verify_010 import calc,truth
from summary_010 import *
import numpy as np
for file,expected in [('refine',3),('adaptive',60)]:
    Q=lines(file)
    assert len(Q)==expected
    groups=collections.defaultdict(list)
    for q in Q:
        key=q['task']; R=q['rows']
        for r in R:
            X,T,S=truth(int(r['id']),key,1)
            assert len(r['e'])==len(T)
            err=max(np.linalg.norm(y-calc(e,X))/np.linalg.norm(y) for y,e in zip(T,r['e']))
            assert np.isclose(err,r['off'],atol=1e-8,rtol=1e-8) and (err<.03)==(r['off']<.03)
        m=stats(R,R)
        groups[(key,q.get('mode','refine'))].append((m['right'],m['sure'],m['wrong'],m['severe'],m['cpu']+q.get('tc',0)))
    for k,v in groups.items():print(*k,[r[0] for r in v],*[round(median(x),4) for x in zip(*v)])
