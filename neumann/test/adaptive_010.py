"""Compare fallback with and without pair fusion on a fresh set. No test-time updates."""
from growth_010 import *
class Refiner(Neumann):
    def infer_blocks(self,*args,**kwargs):
        return super().infer_blocks(*args,**kwargs,refine=True)
for key in ('new','repeat','flow16'):
    isflow=key=='flow16'
    test=[flow(k,16) if isflow else table(k,shift=key=='new') for k in range(215000,215000+(192 if isflow else 384))]
    for seed in range(5):
        source=[table(i,True) for i in range(96)]
        if seed:random.Random(seed).shuffle(source)
        for mode,cls,learn in [('plain',Neumann,False),('refined',Refiner,False),('full',Neumann,True),('adaptive',Refiner,True)]:
            n=cls('',0)
            H=evaluate(n,source,'full',False,True) if learn else []
            R=evaluate(n,test,mode,isflow)
            print(json.dumps(dict(task=key,seed=seed,mode=mode,tc=sum(r['cpu'] for r in H),rows=R)),flush=True)
