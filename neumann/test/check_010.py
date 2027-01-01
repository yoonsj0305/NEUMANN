from growth_010 import *
import tempfile,importlib.util
import moving
with tempfile.TemporaryDirectory() as home:
    n=Neumann(home,0)
    evaluate(n,[table(i,True) for i in range(16)],'full',False,True)
    n.save()
    p=Neumann(home,0)
    R=table(333)[2]
    f=lambda x,r:x.infer_blocks(r,flow=False)
    A=f(n,R)
    assert spoken(A)==spoken(f(p,R))
    assert p.circuits.compiled and np.array_equal(p.circuits.E,n.circuits.E)
    B=f(n,R[:-1]+[(R[-1][0],R[-1][1]*100)])
    assert spoken(A)==spoken(B) and not any(a.law for a in B.values())
    try:f(n,R[:3]+R[:1])
    except ValueError:pass
    else:raise AssertionError
    n.audit(A,[])
    assert not any(a.law for a in A.values())
names=alphabet(4)[0]
X=np.random.default_rng(5).normal(size=(40,4))
e=formula(names,range(len(names)),np.ones(len(names)))
from verify_010 import calc
np.testing.assert_allclose(value(X,e),calc(e,X))
print('PASS persistence, reserved evidence, duplicates, audit, dense expression',len(names))
if len(sys.argv)>1:
    spec=importlib.util.spec_from_file_location('original',sys.argv[1])
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    t=np.linspace(0,1,100)
    for i in range(4):
        z=np.sin(t*6)+np.random.default_rng(i).normal(0,.01,100)
        F,S=old.looked(t,z);G,T=moving.looked(t,z)
        print('peak difference',max(abs(F(t)-G(t))),max(abs(S-T)))
        np.testing.assert_allclose(F(t),G(t),atol=1e-8)
        np.testing.assert_allclose(S,T,atol=1e-8)
from types import SimpleNamespace
class Replay:
    def __init__(self,ok): self.ok=ok
    def explore(self,lab,start,names,**opts):
        assert not opts['keep']
        return {'x':SimpleNamespace(law=self.ok)},[lab]
for ok in (True,False):
    runs=iter([1,2])
    A,traces,used=Neumann.explore_guarded(Replay(ok),lambda:next(runs),[1],baseline=Replay(True))
    assert A['x'].law and used!=ok and traces==([1],[] if ok else [2])
print('PASS guarded replay')
