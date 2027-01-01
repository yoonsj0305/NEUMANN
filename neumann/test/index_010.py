"""Differential and scaling tests against pre-index circuits.py."""
from growth_010 import *
import importlib.util,types,statistics
from circuits import Circuits,teach
spec=importlib.util.spec_from_file_location('prior',sys.argv[1])
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
make=lambda cls:cls(types.SimpleNamespace(facts={}))
a,b=make(old.Circuits),make(Circuits)
for k in range(96):
    R=table(k,True)[2]
    B=[block(r,False) for r in R]
    assert a.solve(B,3,str(k),True,.025)==b.solve(B,3,str(k),True,.025)
    if k%8==7:
        a.rest();b.rest()
        assert a.mem==b.mem
for k in range(131000,131192):
    B=[block(r,True) for r in flow(k,16)[2]]
    assert a.solve(B,3,str(k),False,.025)==b.solve(B,3,str(k),False,.025)
print('identical 96 training, 192 flow predictions and provenance')
for n in [32,256,2048]:
    times=[]
    for cls in [old.Circuits,Circuits]:
        m=make(cls)
        for i in range(n):
            k='4:'+','.join(str(j) for j in range(15) if i>>j&1)
            m.roles[k]={'1,2':dict(count=2,sources=['u','v'],origin='u'),'active':['1,2']}
        m.unpack();m.rest()
        samples=[]
        for r in range(50):
            t=time.process_time()
            if cls==Circuits: teach(m.roles,(1,2),(1,2),4,str(r),1,[],m.dirty)
            else: old.teach(m.roles,(1,2),(1,2),4,str(r),1,[])
            m.rest()
            samples.append(time.process_time()-t)
        times.append(statistics.median(samples)*1000)
        if cls==old.Circuits: ref=m
        else:assert ref.roles==m.roles and ref.witness==m.witness and ref.mem==m.mem
    print(n,*times,times[0]/times[1])
