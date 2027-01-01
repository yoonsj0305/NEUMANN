"""Retrospective challenge of all old accepted predictions, no refit."""
from life import lab_,others
from circuits import forecast_error
import numpy as np,json,time
by={p['id']:p for p in others.load('sealed')}
for r in json.load(open('run/w09/sealed_L_sleep__20.json'))['R']:
    if not r['law']: continue
    start=time.process_time()
    p=by[r['id']]; lab=lab_(p,.01); g=np.random.default_rng(993)
    u=p['U'][0];lab(u);runs=[]
    for i in range(6):
        q=lab(u*(1+.3*g.normal(size=len(u)))+.1*g.normal(size=len(u)))
        if q is not None:runs.append(q)
        if len(runs)==2:break
    miss=min(9.,forecast_error(r['e'],runs))
    print(json.dumps(dict(id=p['id'],off=r['off'],miss=miss,law=miss<.05,asked=i+2,cpu=time.process_time()-start)),flush=True)
