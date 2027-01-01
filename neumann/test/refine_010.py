"""Match the training-only simplification budget on every query, without carrying any memory."""
from growth_010 import *
for key in ('repeat','new','flow16'):
    R=[]
    for k in range(131000,131000+(192 if key=='flow16' else 384)):
        item=flow(k,16) if key=='flow16' else table(k,shift=key=='new')
        R+=evaluate(Neumann('',0),[item],'awake',key=='flow16',True)
    print(json.dumps(dict(task=key,rows=R)),flush=True)
