"""Retrospective interventions on the worst retained life. No writes to training state."""
from life import Neumann,others,lab_,spoken
import sys,time,json
mode=sys.argv[1]
n=Neumann('run/w10/lived2',0)
if mode=='nonet':n.store.facts.pop('sense',None)
base=Neumann('',0)
for p in others.load('sealed'):
    def run(engine):
        A,U=engine.explore(lab_(p,.01),p['U'][0],[f'u{j+1}' for j in range(p['d'])],sec=.12,frm=p['id'],keep=False)
        return A,len(U)
    start=time.process_time()
    try:
        A,k=run(n)
        back=mode=='guard' and (not A or not all(a.law for a in A.values()))
        if back:
            A,k2=run(base);k+=k2
        if not A: raise ValueError('no usable observation')
        E=spoken(A)
        r=dict(e=E,law=all(a.law for a in A.values()),off=others.right(p,E),asked=k,back=back)
    except Exception as ex:r=dict(error=repr(ex),off=9.,law=False)
    print(json.dumps(dict(id=p['id'],cpu=time.process_time()-start,**r)),flush=True)
