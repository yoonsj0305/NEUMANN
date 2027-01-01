"""Five independent short active lives. Ground truth never returned to solver."""
from life import Neumann,others,lab_,spoken
import numpy as np,json,time,sys,resource,os,random
seed=int(sys.argv[1])
home=sys.argv[2]
os.makedirs(home,exist_ok=False)
n=Neumann(home,0)
P=others.load('life')
Q=others.load('sealed')
if seed:random.Random(seed).shuffle(P)
for phase,data in [('life',P),('test',Q)]:
    keep=phase=='life'
    for i,p in enumerate(data):
        start=time.process_time()
        try:
            A,U=n.explore(lab_(p,.01),p['U'][0],[f'u{j+1}' for j in range(p['d'])],sec=.12,frm=p['id'],keep=keep)
            if not A: raise ValueError('no usable observation')
            r=dict(e=spoken(A),law=all(a.law for a in A.values()),asked=len(U))
            r['off']=others.right(p,r['e'])
        except Exception as ex:r=dict(error=repr(ex),off=9.,law=False)
        if keep and (i+1)%8==0:
            t=time.process_time()
            n.sleep(sec=.12,most=.35)
            r['sleep']=time.process_time()-t
        if keep and (i+1) in (8,32,64,157):
            n.save()
            r['kb']=os.path.getsize(home+'/store.json')/1024
        print(json.dumps(dict(phase=phase,id=p['id'],cpu=time.process_time()-start,rss=resource.getrusage(0).ru_maxrss,**r)),flush=True)
